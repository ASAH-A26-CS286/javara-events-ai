# javara-events-slm

Self-hosted small language model (SLM) that writes the `info_javara` answers
for `/chat`. It runs [Ollama](https://github.com/ollama/ollama) on Cloud Run
(CPU only) as a separate service. **Only `javara-events-ai` may call it:**
the service has no public access, and the AI service sends a Google ID token
(Cloud Run IAM invoker).

```
BE ──X-API-Key──► javara-events-ai /chat ──ID token──► javara-events-slm (Ollama)
                         │ SLM fails / > 17 s
                         └──────────────► Gemini ──fails──► template
```

Why an SLM: at capstone volume a small model on Cloud Run with
`min-instances 0` is expected to stay inside the free tier, while the Gemini
free tier has a tight daily quota. Gemini stays as the fallback.

## Model

Both services need the model name: this image pulls the model at build
time, and `javara-events-ai` names it in every request (`SLM_MODEL`). The
single source is **`ARG SLM_MODEL` in `slm/Dockerfile`**:

| Where | How it stays in sync |
|---|---|
| SLM image | `slm/deploy.sh` reads the `ARG` and passes it as `--build-arg` |
| `SLM_MODEL` on the deployed AI service | `slm/deploy.sh` sets it to the same value |
| `slm_model` default in `app/core/config.py`, `.env.template` | `tests/test_slm_config.py` fails if they differ from the `ARG` |

To change the model, edit the `ARG`, the `config.py` default, and
`.env.template` (the test lists what is off), then run `slm/deploy.sh`.

If the names still differ at runtime, Ollama answers `404`. `/chat` then
falls back to Gemini (`fallback_used: true`), and `app.providers.slm` logs an
`ERROR` "slm misconfigured" with the requested model. A `401`/`403`
(missing invoker role) is logged the same way. At startup the AI service
logs which SLM URL and model it will call.

### Chosen model: `gemma4:e2b`

The default model is `gemma4:e2b`. To compare it with another candidate
(instruct, 1–4B parameters, quantized), run both on the same questions with
the same prompt and retrieved context as production, on CPU:

```bash
ollama serve                       # separate terminal
ollama pull gemma4:e2b && ollama pull qwen2.5:3b
uv run python -m eval.try_rag --provider ollama --model gemma4:e2b --cpu --out eval/out/gemma4-e2b.csv
uv run python -m eval.try_rag --provider ollama --model qwen2.5:3b --cpu --out eval/out/qwen2.5-3b.csv
uv run python -m eval.try_rag --provider gemini --out eval/out/gemini.csv   # reference
```

Criteria: Indonesian quality, follows the prompt (says `[TIDAK_TAHU]` for
missing answers and ignores injected instructions), latency on CPU, image
size, and licence. Record the comparison and the reason for the choice in
the main README.

## Deploy to Cloud Run

`javara-events-ai` must be deployed first (the script grants its service
account the invoker role and updates its env vars).

```bash
DRY_RUN=1 slm/deploy.sh     # print the gcloud commands only
slm/deploy.sh               # build, deploy, grant, point the AI service at it
```

Settings are environment variables: `PROJECT` (default: the gcloud
project), `REGION` (`asia-southeast2`), `AR_REPO` (`cloud-run-source-deploy`,
created if missing), `SLM_SERVICE`, `AI_SERVICE`, and `SLM_MODEL` (default:
the Dockerfile `ARG`; override only for a trial). The script:

1. Builds the image with Cloud Build (`slm/cloudbuild.yaml`), passing the
   model as `--build-arg`. The tag is `<model>-<git sha>`. The model is
   pulled during the build, so the image is a few GB and the first build
   takes several minutes.
2. Deploys `javara-events-slm` without public access: 4 vCPU, 8 GiB,
   `min-instances 0`, `max-instances 1` (caps the cost; requests one
   instance cannot handle in time fall back to Gemini).
3. Grants `roles/run.invoker` to the AI service's runtime service account
   only (the default compute service account if none is set).
4. Sets `SLM_URL`, `SLM_USE_ID_TOKEN=true`, and the same `SLM_MODEL` on
   `javara-events-ai`. When the model changes, requests made between steps 2
   and 4 ask for the old model and are answered by Gemini.

### Check that it is private

```bash
curl -s -o /dev/null -w '%{http_code}\n' $SLM_URL/api/tags          # 403
curl -s -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  $SLM_URL/api/tags                                                  # only for invokers
```

### Cold start and warm-up

With `min-instances 0`, the first request after idle starts an instance and
loads the model into memory. If that takes longer than
`RAG_SLM_TIMEOUT_SECONDS` (17 s), that request is answered by Gemini; the
instance stays up and serves the next requests. Before a demo, warm it up:

```bash
curl -s -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  $SLM_URL/api/generate -d '{"model": "gemma4:e2b", "prompt": "Halo", "stream": false}'
```

## Run locally

Either use a local Ollama (`ollama serve`, `ollama pull gemma4:e2b`) or this
image:

```bash
docker build -t javara-events-slm slm
docker run --rm -p 11434:8080 javara-events-slm
```

Then in the AI service `.env`: `SLM_URL=http://localhost:11434` and
`SLM_USE_ID_TOKEN=false`.

## Sources

- Ollama (MIT): https://github.com/ollama/ollama, Docker image `ollama/ollama`
- Running Ollama on Cloud Run: https://cloud.google.com/run/docs/tutorials/gpu-gemma-with-ollama
- Cloud Run service-to-service authentication:
  https://cloud.google.com/run/docs/authenticating/service-to-service
- Model weights: from the Ollama library (https://ollama.com/library); check
  the licence of the chosen model and record it in the main README.
