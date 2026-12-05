# javara-events-ai

Internal AI service for Javara Events (Capstone A26-CS286): intent and
sentiment classification, promotional content generation, and RAG-powered
chat ("Tanya Javara").

The back-end (`javara-events-api`) calls this service with the internal API
key. The front-end never calls it directly.

## Quickstart

```bash
uv sync --group dev
```

Copy the template to `.env` (gitignored) and fill in at least
`INTERNAL_API_KEY` and `GEMINI_API_KEY`. The other variables have working
defaults:

```bash
cp .env.template .env
```

Then run:

```bash
uv run uvicorn app.main:app --reload
```

API docs (Swagger) at http://127.0.0.1:8000/docs. In production both `/docs`
and `/openapi.json` are turned off.

## Endpoints

| Method & path | Auth | Description |
|---|---|---|
| `GET /health` | none | Liveness + loaded models |
| `POST /predict-intent` | `X-API-Key` | Classify a participant message into one of 5 intents |
| `POST /predict-sentiment` | `X-API-Key` | Classify feedback sentiment (`positive` / `negative`) |
| `POST /predict-sentiment/batch` | `X-API-Key` | Classify up to 100 feedback items in one call (bulk labelling) |
| `POST /chat` | `X-API-Key` | Route a message by intent and reply |
| `POST /generate-caption` | `X-API-Key` | Promotional caption for an event (Gemini, template fallback) |
| `POST /generate-image` | `X-API-Key` | Promotional posters, 4:5 and 9:16 (Gemini, default-background fallback) |

Request/response shapes follow the API contract
(`javara-events-pm`, `api-contract.md`). Errors use the standard
envelope (`success: false`, `error.code`, `meta.timestamp`), documented in
`/docs` as `ErrorResponse`: `401` `UNAUTHORIZED`, `422` `VALIDATION_ERROR`,
`500` `INTERNAL_SERVER_ERROR`. `503` `MODEL_NOT_READY` is reserved for a model
or RAG index that is not loaded; nothing returns it yet while the classifiers
are mocks.

Intents: `tanya_event`, `cara_daftar`, `info_javara`, `hubungi_admin`,
`di_luar_konteks`.

## Caption generator

`/generate-caption` (`app/services/caption.py`) writes a draft Instagram
caption from the event data. Chain: Gemini (10 s) → template built from the
event data, within a 22 s deadline (BE timeout 25 s − 3 s). Gemini errors, quota,
timeouts, and captions that fail the content check all fall back to the
template with HTTP `200`, `fallback_used: true`, and `model_used: "template"`.

A Gemini caption is accepted only if it contains the event title, WIB date
and start time, location, and registration link, and none of the fictional
names from the few-shot examples. Hashtags are appended, always ending with
`#JavaraIndonesia`. Prompt: `app/prompts/caption_v2.txt` with
`caption_fewshot_v2.yaml` and `brand_profile_v1.yaml`. v2 drops the fee,
end time, and address fields of v1 because the contract does not send them.

## Image generator

`/generate-image` (`app/services/image.py`) returns one draft poster per
requested ratio as base64 PNG: 1080×1350 (4:5) and 1080×1920 (9:16). Ratios
run in parallel within a 42 s deadline (BE timeout 45 s − 3 s). Per ratio:

1. **Layout archetype.** Chosen from keywords in the event title and theme
   (e.g. *festival* → `V4_SPLIT_PANEL`, *pasar* → `V3_BOTANICAL_LIGHT`,
   *hutan* → `V2_ATMOSPHERIC_CENTER`, otherwise `V1_EDITORIAL_DARK`). The
   archetype comes from `app/prompts/layout_spec_v2.json` and decides where
   the background leaves empty space for text.
2. **Background.** Gemini `gemini-3.1-flash-image` (18 s) → backup Gemini
   `gemini-2.5-flash-image` (18 s) → bundled default background
   (`app/assets/backgrounds/`, made for `V1_EDITORIAL_DARK`). Prompt: `app/prompts/image_v1.txt` plus the
   archetype's composition and negative prompt; it asks for a text-free
   background, and `is_regenerate: true` adds a variation.
