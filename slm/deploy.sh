#!/usr/bin/env bash
# Build and deploy javara-events-slm, then point javara-events-ai at it.
#
# The model name is read from one place, `ARG SLM_MODEL` in slm/Dockerfile,
# and used for both the image build and SLM_MODEL on the AI service, so the
# two cannot drift apart. Override it for a trial with SLM_MODEL=... .
#
#   slm/deploy.sh               # deploy
#   DRY_RUN=1 slm/deploy.sh     # print the commands only
#
# Settings (environment variables, defaults in brackets):
#   PROJECT      GCP project            [gcloud config get-value project]
#   REGION       Cloud Run region       [asia-southeast2]
#   AR_REPO      Artifact Registry repo [cloud-run-source-deploy]
#   SLM_SERVICE  SLM service name       [javara-events-slm]
#   AI_SERVICE   AI service name        [javara-events-ai]; must already exist
#   SLM_MODEL    Ollama model tag       [ARG SLM_MODEL in slm/Dockerfile]
set -euo pipefail

cd "$(dirname "$0")/.."

DRY_RUN=${DRY_RUN:-0}
REGION=${REGION:-asia-southeast2}
AR_REPO=${AR_REPO:-cloud-run-source-deploy}
SLM_SERVICE=${SLM_SERVICE:-javara-events-slm}
AI_SERVICE=${AI_SERVICE:-javara-events-ai}
PROJECT=${PROJECT:-$(gcloud config get-value project 2>/dev/null || true)}
SLM_MODEL=${SLM_MODEL:-$(sed -n 's/^ARG SLM_MODEL=//p' slm/Dockerfile)}

if [[ -z "$PROJECT" ]]; then
  echo "error: no GCP project; set PROJECT or run 'gcloud config set project ...'" >&2
  exit 1
fi
if [[ -z "$SLM_MODEL" ]]; then
  echo "error: could not read 'ARG SLM_MODEL=' from slm/Dockerfile" >&2
  exit 1
fi

# Docker tags allow [A-Za-z0-9_.-]: gemma4:e2b -> gemma4-e2b
MODEL_TAG=${SLM_MODEL//[^A-Za-z0-9_.-]/-}
GIT_SHA=$(git rev-parse --short HEAD 2>/dev/null || echo nogit)
IMAGE="$REGION-docker.pkg.dev/$PROJECT/$AR_REPO/$SLM_SERVICE:$MODEL_TAG-$GIT_SHA"

run() {
  printf '+'
  printf ' %q' "$@"
  printf '\n'
  if [[ "$DRY_RUN" != 1 ]]; then
    "$@"
  fi
}

# Output of a read-only gcloud query; a placeholder in a dry run.
query() {
  local placeholder=$1
  shift
  if [[ "$DRY_RUN" == 1 ]]; then
    echo "$placeholder"
  else
    "$@"
  fi
}

echo "project=$PROJECT region=$REGION model=$SLM_MODEL"
echo "image=$IMAGE"

# 1. Build the image with the model baked in.
if [[ "$DRY_RUN" != 1 ]] &&
  ! gcloud artifacts repositories describe "$AR_REPO" \
    --project "$PROJECT" --location "$REGION" >/dev/null 2>&1; then
  run gcloud artifacts repositories create "$AR_REPO" \
    --project "$PROJECT" --location "$REGION" --repository-format docker
fi
run gcloud builds submit slm \
  --project "$PROJECT" \
  --config slm/cloudbuild.yaml \
  --substitutions "_SLM_MODEL=$SLM_MODEL,_IMAGE=$IMAGE"

# 2. Deploy it as a private service (no unauthenticated access).
run gcloud run deploy "$SLM_SERVICE" \
  --project "$PROJECT" \
  --region "$REGION" \
  --image "$IMAGE" \
  --no-allow-unauthenticated \
  --port 8080 \
  --cpu 4 --memory 8Gi \
  --cpu-boost \
  --min-instances 0 --max-instances 1 \
  --concurrency 4 \
  --timeout 120

# 3. Let only the AI service's runtime identity invoke it. An empty
#    serviceAccountName means the default compute service account.
AI_SA=$(query "<ai-service-account>" gcloud run services describe "$AI_SERVICE" \
  --project "$PROJECT" --region "$REGION" \
  --format 'value(spec.template.spec.serviceAccountName)')
if [[ -z "$AI_SA" ]]; then
  PROJECT_NUMBER=$(gcloud projects describe "$PROJECT" --format 'value(projectNumber)')
  AI_SA="$PROJECT_NUMBER-compute@developer.gserviceaccount.com"
fi
run gcloud run services add-iam-policy-binding "$SLM_SERVICE" \
  --project "$PROJECT" \
  --region "$REGION" \
  --member "serviceAccount:$AI_SA" \
  --role roles/run.invoker

# 4. Point the AI service at the SLM, with the same model name as the image.
#    When the model changes, requests between step 2 and the end of this
#    step still ask for the old model: they get 404, are logged at ERROR, and
#    are answered by Gemini.
SLM_URL=$(query "<slm-url>" gcloud run services describe "$SLM_SERVICE" \
  --project "$PROJECT" --region "$REGION" --format 'value(status.url)')
run gcloud run services update "$AI_SERVICE" \
  --project "$PROJECT" \
  --region "$REGION" \
  --update-env-vars "SLM_URL=$SLM_URL,SLM_USE_ID_TOKEN=true,SLM_MODEL=$SLM_MODEL"

echo "done: $AI_SERVICE -> $SLM_SERVICE ($SLM_MODEL)"
