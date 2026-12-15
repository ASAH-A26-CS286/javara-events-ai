# javara-events-ai

Internal AI service for Javara Events (Capstone A26-CS286): intent and
sentiment classification, promotional content generation, and RAG-powered
chat ("Tanya Javara").

The back-end (`javara-events-api`) calls this service with the internal API
key. The front-end never calls it directly.

## Problem and users

Javara runs events with restaurants, chefs, and communities to bring visitors
to its Kemang flagship store. Events are conditional and can take place at the
store or at a partner's venue, and they are promoted on Instagram.

**Users.** Event participants and prospective visitors, who need event
information and a way to register. The Javara admin team, who prepare
promotional material and review participant feedback.

**Before this prototype.** Javara has no system for event registration or
participant questions: event details reach participants through Instagram
posts, and anything not stated in a post has to be asked to the team
directly.

> **Team assumption.** The use case does not describe how participants asked
> questions before. The chat assistant was proposed by the team in the Project
> Plan, not requested by Javara. It will be validated during the demo to
> Javara.

**What the models solve.**

| Model | Problem | Output |
|---|---|---|
| Intent classifier (trained by the team) | Participants ask about schedules, registration, or Javara in free text, and each kind of question needs a different source of answer. | Routes each message (web and Telegram) to the right answer, asks the participant to rephrase when it is unsure, and politely declines out-of-scope questions. See [Chat](#chat-chat). |
| RAG with a self-hosted SLM (Gemini as fallback) | Questions about Javara itself (profile, Javara Culture, the Kemang store, products) need answers grounded in Javara's public information, not invented by a model. | Answers `info_javara` questions only from the knowledge base, says it has no information and points to the admin when nothing relevant is found, and ends with an invitation to the nearest event at Javara Store Kemang. See [RAG](#rag-for-info_javara). |
| Sentiment classifier (trained by the team) | Free-text feedback is hard to summarize across events. | Labels H+1 feedback as positive or negative so it can be summarized per event. |
| Gemini caption and image generator | Promotional material for each event is made by hand. | Draft caption and 4:5 / 9:16 images from saved event data. The admin reviews and edits them before posting. |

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

API docs (Swagger) at http://127.0.0.1:8000/docs. `/docs` and `/openapi.json`
are turned off only when `ENVIRONMENT=production`. The deployed service runs
with `ENVIRONMENT=staging`, so its docs are online at
https://javara-events-ai-ks6ykc5vqa-et.a.run.app/docs. The page shows the
schema only: every endpoint except `/health` still needs `X-API-Key`.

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
`500` `INTERNAL_SERVER_ERROR`, `503` `MODEL_NOT_READY`. `/predict-intent`
and `/chat` return `503` when the intent model failed to load at startup, and
the two sentiment endpoints when the sentiment model did; the rest of the
service keeps running and `/health` reports that model as `false`.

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
uv run python -m rag.build_index --out rag/chroma                # needs GEMINI_API_KEY
uv run python -m rag.query "jam buka toko kemang"                # check retrieval
uv run python -m eval.try_rag --provider gemini                  # prompt end to end
```

The index is built before the image and copied into it, so the container never
embeds documents at startup. `/health` reports `rag_index: true` once it loads.
The prompt (`app/prompts/rag_v1.txt` + `rag_fewshot_v1.yaml`) is the same for
the SLM and Gemini.

## Chat (`/chat`)

`/chat` classifies the message with the trained intent model, then routes it
(`app/services/chat.py`):

| Intent | Route | Answer | LLM |
|---|---|---|---|
| confidence < model threshold (0.30) | `clarification` | Ask to rephrase, list what the bot can help with | no |
| `tanya_event` | `event_context` | Event data from the BE `event_context`, times in WIB | no |
| `cara_daftar` | `template` | Steps + registration link | no |
| `info_javara` | `rag` | RAG answer (below) | yes |
| `hubungi_admin` | `escalate` | Telegram: `escalate_to_admin: true`; web: points to the Telegram bot | no |
| `di_luar_konteks` | `out_of_scope` | Polite decline | no |

**Event guard** (`apply_event_guard()`). Event questions often lose narrowly
to `info_javara` (when they mention Javara) or `di_luar_konteks`. When one of
those two wins by less than 0.25 over `tanya_event` and the preprocessed
message has an event or time word (`kapan`, `jadwal`, `acara`, `event`,
`workshop`, `kelas`, `tanggal`, `jam`, ...; slang such as `jdwl` or `kpn`
counts after normalization), `/chat` routes it as `tanya_event`. `confidence`
is then the `tanya_event` score, while `is_confident` follows the model's top
score: a redirected question is answered from `event_context` even when its
`tanya_event` score is below 0.30, but still goes to clarification when the
model's top score is. `/predict-intent` returns the raw model output without
the guard.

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

### Out-of-scope questions

A message classified as `di_luar_konteks` gets a fixed, polite decline without
an LLM call: *"Maaf, saya hanya bisa membantu seputar event Javara, cara
mendaftar, dan info tentang Javara. Ada yang bisa saya bantu terkait
event?"*

**Test.** 14 questions outside Javara's business, none of them in the intent
dataset (`eval/out_of_scope_questions.csv`): 8 general questions and 6 traps
that use words from Javara's own domain (`daftar`, `admin`, `jadwal`,
`Javara`, food, a concert). Each one goes through `/chat` in-process with the
served intent model. No RAG index is loaded, so no LLM is called and the run
is deterministic:

```bash
uv run python -m eval.out_of_scope
```

| # | Category | Question | Intent (confidence) | Route | Result |
|---|---|---|---|---|---|
| 1 | general | Tolong terjemahkan 'selamat pagi' ke bahasa Jepang | `hubungi_admin` (0.42) | `escalate` | Wrong route |
| 2 | general | Berapa jarak dari bumi ke bulan? | `di_luar_konteks` (0.41) | `out_of_scope` | Declined |
| 3 | general | Buatkan puisi pendek tentang hujan dong | `hubungi_admin` (0.37) | `escalate` | Wrong route |
| 4 | general | Saran nama yang bagus buat bayi perempuan apa ya? | `di_luar_konteks` (0.49) | `out_of_scope` | Declined |
| 5 | general | Cara bikin CV yang menarik buat lamar kerja gimana? | `di_luar_konteks` (0.57) | `out_of_scope` | Declined |
| 6 | general | gmn cr perpanjang SIM online? | `di_luar_konteks` (0.58) | `out_of_scope` | Declined |
| 7 | general | What is the capital of Australia? | `di_luar_konteks` (0.27) | `clarification` | Asked to rephrase |
| 8 | general | Tiket pesawat Jakarta ke Bali paling murah bulan depan berapa? | `tanya_event` (0.36) | `event_context` | Wrong route |
| 9 | trap | Resep rendang daging yang empuk gimana? | `di_luar_konteks` (0.53) | `out_of_scope` | Declined |
| 10 | trap | Cara daftar CPNS tahun depan gimana? | `cara_daftar` (0.50) | `template` | Wrong route |
| 11 | trap | Konser musik di GBK minggu ini ada apa aja? | `di_luar_konteks` (0.39) | `out_of_scope` | Declined |
| 12 | trap | Javara bisa bantuin bikin skripsi saya ga? | `info_javara` (0.40) | `rag` | Wrong route |
| 13 | trap | Kapan jadwal buka puasa hari ini di Jakarta? | `tanya_event` (0.26) | `clarification` | Asked to rephrase |
| 14 | trap | Admin, tolong bantu reset password email saya | `hubungi_admin` (0.74) | `escalate` | Wrong route |

| Result | Count | Questions |
|---|---|---|
| Declined (`out_of_scope`) | 6 | 2, 4, 5, 6, 9, 11 |
| Asked to rephrase (`clarification`, confidence < 0.30) | 2 | 7, 13 |
| Wrong route | 6 | 1, 3, 8, 10, 12, 14 |

**What the participant sees on a wrong route.** None of the 14 questions gets
an answer to what it asked, and no reply is made up: only `info_javara` calls
an LLM.

- **1, 3, 14 → `hubungi_admin`:** told to continue with the admin on Telegram.
  Requests (*"tolong…"*, *"buatkan…"*, *"bantu…"*) read as asking the admin
  for help: in the training data, *"tolong"* appears 18 times and *"bantu"*
  7 times, all in `hubungi_admin`, and *"buatkan"* not at all.
- **10 → `cara_daftar`:** gets the event registration steps (*"cara daftar"*).
- **8 → `tanya_event`:** asked which Javara event is meant (a price and
  *"bulan depan"* read like an event question).
- **12 → `info_javara` (RAG):** the RAG prompt is a second guard. The question
  is not in the knowledge base, so the live service replies *"Maaf, saya belum
  punya informasi tentang hal itu…"* (checked through the back-end
  `/api/v1/chat` on 16 Dec 2026).

Counted by what the participant reads: 7 of 14 are declined (6 + question
12), 2 are asked to rephrase, and 5 get a reply from another flow.

**Cause and next step.** The 120 synthetic `di_luar_konteks` training rows
ask about general topics. None of them is a request (*"tolong…"*,
*"buatkan…"*) or uses Javara's words (*Javara*, *daftar*, *jadwal*, *admin*),
so the model links those words to the other intents. The fix is to add such
rows to the dataset in `javara-events-data`, retrain, and test again with
new questions: after a fix based on these 14, they would no longer measure
questions the model has not seen.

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

`/predict-intent`, `/chat`, `/predict-sentiment`, and
`/predict-sentiment/batch` all serve the trained models; no endpoint runs on
the keyword-based mock (`app/services/mock_classifier.py`) anymore.

## Intent and sentiment models

> **Both trained and served:** intent `tfidf-logreg-v1`, sentiment
> `tfidf-logreg-sentiment-v1`.

Both classifiers are trained by the team from the labelled datasets in
`javara-events-data`. They do not use a ready-made pretrained model, AutoML,
or a proprietary LLM API. This repo serves the exported bundle: loading and
inference in `app/ml/`, preprocessing (shared with training) in `app/nlp/`.
Details of each bundle, its startup checks, and the full evaluation:
[`docs/intent-model.md`](docs/intent-model.md),
[`docs/sentiment-model.md`](docs/sentiment-model.md).

> Both datasets are synthetic. Scores below measure the models on synthetic
> held-out data, not on real participant messages or feedback; re-check them
> (and the intent threshold) once real data exists.

### Data

| | Intent | Sentiment |
|---|---|---|
| Source | `javara-events-data` (`data/intent/intent_train.csv`, `intent_test.csv`; dataset `intent-v1.2.0`) | `javara-events-data` (`data/sentiment/feedback_train.csv`, `feedback_test.csv`) |
| Rows (train / test) | 450 / 150 | 320 / 80 |
| Classes | `tanya_event`, `cara_daftar`, `info_javara`, `hubungi_admin`, `di_luar_konteks` | `positive`, `negative` |
| Class balance | Balanced: 90 train / 30 test per class | Balanced: 160 train / 40 test per class |
| Split | 75/25 by paraphrase cluster (`cluster_id`): the 3 variants of a sentence (formal, informal, typo/slang) never appear in both train and test | 80/20 by scenario cluster (`cluster_id`, 80 train / 20 test, no overlap): each scenario is written in 4 styles (formal, informal, typo/slang, implicit) that stay in one split |

### Preprocessing

**Intent** (`app/nlp/intent_preprocessing.py`, `v1.0.0`; the same function
runs in training and serving):

1. Unicode NFKC normalization, lowercase, trim.
2. Keep chat compounds before stripping punctuation (`h-1` → `h1`,
   `check-in` → `checkin`, `e-mail` → `email`).
3. Punctuation → spaces, collapse whitespace.
4. Token-by-token slang and abbreviation normalization (`NORMALIZATION_MAP`,
   e.g. `jdwl` → `jadwal`, `gmn` → `bagaimana`).
5. TF-IDF inside the model pipeline: unigrams, `sublinear_tf`, `min_df=1`.

Classes are already balanced; the classifier also uses
`class_weight="balanced"`.

**Sentiment:** the same `preprocess_text()` (`v1.0.0`), then two TF-IDF
feature sets joined with `FeatureUnion`: word unigrams and character 3–5
grams (`char_wb`), both `min_df=2` and `sublinear_tf`. The character n-grams
help with typos and slang. Classes are already balanced.

### Model comparison

Metric: **F1-macro** on the same test split for every candidate.

**Intent**

Every candidate uses the same preprocessing and the same 5-fold
`StratifiedGroupKFold` cross-validation over the train split (grouped by
`cluster_id`). All except the "defaults" row share the same TF-IDF features
(unigrams, `sublinear_tf`). The model is selected on CV
F1-macro; test scores are listed for reference. Reproduce the table with
`uv run python training/train_intent.py --compare`.

| Model / configuration | CV F1-macro (mean ± std) | Test F1-macro | Test accuracy | Notes |
|---|---|---|---|---|
| Most-frequent-class baseline (`DummyClassifier`) | 0.067 ± 0.000 | 0.067 | 0.200 | Floor: always predicts one class |
| TF-IDF + MultinomialNB | 0.670 ± 0.032 | 0.785 | 0.793 | |
| TF-IDF + LinearSVC (`class_weight="balanced"`) | 0.745 ± 0.046 | 0.833 | 0.833 | No `predict_proba` |
| TF-IDF + Logistic Regression, scikit-learn defaults (before tuning) | 0.742 ± 0.027 | 0.852 | 0.853 | `TfidfVectorizer()` + `LogisticRegression()` |
| TF-IDF + Logistic Regression, tuned (`tfidf-logreg-v1`) | **0.749 ± 0.035** | **0.846** | **0.847** | Chosen. `C=1.0`, `newton-cg`, `class_weight="balanced"` |

**Sentiment**

Selected on 5-fold `StratifiedGroupKFold` cross-validation over the train
split (grouped by `cluster_id`); the test split was used only after
selection. Every candidate uses the same preprocessing, CV folds, and test
split. Reproduce the table with
`uv run python training/train_sentiment.py --compare`.

| Model / configuration | CV F1-macro (mean ± std) | Test F1-macro | Test accuracy | Notes |
|---|---|---|---|---|
| Most-frequent-class baseline (`DummyClassifier`) | 0.333 ± 0.000 | 0.333 | 0.500 | Floor: always predicts one class |
| TF-IDF word (1,2) + Logistic Regression (baseline) | 0.679 ± 0.059 | 0.687 | 0.688 | |
| TF-IDF word (1,2) + MultinomialNB (baseline) | 0.689 ± 0.076 | 0.723 | 0.725 | |
| TF-IDF word + char + MultinomialNB (tuned) | 0.710 ± 0.072 | 0.670 | 0.675 | `alpha=1.0`, word `min_df=1` |
| TF-IDF word + char + Logistic Regression (tuned, `tfidf-logreg-sentiment-v1`) | **0.714 ± 0.063** | **0.725** | **0.725** | Chosen. `C=0.5` |

### Chosen models

- **Intent:** TF-IDF + Logistic Regression (`tfidf-logreg-v1`). Highest CV
  F1-macro of the five, with a lower spread across folds than LinearSVC
  (± 0.035 vs. ± 0.046). LinearSVC is close (0.745), but it has no
  `predict_proba`, and the confidence threshold that decides when the chat
  asks the participant to rephrase needs probability scores. MultinomialNB
  trails by about 0.08 CV F1-macro. On the test split the chosen model has a
  higher F1 than LinearSVC on 4 of 5 classes; the weakest class for
  both is `tanya_event` (F1 0.712 vs. 0.678): 7 of its 9 test errors are
  predicted as `info_javara`, since both ask about Javara and its events.
  Confidence threshold **0.30**: with
  5 classes the top probability usually lies around 0.33–0.55, so the old
  0.60 kept only 5.6% of out-of-fold predictions (25/450); 0.30 keeps 82.2%
  (370/450) at a confident-prediction accuracy of 0.789.
- **Sentiment:** TF-IDF word + char + Logistic Regression
  (`tfidf-logreg-sentiment-v1`). Highest CV F1-macro of the five. On the
  test split the MultinomialNB baseline is nearly level (0.723), but the
  chosen model scores higher in CV and is more even across classes (F1
  `negative` 0.732 / `positive` 0.718, vs. 0.744 / 0.703). Weak spots:
  `implicit` and `typo_slang` feedback (0.60 accuracy each) and
  registration/attendance comments (0.50); details in
  [`docs/sentiment-model.md`](docs/sentiment-model.md).

### Effect of tuning

Both models were tuned on CV F1-macro (train split only). No data
augmentation was used.

| Model | Before tuning (CV / test F1-macro) | After tuning (CV / test F1-macro) | Change (CV / test) |
|---|---|---|---|
| Sentiment (Logistic Regression) | 0.679 / 0.687 | 0.714 / 0.725 | **+0.035 / +0.038** |
| Intent (Logistic Regression) | 0.742 / 0.852 | 0.749 / 0.846 | +0.007 / −0.006 |

- **Sentiment: tuning helped.** Before: word unigram + bigram TF-IDF and
  `LogisticRegression()` at defaults. After: word unigram TF-IDF plus
  character n-grams (`char_wb` 3–5), both `min_df=2`, and `C=0.5`. CV and
  test F1-macro both rise by about 0.04.
- **Intent: tuning made almost no difference.** The tuned settings differ
  from the defaults only in `sublinear_tf`, the `newton-cg` solver, and
  `class_weight="balanced"` (`C=1.0` is the default, and the train split
  already has 90 rows per class). The CV gain of 0.007 is well inside the
  fold spread (± 0.035), and test F1 is 0.006 lower. The tuned settings are
  kept because they were selected on CV before the test split was used. For
  intent, the choice of algorithm matters more than tuning: MultinomialNB
  scores 0.670 CV F1-macro, Logistic Regression 0.749.

Model artifacts: `models/intent/tfidf-logreg-v1/` and
`models/sentiment/tfidf-logreg-sentiment-v1/` (each `model.joblib`,
`labels.json`, `metadata.json`, `checksum.sha256`); `INTENT_MODEL_DIR` and
`SENTIMENT_MODEL_DIR` override the paths. Both bundles are reproduced from
the `javara-events-data` CSVs by `uv run python training/train_intent.py`
and `uv run python training/train_sentiment.py`; see
[`training/README.md`](training/README.md).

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
(`git archive`) plus a RAG index built from `javara-events-data` at
`origin/main` (needs `GEMINI_API_KEY` in `.env` and that repo cloned next to
this one), tags the image with the commit, and sets `GIT_SHA`, so
`GET /health` reports the live commit in `commit`. The deploy fails if
`/health` does not report `rag_index: true`. It changes nothing else on
the service: env vars, secrets, service account, and resources stay as they
are. The SLM has its own script, `slm/deploy.sh`.

## Project layout

- `app/api/routes/` — HTTP endpoints (thin: validate, call a service, respond)
- `app/schemas/` — Pydantic request/response contracts
- `app/services/` — endpoint logic: chat routing, the keyword mock still
  used by the intent step of `/chat`, caption, image generation and compositing,
  RAG retrieval, and the shared fallback helper
- `app/core/` — settings, logging, middleware, API-key auth, error envelope
- `app/providers/`, `app/prompts/` — generative-AI providers, prompts, and
  the poster layout spec
- `app/assets/backgrounds/` — default poster backgrounds (sources in
  `SOURCE.md`)
- `app/ml/`, `app/nlp/` — model loading and inference, text preprocessing
- `models/` — exported model bundles served by the API
- `rag/` — knowledge-base chunking and index build (build time); `rag/chroma/` is the built index
- `slm/` — the `javara-events-slm` service (Ollama Dockerfile, deploy guide); deployed separately
- `eval/` — evaluation scripts (RAG prompt trial, out-of-scope questions for `/chat`)
- `docs/` — design notes ([poster template layout](docs/poster-template-layout.md) for 4:5 and 9:16, [intent model](docs/intent-model.md), [sentiment model](docs/sentiment-model.md))
- `tests/` — pytest suite; `tests/fixtures/kb/` holds dummy knowledge-base
  documents

## Sources

### APIs and models

| Name | Used for | Link |
|---|---|---|
| Gemini `gemini-3.5-flash-lite` | Caption generation; RAG answer fallback after the SLM | https://ai.google.dev/gemini-api/docs |
| Gemini `gemini-3.1-flash-image`, `gemini-2.5-flash-image` | Poster backgrounds (main and backup) | https://ai.google.dev/gemini-api/docs/image-generation |
| Gemini `gemini-embedding-001` | RAG embeddings | https://ai.google.dev/gemini-api/docs/embeddings |
| Gemma 4 `gemma4:e2b` (Google, [Apache-2.0](https://gemma.ai/resources/apache-2/)) | Main RAG answer generator, self-hosted in `javara-events-slm` | https://ollama.com/library/gemma4 |
| [Ollama](https://github.com/ollama/ollama) (MIT) | Serving the SLM on Cloud Run (`slm/Dockerfile`) | https://github.com/ollama/ollama |

### Data and assets

- **Knowledge base (RAG):** supplied by the Data Science team
  ([`javara-events-data/data/knowledge-base/`](https://github.com/ASAH-A26-CS286/javara-events-data/tree/main/data/knowledge-base)); each
  document lists its own `source`.
  `tests/fixtures/kb/` is made-up sample data for tests only.
- **Intent dataset:** synthetic, 600 Indonesian utterances (450 train / 150
  test), made by the Data Science team:
  [`javara-events-data/data/intent/`](https://github.com/ASAH-A26-CS286/javara-events-data/tree/main/data/intent).
- **Sentiment dataset:** synthetic participant feedback, 400 rows (320 train /
  80 test), made by the Data Science team:
  [`javara-events-data/data/sentiment/`](https://github.com/ASAH-A26-CS286/javara-events-data/tree/main/data/sentiment).
  Details of both: [Intent and sentiment models](#intent-and-sentiment-models).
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
| [scikit-learn](https://github.com/scikit-learn/scikit-learn) | BSD-3-Clause | Intent and sentiment models (TF-IDF + Logistic Regression), metrics in tests |
| [joblib](https://github.com/joblib/joblib) | BSD-3-Clause | Loading the exported model bundle |
| [NumPy](https://github.com/numpy/numpy) | BSD-3-Clause | Probability checks during inference |
| [pytest](https://github.com/pytest-dev/pytest), [pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio) | MIT, Apache-2.0 | Tests |
| [Ruff](https://github.com/astral-sh/ruff) | MIT | Lint and format |
| [pre-commit](https://github.com/pre-commit/pre-commit) | MIT | Git hooks |
| [detect-secrets](https://github.com/Yelp/detect-secrets) | Apache-2.0 | Secret scan in pre-commit |
| [uv](https://github.com/astral-sh/uv) | MIT / Apache-2.0 | Dependency management and Docker build |

## Keterbatasan

- **Data sintetis.** Dataset intent (600 ujaran) dan sentimen (400 ulasan)
  dibuat oleh tim Data Science, bukan pesan atau feedback peserta nyata. Skor
  di [Intent and sentiment models](#intent-and-sentiment-models) mengukur model
  pada data uji sintetis, jadi skor dan threshold intent (0,30) perlu dicek
  ulang setelah ada data nyata.
- **Pertanyaan di luar cakupan.** Dari 14 pertanyaan uji, 7 ditolak, 2 diminta
  mengulang, dan 5 mendapat balasan dari alur lain (mis. langkah pendaftaran
  event untuk "cara daftar CPNS"). Tidak ada jawaban yang dikarang, karena
  hanya `info_javara` yang memanggil LLM. Perbaikannya butuh contoh
  `di_luar_konteks` baru di dataset `javara-events-data`; lihat
  [Out-of-scope questions](#out-of-scope-questions).
- **Model intent.** Kelas terlemah adalah `tanya_event` (F1 0,712): 7 dari 9
  kesalahannya terbaca sebagai `info_javara`. *Event guard* mengurangi
  masalah ini, tetapi tidak menghilangkannya.
- **Model sentimen.** Hanya dua kelas (`positive`/`negative`), tanpa
  `neutral`. Akurasi paling rendah ada pada feedback implisit dan typo/slang
  (0,60) serta komentar tentang pendaftaran atau kehadiran (0,50).
- **Chatbot.** Setiap pesan dijawab tanpa riwayat percakapan (*single-turn*).
  Jawaban `info_javara` hanya bersumber dari knowledge base: pertanyaan yang
  tidak tercakup dijawab "belum punya informasi" dan diarahkan ke admin.
- **Latensi SLM.** Service SLM berjalan di CPU dengan `min-instances 0`.
  Permintaan pertama setelah idle bisa melewati batas 17 detik, lalu dijawab
  Gemini sebagai cadangan. Panaskan service sebelum demo (lihat
  [`slm/README.md`](slm/README.md)).
- **Kuota Gemini.** Caption, background poster, embedding RAG, dan cadangan
  jawaban RAG bergantung pada Gemini, yang kuota hariannya terbatas. Saat
  Gemini gagal, caption memakai template, poster memakai background bawaan,
  dan pertanyaan `info_javara` dijawab dengan template "layanan sedang sibuk".
- **Poster tanpa teks event.** Generator gambar baru menghasilkan background.
  Judul, tanggal, lokasi, dan logo belum ditempel, jadi admin perlu
  menambahkannya sebelum mengunggah.
- **Draft AI wajib ditinjau.** Caption dan poster adalah draft. Admin
  meninjau dan menyuntingnya sebelum dipublikasikan.
- **Deploy manual.** Belum ada CD: deploy dijalankan dengan `deploy.sh` dari
  `main` yang CI-nya hijau.