3. **Compositing** (`app/services/image_compose.py`, Pillow, 3 s budget).
   Center-crops and resizes the background to the canvas and encodes it as
   PNG. If the background is unreadable or the result is over 5 MB, it is
   retried once on the default background.

`model_used` and `fallback_used` are reported per image
(`model_used: "default-background"` for the last step). Provider errors,
quota, and timeouts never become HTTP errors: the response is `200` while at
least one ratio succeeds, a ratio whose every step failed has
`status: "failed"` with `error.code: "IMAGE_PIPELINE_FAILED"`, and the
response is `500` only when every ratio fails. Each image is at most 5 MB.

> **Background only for now:** the event text layer (title, WIB date and
> time, location, collaborator, logo, placed per archetype) is on hold, so
> posters do not show the event details yet.

Model names can be changed with `GEMINI_IMAGE_MODEL` and
`GEMINI_IMAGE_FALLBACK_MODEL`.

## RAG for `info_javara`

Questions about Javara (profile, Javara Culture, the Kemang store, products,
event FAQ) are answered from a knowledge base supplied by the Data Science
team, using ChromaDB and Gemini embeddings (`gemini-embedding-001`).
Details, the knowledge-base file format, and the calibration notes are in
[`rag/README.md`](rag/README.md).

```bash
uv run python -m rag.build_index --kb data/kb --out rag/chroma   # needs GEMINI_API_KEY
uv run python -m rag.query "jam buka toko kemang"                # check retrieval
uv run python -m eval.try_rag --provider gemini                  # prompt end to end
```

The index is built before the image and copied into it, so the container never
embeds documents at startup. `/health` reports `rag_index: true` once it loads.
The prompt (`app/prompts/rag_v1.txt` + `rag_fewshot_v1.yaml`) is the same for
the SLM and Gemini.

## Chat (`/chat`)

`/chat` classifies the message, then routes it (`app/services/chat.py`):

| Intent | Route | Answer | LLM |
|---|---|---|---|
| confidence < threshold | `clarification` | Ask to rephrase, list what the bot can help with | no |
| `tanya_event` | `event_context` | Event data from the BE `event_context`, times in WIB | no |
| `cara_daftar` | `template` | Steps + registration link | no |
| `info_javara` | `rag` | RAG answer (below) | yes |
| `hubungi_admin` | `escalate` | Telegram: `escalate_to_admin: true`; web: points to the Telegram bot | no |
| `di_luar_konteks` | `out_of_scope` | Polite decline | no |

Only `info_javara` uses an LLM, so the other routes keep working when every
provider is down. `info_javara` answer chain (`rag.answer_question()`), within
a 27 s deadline (BE timeout 30 s − 3 s):

1. Embed the question (Gemini, 3 s) and retrieve from ChromaDB. No relevant
   chunk → "belum punya informasi, hubungi admin" without calling an LLM
   (`model_used: "template"`, `fallback_used: false`).
2. Self-hosted SLM (`javara-events-slm`, 17 s, enough for a cold start) →
   Gemini `GEMINI_MODEL` (8 s) → template "layanan sedang sibuk, hubungi
   admin". Output that is empty after clean-up counts as a failure.
3. A missing index or a failed embedding also ends in that template.

Every reply ends with the invitation to the nearest event (Javara Store
Kemang first), built from `event_context`. `model_used` is the SLM tag, the
Gemini model, or `template`; `fallback_used` is `true` whenever the first
step did not answer. Steps and outcomes are logged per request. Without
`SLM_URL`, Gemini is the first step.

| Variable | Default | Meaning |
|---|---|---|
| `SLM_URL` | unset | SLM service URL; unset = no SLM step |
| `SLM_MODEL` | `gemma4:e2b` | Ollama model tag; must match the SLM image |
| `SLM_USE_ID_TOKEN` | `false` | `true` on Cloud Run (private SLM service) |
| `CHAT_DEADLINE_SECONDS` | `27` | Total budget of `/chat` |
| `RAG_SLM_TIMEOUT_SECONDS` | `17` | SLM step |
| `RAG_GEMINI_TIMEOUT_SECONDS` | `8` | Gemini step |

