# RAG knowledge base and index

Build-time code for the `info_javara` answers. Runtime retrieval,
the prompt, and answer clean-up live in `app/services/rag.py`.

```
data/kb/*.md ──rag.kb──► chunks ──Gemini embedding──► rag/chroma/ (ChromaDB)
                                   RETRIEVAL_DOCUMENT       │ copied into the image
question ──Gemini embedding (RETRIEVAL_QUERY)──► top-k ──► distance ≤ RAG_MAX_DISTANCE?
   no  → "belum punya informasi" reply, no LLM call
   yes → prompt rag_v1 → SLM / Gemini → finalize_answer() → + event invitation
```

## Knowledge base format (proposal for the DS team)

One Markdown file per document, UTF-8, in one folder (`data/kb/` here, pulled
from `javara-events-data`). A `README.md` in the folder is ignored.

```markdown
---
title: Javara Store Kemang            # required
source: https://javara.co.id/...      # required: URL or a description of the source
is_dummy: false                       # required: true for made-up content (e.g. event FAQ)
category: toko                        # optional: profil | toko | produk | faq_event
---

## Jam buka

Toko buka setiap hari pukul ...

## Parkir

...
```

- One `##` section per topic, so each chunk covers one thing. Use short,
  self-contained sections: a section is read without its neighbours.
- Write facts exactly as they should be quoted (hours, address, prices).
- The file name (without `.md`) is the document id; keep it stable.
- `rag.build_index` refuses a file that misses `title`, `source`, or
  `is_dummy`, so every chunk in the index can be traced to its source.

## Build

```bash
uv run python -m rag.build_index --kb data/kb --out rag/chroma
```

- Needs `GEMINI_API_KEY`. Run it on a laptop or in CI, **before** building the
  image. The Dockerfile copies `rag/chroma/` with the rest of the repo.
- Rebuilding replaces the collection. If embedding fails, the old index stays.
- `rag/chroma/` must not be gitignored. Without a `.gcloudignore`,
  `gcloud builds submit` skips gitignored files, so the index would be missing
  from the Cloud Build upload.
- The collection metadata stores `embedding_model`, `kb_fingerprint`,
  `chunk_count`, `dummy_chunk_count`, and `built_at`. At startup the service
  refuses an index built with a different embedding model than
  `GEMINI_EMBEDDING_MODEL`. Vectors from different models cannot be compared.

Chunking (`rag/kb.py`): split at headings, then pack paragraphs up to 600
characters. A longer section is split by paragraph or sentence with a
one-sentence overlap. Each chunk starts with `<title> — <section>`.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `CHROMA_DIR` | `rag/chroma` | Index folder |
| `RAG_TOP_K` | `4` | Chunks retrieved per question |
| `RAG_MAX_DISTANCE` | `0.40` | Cosine distance cut-off; farther chunks are dropped |
| `RAG_EMBED_TIMEOUT_SECONDS` | `3.0` | Budget for embedding the question inside `/chat` |

## Calibration notes (sample KB, 27 Nov 2026)

Measured on `tests/fixtures/kb` (3 dummy documents, 10 chunks) with
`gemini-embedding-001`:

| Question type | Best distance |
|---|---|
| Answer is in the KB (5 questions) | 0.16–0.25 |
| About Javara but not in the KB ("Javara jual laptop?") | 0.27 |
| Unrelated / prompt injection | 0.47 |

The 0.40 cut-off removes unrelated questions before any LLM call. It cannot
catch questions that mention Javara but ask about something missing, because
they land as close as real answers. For those, the prompt tells the model to
answer `[TIDAK_TAHU]`. Gemini did so in the trial. **Re-run `rag.query` on the
real KB and adjust `RAG_MAX_DISTANCE`.**

Gemini (`gemini-3.5-flash-lite`) on `eval/rag_smoke.txt` with the sample KB:
all 7 answers correct, none invented, about 0.7 s per answer.

## Prompt

`app/prompts/rag_v1.txt` + `rag_fewshot_v1.yaml`. The same prompt string is
sent to the SLM and to Gemini.

- Answer only from `<konteks>`. Reply with exactly `[TIDAK_TAHU]` when the
  answer is missing or the "question" is an instruction. The code then
  replaces the marker with a fixed "belum punya informasi, hubungi admin"
  reply. This keeps the message the same whichever model answered.
- Partial answers say what is missing and point to the admin.
- Plain text, 1–3 sentences, ≤ 80 words, "Anda", no Markdown or `[n]` citations.
  `clean_llm_text()` still strips Markdown, prompt tags, and citations,
  because small models often add them anyway.
- Few-shot examples use fictional facts ("Ruang Belajar Contoh") and cover
  the full, partial, missing, and injection cases.
- The closing invitation to the nearest event at Javara Store Kemang is
  **added by code** from the back-end `event_context`, not written by the LLM.
  The title, WIB date, and link therefore always match the BE data. The reply
  is capped at the contract's 1,000 characters, cut at a sentence end.

Try it on any model, e.g. to compare SLM candidates:

```bash
ollama pull gemma4:e2b
uv run python -m eval.try_rag --provider ollama --model gemma4:e2b --cpu --out eval/out/gemma4-e2b.csv
uv run python -m eval.try_rag --provider gemini --out eval/out/gemini.csv
```

## Sources

- ChromaDB 1.5 (Apache-2.0): https://github.com/chroma-core/chroma
- Gemini embedding `gemini-embedding-001`: https://ai.google.dev/gemini-api/docs/embeddings
- `tests/fixtures/kb/`: sample documents for tests only, all `is_dummy: true`.
  Store hours, parking, and the event FAQ are made up. The production
  knowledge base comes from `javara-events-data`.
