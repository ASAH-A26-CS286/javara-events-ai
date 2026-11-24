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

Create a `.env` file (gitignored) with at least:

```env
INTERNAL_API_KEY=your-internal-api-key
GEMINI_API_KEY=your-gemini-api-key
```

Then run:

```bash
uv run uvicorn app.main:app --reload
```

API docs (Swagger) at http://127.0.0.1:8000/docs (disabled in production).

## Endpoints

| Method & path | Auth | Description |
|---|---|---|
| `GET /health` | none | Liveness + loaded models |
| `POST /predict-intent` | `X-API-Key` | Classify a participant message into one of 5 intents |
| `POST /predict-sentiment` | `X-API-Key` | Classify feedback sentiment (`positif` / `negatif`) |
| `POST /predict-sentiment/batch` | `X-API-Key` | Classify up to 100 feedback items (seed backfill) |
| `POST /chat` | `X-API-Key` | Route a message by intent and reply |
| `POST /generate-caption` | `X-API-Key` | (stub) Promotional caption for an event |
| `POST /generate-image` | `X-API-Key` | (stub) Promotional images, 4:5 and 9:16 |

Request/response shapes follow the API contract
(`javara-events-pm`, `api-contract.md` §2). Errors use the standard
envelope (`success: false`, `error.code`, `meta.timestamp`): `401`
`UNAUTHORIZED`, `422` `VALIDATION_ERROR`, `501` `NOT_IMPLEMENTED`
(stubs), `503` `MODEL_NOT_READY`.

Intents (WBS v3.2, task 6.2.1): `tanya_event`, `cara_daftar`,
`info_javara`, `hubungi_admin`, `di_luar_konteks`.

## Mock classifiers (temporary)

`/predict-intent`, `/predict-sentiment`, and `/chat` currently run on a
keyword-based mock (`app/services/mock_classifier.py`) so the back-end can
integrate before the dataset lands. Mock responses carry
`model_used: "mock"` and the same shape as the real ones, so the back-end
needs no change when the models land. The mock is replaced by the trained
models: intent by 7 Dec 2026 (6.4.1), sentiment by 8 Dec 2026. Mock
confidence is not a model metric.

## Testing

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

## Project layout

- `app/api/routes/` — HTTP endpoints (thin: validate, call a service, respond)
- `app/schemas/` — Pydantic request/response contracts
- `app/services/` — intent/sentiment/chat logic (mock now, models later)
- `app/core/` — settings, logging, middleware, API-key auth, error envelope
- `app/providers/`, `app/prompts/` — generative-AI providers and prompts
- `app/ml/`, `app/nlp/` — model training and text preprocessing (planned)