## SLM service (`slm/`)

`javara-events-slm` is Ollama with the model baked into the image, deployed
as its own private Cloud Run service. Only this service may invoke it (IAM
`roles/run.invoker`, ID token sent by `app/providers/slm.py`). Deploy it
with `slm/deploy.sh`. The model name has one source, `ARG SLM_MODEL` in
`slm/Dockerfile`: the script uses it for the image and for `SLM_MODEL` on this
service, and `tests/test_slm_config.py` keeps the other defaults equal to it.
A model or permission mismatch at runtime is logged at `ERROR`. Details,
the private-access check, warm-up, and how to compare candidate models are in
[`slm/README.md`](slm/README.md).

## Mock classifiers (temporary)

`/predict-intent`, `/predict-sentiment`, and the intent step of `/chat`
currently run on a keyword-based mock (`app/services/mock_classifier.py`) so the back-end can
integrate before the dataset lands. Mock responses carry
`model_used: "mock"` and the same shape as the real ones, so the back-end
needs no change when the models land. The mock will be replaced by the
trained intent and sentiment models. Mock confidence is not a model metric.

## Intent and sentiment models

> **Not trained yet.** This section is the template for the results. Fill it
> in once the labelled datasets from `javara-events-data` land.

Both classifiers are trained in this repo (`app/ml/`, preprocessing in
`app/nlp/`). They do not use a ready-made pretrained model, AutoML, or a
proprietary LLM API.

### Data

| | Intent | Sentiment |
|---|---|---|
| Source | `javara-events-data` (file: _TBD_) | `javara-events-data` (file: _TBD_) |
| Rows (train / test) | _TBD_ | _TBD_ |
| Classes | `tanya_event`, `cara_daftar`, `info_javara`, `hubungi_admin`, `di_luar_konteks` | `positive`, `negative` |
| Class balance | _TBD (count per class)_ | _TBD (count per class)_ |
| Split | _TBD (e.g. stratified 80/20, fixed seed)_ | _TBD_ |

### Preprocessing

_TBD: list the steps in order (e.g. lowercase, slang normalization,
punctuation and number handling, TF-IDF settings), plus how class imbalance
was handled if it was._

### Model comparison

Metric: **F1-macro** on the same test split for every candidate.

**Intent**

| Model / configuration | F1-macro | Accuracy | Notes |
|---|---|---|---|
| _Candidate A_ | _TBD_ | _TBD_ | |
| _Candidate B_ | _TBD_ | _TBD_ | |

**Sentiment**

| Model / configuration | F1-macro | Accuracy | Notes |
|---|---|---|---|
| _Candidate A_ | _TBD_ | _TBD_ | |
| _Candidate B_ | _TBD_ | _TBD_ | |

### Chosen models

- **Intent:** _TBD (model + why: score, per-class errors, size, latency)_
- **Sentiment:** _TBD_

Training command and the model artifact location: _TBD_.

## Testing

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Tests never call Gemini or the SLM: providers and the image compositor are 
replaced with fakes (see `tests/test_caption.py`, `tests/test_image.py`, 
`tests/test_rag_chain.py`, `tests/test_slm.py`) . The fallback-chain tests in
`tests/test_image.py` also fake the compositor; `tests/test_image_compose.py`
runs the real one.

## Deploy

The service runs on Cloud Run (`javara-events-ai`, region `asia-southeast2`).
Deploy it from an up-to-date `main`:

```bash
git switch main && git pull
DRY_RUN=1 ./deploy.sh   # checks only, prints the commands
./deploy.sh
```

`deploy.sh` refuses to run unless `HEAD` is `origin/main`, tracked files are
clean, and CI passed on that commit. It builds only the committed files
(`git archive`), tags the image with the commit, and sets `GIT_SHA`, so
`GET /health` reports the live commit in `commit`. It changes nothing else on
the service: env vars, secrets, service account, and resources stay as they
are. The SLM has its own script, `slm/deploy.sh`.

