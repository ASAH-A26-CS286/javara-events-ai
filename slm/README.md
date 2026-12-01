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

The model is set in two places, which must match:

| Where | Setting |
|---|---|
| This image | `--build-arg SLM_MODEL=...` (default `gemma4:e2b`) |
| `javara-events-ai` | `SLM_MODEL=...` |

If they differ, Ollama answers `404 model not found`, and `/chat` falls back
to Gemini (`fallback_used: true`) and logs the error.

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

```bash
REGION=asia-southeast2
PROJECT=$(gcloud config get-value project)
# Runtime service account of javara-events-ai (the default compute SA if none was set):
AI_SA=$(gcloud run services describe javara-events-ai --region $REGION \
  --format 'value(spec.template.spec.serviceAccountName)')

# Build with Cloud Build from this folder and deploy, private.
gcloud run deploy javara-events-slm \
  --source slm \
  --region $REGION \
  --no-allow-unauthenticated \
  --port 8080 \
  --cpu 4 --memory 8Gi \
  --cpu-boost \
  --min-instances 0 --max-instances 1 \
  --concurrency 4 \
  --timeout 120

# Allow only the AI service to invoke it.
gcloud run services add-iam-policy-binding javara-events-slm \
  --region $REGION \
  --member "serviceAccount:$AI_SA" \
  --role roles/run.invoker

# Point the AI service at it.
SLM_URL=$(gcloud run services describe javara-events-slm --region $REGION \
  --format 'value(status.url)')
gcloud run services update javara-events-ai --region $REGION \
  --update-env-vars SLM_URL=$SLM_URL,SLM_USE_ID_TOKEN=true,SLM_MODEL=gemma4:e2b
```

- `--source slm` builds this folder only. The model is pulled during the
  build, so the image is a few GB and the first build takes several minutes.
- `--max-instances 1` caps the cost. Requests beyond what one instance
  handles in time fall back to Gemini.
- To change the model: rebuild with
  `gcloud builds submit slm --tag ...` / `docker build --build-arg SLM_MODEL=...`,
  then update `SLM_MODEL` on `javara-events-ai`.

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
