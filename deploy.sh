#!/usr/bin/env bash
# Build and deploy javara-events-ai from the commit at the tip of origin/main.
#
# What is deployed is always one commit that CI has passed:
#   - HEAD must equal origin/main, with no uncommitted changes to tracked files.
#   - The CI workflow must have succeeded on that commit.
#   - The build uploads `git archive HEAD`, so untracked files on this machine
#     (.env, notes, local experiments) never reach the image.
#   - The RAG index (rag/chroma) is not in git. It is built from the
#     knowledge base of javara-events-data at origin/main into the upload, so
#     every image carries an index that matches the published knowledge base.
#     Needs GEMINI_API_KEY (from .env) and a javara-events-data checkout.
# The image is tagged with the commit, and GIT_SHA is set on the service so
# GET /health reports which commit is live.
#
# Only the image and GIT_SHA change. Every other setting of the service (env
# vars, secrets, service account, CPU/memory, access) is kept as it is on
# Cloud Run. The service must already exist.
#
#   ./deploy.sh               # deploy
#   DRY_RUN=1 ./deploy.sh     # check and print the commands only
#
# Settings (environment variables, defaults in brackets):
#   PROJECT   GCP project            [gcloud config get-value project]
#   REGION    Cloud Run region       [asia-southeast2]
#   AR_REPO   Artifact Registry repo [cloud-run-source-deploy]
#   SERVICE   Cloud Run service      [javara-events-ai]
#   KB_REPO   javara-events-data     [../javara-events-data]
set -euo pipefail

cd "$(dirname "$0")"

DRY_RUN=${DRY_RUN:-0}
REGION=${REGION:-asia-southeast2}
AR_REPO=${AR_REPO:-cloud-run-source-deploy}
SERVICE=${SERVICE:-javara-events-ai}
KB_REPO=${KB_REPO:-../javara-events-data}
KB_DIR="$KB_REPO/data/knowledge-base"
PROJECT=${PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}

fail() {
  echo "error: $*" >&2
  exit 1
}

run() {
  printf '+'
  printf ' %q' "$@"
  printf '\n'
  if [[ "$DRY_RUN" != 1 ]]; then
    "$@"
  fi
}

[[ -n "$PROJECT" ]] || fail "no GCP project; set PROJECT or run 'gcloud config set project ...'"
command -v gh >/dev/null || fail "gh (GitHub CLI) is needed to check the CI result"

# 1. Deploy only the commit at the tip of origin/main.
git fetch --quiet origin main
SHA=$(git rev-parse HEAD)
[[ "$SHA" == "$(git rev-parse origin/main)" ]] ||
  fail "HEAD is not origin/main; run 'git switch main && git pull' first"
git diff --quiet HEAD ||
  fail "tracked files have uncommitted changes; they would not be deployed. Commit or stash them"
SHORT_SHA=$(git rev-parse --short=7 HEAD)

# 2. ...and only once CI has passed on it.
CI=$(gh run list --commit "$SHA" --workflow ci.yml --limit 1 \
  --json status,conclusion --jq '.[0] | "\(.status) \(.conclusion)"')
case "$CI" in
"completed success") ;;
"") fail "no CI run found for $SHORT_SHA" ;;
completed*) fail "CI failed for $SHORT_SHA ($CI); fix main before deploying" ;;
*) fail "CI is still running for $SHORT_SHA ($CI); wait for it to finish" ;;
esac

# 3. The knowledge base for the RAG index: javara-events-data at origin/main.
[[ -d "$KB_DIR" ]] ||
  fail "knowledge base not found at $KB_DIR; clone javara-events-data next to this repo or set KB_REPO"
git -C "$KB_REPO" fetch --quiet origin main
[[ "$(git -C "$KB_REPO" rev-parse HEAD)" == "$(git -C "$KB_REPO" rev-parse origin/main)" ]] ||
  fail "$KB_REPO is not at origin/main; run 'git -C $KB_REPO switch main && git -C $KB_REPO pull' first"
[[ -z "$(git -C "$KB_REPO" status --porcelain -- data/knowledge-base)" ]] ||
  fail "$KB_DIR has uncommitted changes; they would end up in the index"
KB_SHA=$(git -C "$KB_REPO" rev-parse --short=7 HEAD)

IMAGE="$REGION-docker.pkg.dev/$PROJECT/$AR_REPO/$SERVICE:$SHORT_SHA"
echo "project=$PROJECT region=$REGION service=$SERVICE commit=$SHORT_SHA kb_commit=$KB_SHA"
echo "image=$IMAGE"

# 4. Build from the committed files plus a freshly built RAG index.
SRC=$(mktemp -d)
trap 'rm -rf "$SRC"' EXIT
git archive HEAD | tar -x -C "$SRC"
run uv run python -m rag.build_index --kb "$KB_DIR" --out "$SRC/rag/chroma"
run gcloud builds submit "$SRC" --project "$PROJECT" --tag "$IMAGE"

# 5. Roll out the new image. Settings not named here stay as they are.
run gcloud run deploy "$SERVICE" \
  --project "$PROJECT" \
  --region "$REGION" \
  --image "$IMAGE" \
  --update-env-vars "GIT_SHA=$SHORT_SHA"

if [[ "$DRY_RUN" == 1 ]]; then
  echo "dry run: nothing deployed"
  exit 0
fi

# 6. Smoke test: the live service answers, reports the deployed commit, and
#    has loaded the RAG index.
URL=$(gcloud run services describe "$SERVICE" \
  --project "$PROJECT" --region "$REGION" --format 'value(status.url)')
for attempt in 1 2 3 4 5; do
  HEALTH=$(curl -fsS --max-time 20 "$URL/health" || true)
  LIVE=$(python3 -c 'import json,sys; b=json.loads(sys.argv[1]); print(b["status"], b["commit"], b["models_loaded"]["rag_index"])' \
    "$HEALTH" 2>/dev/null || true)
  if [[ "$LIVE" == "ok $SHORT_SHA False" ]]; then
    echo "$HEALTH"
    fail "$URL is live at $SHORT_SHA, but the RAG index did not load; check the Cloud Run logs"
  fi
  if [[ "$LIVE" == "ok $SHORT_SHA True" ]]; then
    echo "done: $URL is live at $SHORT_SHA"
    echo "$HEALTH"
    exit 0
  fi
  echo "waiting for $URL/health to report $SHORT_SHA (attempt $attempt: '${LIVE:-no answer}')"
  sleep 5
done
fail "deployed, but $URL/health does not report $SHORT_SHA; check the Cloud Run logs"