## Project layout

- `app/api/routes/` — HTTP endpoints (thin: validate, call a service, respond)
- `app/schemas/` — Pydantic request/response contracts
- `app/services/` — endpoint logic: intent/sentiment classifier and chat
  routing (mock for now), caption, image generation and compositing,
  RAG retrieval, and the shared fallback helper
- `app/core/` — settings, logging, middleware, API-key auth, error envelope
- `app/providers/`, `app/prompts/` — generative-AI providers, prompts, and
  the poster layout spec
- `app/assets/backgrounds/` — default poster backgrounds (sources in
  `SOURCE.md`)
- `app/ml/`, `app/nlp/` — model training and text preprocessing (planned)
- `rag/` — knowledge-base chunking and index build (build time); `rag/chroma/` is the built index
- `slm/` — the `javara-events-slm` service (Ollama Dockerfile, deploy guide); deployed separately
- `eval/` — evaluation scripts (RAG prompt trial, later the 15-question SLM vs Gemini test)
- `docs/` — design notes ([poster template layout](docs/poster-template-layout.md) for 4:5 and 9:16)
- `tests/` — pytest suite; `tests/fixtures/kb/` holds dummy knowledge-base
  documents

## Sources

### APIs and models

| Name | Used for | Link |
|---|---|---|
| Gemini `gemini-3.5-flash-lite` | Caption generation, RAG answer trial | https://ai.google.dev/gemini-api/docs |
| Gemini `gemini-3.1-flash-image`, `gemini-2.5-flash-image` | Poster backgrounds (main and backup) | https://ai.google.dev/gemini-api/docs/image-generation |
| Gemini `gemini-embedding-001` | RAG embeddings | https://ai.google.dev/gemini-api/docs/embeddings |

### Data and assets

- **Knowledge base (RAG):** supplied by the Data Science team
  (`javara-events-data`); each document lists its own `source`.
  `tests/fixtures/kb/` is made-up sample data for tests only.
- **Intent and sentiment datasets:** supplied by the Data Science team
  (`javara-events-data`); see [Intent and sentiment models](#intent-and-sentiment-models).
- **Brand profile** (`app/prompts/brand_profile_v1.yaml`): the Javara x
  Dicoding use-case document, public media articles about Javara, and an
  analysis of public Instagram posts. Each point in the file names its
  source.
- **Default poster backgrounds:** AI-generated with Gemini; details in
  [`app/assets/backgrounds/SOURCE.md`](app/assets/backgrounds/SOURCE.md).

### Libraries

| Library | License | Used for |
|---|---|---|
| [FastAPI](https://github.com/fastapi/fastapi) | MIT | HTTP API and `/docs` |
| [Uvicorn](https://github.com/encode/uvicorn) | BSD-3-Clause | ASGI server |
| [Pydantic](https://github.com/pydantic/pydantic) and [pydantic-settings](https://github.com/pydantic/pydantic-settings) | MIT | Request/response schemas, settings from `.env` |
| [google-genai](https://github.com/googleapis/python-genai) | Apache-2.0 | Gemini client (text, image, embedding) |
| [ChromaDB](https://github.com/chroma-core/chroma) | Apache-2.0 | Vector store for RAG |
| [HTTPX](https://github.com/encode/httpx) | BSD-3-Clause | HTTP client |
| [PyYAML](https://github.com/yaml/pyyaml) | MIT | Prompt, few-shot, and brand-profile files |
| [Pillow](https://github.com/python-pillow/Pillow) | MIT-CMU | Fitting poster backgrounds to the canvas, PNG encoding |
| [pytest](https://github.com/pytest-dev/pytest), [pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio) | MIT, Apache-2.0 | Tests |
| [Ruff](https://github.com/astral-sh/ruff) | MIT | Lint and format |
| [pre-commit](https://github.com/pre-commit/pre-commit) | MIT | Git hooks |
| [uv](https://github.com/astral-sh/uv) | MIT / Apache-2.0 | Dependency management and Docker build |
