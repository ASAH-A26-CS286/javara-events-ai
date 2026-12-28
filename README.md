# javara-events-ai

[![CI](https://github.com/ASAH-A26-CS286/javara-events-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/ASAH-A26-CS286/javara-events-ai/actions/workflows/ci.yml)

AI service internal untuk **Javara Events**: klasifikasi intent dan sentimen, generator konten promosi (caption dan poster), serta asisten chat "Tanya Javara" berbasis RAG. Service ini hanya dipanggil oleh back-end (`javara-events-api`) dengan API key internal, tidak pernah langsung oleh front-end.

> Bagian dari **Javara Events** (Capstone Asah 2026, Tim **A26-CS286**):
> [web](https://github.com/ASAH-A26-CS286/javara-events-web) · [api](https://github.com/ASAH-A26-CS286/javara-events-api) · [ai](https://github.com/ASAH-A26-CS286/javara-events-ai) · [data](https://github.com/ASAH-A26-CS286/javara-events-data) · Live: [/health](https://javara-events-ai-ks6ykc5vqa-et.a.run.app/health) · Swagger: [/docs](https://javara-events-ai-ks6ykc5vqa-et.a.run.app/docs) · PIC: **Naufal (AI Engineer)** · **Aminadab (AI Engineer)**

README di sub-folder ([`rag/`](rag/README.md), [`slm/`](slm/README.md), [`training/`](training/README.md)) berisi detail teknis per modul dan sengaja ditulis dalam bahasa Inggris.

---

## 1. Masalah & Solusi

Javara mengadakan event bersama restoran, chef, dan komunitas untuk mendatangkan pengunjung ke *flagship store* Kemang. Event bersifat kondisional, bisa berlangsung di toko atau di tempat mitra, dan dipromosikan lewat Instagram.

**Pengguna.** Peserta dan calon pengunjung, yang butuh informasi event dan cara mendaftar. Tim admin Javara, yang menyiapkan materi promosi dan meninjau feedback peserta.

**Sebelum prototype ini.** Javara belum punya sistem pendaftaran event maupun layanan tanya-jawab peserta. Detail event sampai ke peserta lewat unggahan Instagram, dan hal yang tidak tertulis di unggahan harus ditanyakan langsung ke tim.

> **Asumsi tim.** Use case tidak menjelaskan bagaimana peserta bertanya sebelumnya. Asisten chat diusulkan tim di Project Plan, bukan diminta Javara, dan akan divalidasi saat demo ke Javara.

**Masalah yang diselesaikan model:**

| Model | Masalah | Hasil |
| --- | --- | --- |
| Klasifikasi intent (dilatih tim) | Peserta bertanya soal jadwal, pendaftaran, atau Javara dengan teks bebas, dan tiap jenis pertanyaan butuh sumber jawaban berbeda. | Mengarahkan setiap pesan (web dan Telegram) ke jawaban yang tepat, meminta peserta mengulang saat ragu, dan menolak sopan pertanyaan di luar cakupan. Lihat [§5.2](#52-asisten-chat-chat). |
| RAG dengan SLM self-hosted (Gemini sebagai cadangan) | Pertanyaan tentang Javara (profil, Javara Culture, toko Kemang, produk) harus dijawab dari informasi publik Javara, bukan dikarang model. | Menjawab pertanyaan `info_javara` hanya dari knowledge base, menyatakan belum punya informasi dan mengarahkan ke admin bila tidak ada yang relevan, lalu ditutup dengan ajakan ke event terdekat di Javara Store Kemang. Lihat [§5.3](#53-rag-untuk-info_javara). |
| Klasifikasi sentimen (dilatih tim) | Feedback teks bebas sulit diringkas lintas event. | Memberi label positif atau negatif pada feedback H+1 agar bisa diringkas per event. |
| Generator caption dan gambar (Gemini) | Materi promosi setiap event dibuat manual. | Draft caption dan gambar 4:5 / 9:16 dari data event tersimpan. Admin meninjau dan menyuntingnya sebelum diunggah. |

---

## 2. Tech Stack

- **Runtime & Bahasa:** Python `3.12` ([.python-version](.python-version)), FastAPI, Uvicorn, Pydantic, `uv` (manajemen dependensi)
- **Machine Learning:** scikit-learn (TF-IDF + Logistic Regression untuk intent dan sentimen), joblib, NumPy
- **Generative AI & RAG:** Gemini lewat `google-genai` (teks, gambar, embedding), ChromaDB (vector store), Ollama + Gemma 4 `gemma4:e2b` (SLM self-hosted), Pillow (komposisi poster)
- **Cloud:** Google Cloud Run (service `javara-events-ai` dan `javara-events-slm`, region `asia-southeast2`)
- **Kualitas Kode & Pengujian:** `ruff` (lint + format), `pytest` + `pytest-asyncio`, `pre-commit` + `detect-secrets`, GitHub Actions CI

---

## 3. Menjalankan Secara Lokal

### Prasyarat

- Python `3.12` dan [`uv`](https://github.com/astral-sh/uv)
- API key Gemini. Key ini wajib diisi: tanpa key, service tidak bisa start.

### Instalasi & Menjalankan

```bash
# 1. Instal dependensi (termasuk tooling dev)
uv sync --group dev

# 2. Salin template environment, lalu isi minimal INTERNAL_API_KEY dan GEMINI_API_KEY
cp .env.template .env

# 3. Jalankan server pengembangan (http://127.0.0.1:8000)
uv run uvicorn app.main:app --reload
```

Swagger ada di http://127.0.0.1:8000/docs. `/docs` dan `/openapi.json` hanya dimatikan saat `ENVIRONMENT=production`. Service yang ter-deploy berjalan dengan `ENVIRONMENT=staging`, jadi dokumentasinya online di https://javara-events-ai-ks6ykc5vqa-et.a.run.app/docs. Halaman itu hanya menampilkan skema: setiap endpoint kecuali `/health` tetap butuh `X-API-Key`.

### Variabel Environment

`.env` di-gitignore. Selain dua variabel wajib, semua variabel sudah punya nilai default yang berjalan.

| Variabel | Default | Fungsi |
| --- | --- | --- |
| `INTERNAL_API_KEY` | wajib diisi | API key yang dikirim back-end lewat header `X-API-Key` |
| `GEMINI_API_KEY` | wajib diisi | Akses Gemini (caption, gambar, embedding, cadangan jawaban RAG) |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Model teks untuk caption dan cadangan jawaban RAG |
| `GEMINI_IMAGE_MODEL`, `GEMINI_IMAGE_FALLBACK_MODEL` | `gemini-3.1-flash-image`, `gemini-2.5-flash-image` | Model background poster (utama dan cadangan) |
| `GEMINI_EMBEDDING_MODEL` | `gemini-embedding-001` | Embedding RAG |
| `SLM_URL` | kosong | URL service SLM; kosong = tanpa langkah SLM |
| `SLM_MODEL` | `gemma4:e2b` | Tag model Ollama; harus sama dengan image SLM |
| `SLM_USE_ID_TOKEN` | `false` | `true` di Cloud Run (service SLM privat) |
| `CHAT_DEADLINE_SECONDS` | `27` | Total waktu `/chat` |
| `RAG_SLM_TIMEOUT_SECONDS` | `17` | Batas waktu langkah SLM |
| `RAG_GEMINI_TIMEOUT_SECONDS` | `8` | Batas waktu langkah Gemini |
| `ENVIRONMENT` | `local` | `local`, `staging`, atau `production`; `/docs` mati hanya di `production` |
| `LOG_LEVEL` | `INFO` | Level log |

---

## 4. Penggunaan (Endpoint & Swagger)

| Method & path | Auth | Fungsi |
| --- | --- | --- |
| `GET /health` | tanpa | Status service dan model yang termuat |
| `POST /predict-intent` | `X-API-Key` | Klasifikasi pesan peserta ke salah satu dari 5 intent |
| `POST /predict-sentiment` | `X-API-Key` | Klasifikasi sentimen feedback (`positive` / `negative`) |
| `POST /predict-sentiment/batch` | `X-API-Key` | Klasifikasi hingga 100 feedback dalam satu panggilan |
| `POST /chat` | `X-API-Key` | Mengarahkan pesan sesuai intent lalu membalas |
| `POST /generate-caption` | `X-API-Key` | Caption promosi untuk event (Gemini, cadangan template) |
| `POST /generate-image` | `X-API-Key` | Poster promosi 4:5 dan 9:16 (Gemini, cadangan background bawaan) |

Intent: `tanya_event`, `cara_daftar`, `info_javara`, `hubungi_admin`, `di_luar_konteks`.

Bentuk request dan response mengikuti kontrak API tim (`api-contract.md` di `javara-events-pm`). Error memakai format standar (`success: false`, `error.code`, `meta.timestamp`), terdokumentasi di `/docs` sebagai `ErrorResponse`: `401` `UNAUTHORIZED`, `422` `VALIDATION_ERROR`, `500` `INTERNAL_SERVER_ERROR`, `503` `MODEL_NOT_READY`.

`/predict-intent` dan `/chat` mengembalikan `503` jika model intent gagal dimuat saat startup, begitu pula dua endpoint sentimen jika model sentimen gagal dimuat. Bagian service lain tetap berjalan, dan `/health` melaporkan model tersebut `false`.

---

## 5. Model AI, Chat & Generator Konten

### 5.1 Model Intent & Sentimen

> **Keduanya dilatih dan dilayani service ini:** intent `tfidf-logreg-v1`, sentimen `tfidf-logreg-sentiment-v2`.

Kedua model klasifikasi dilatih tim dari dataset berlabel di `javara-events-data`. Keduanya tidak memakai model pretrained siap pakai, AutoML, maupun API LLM proprietary. Repo ini melayani bundle hasil ekspor: pemuatan dan inferensi di `app/ml/`, preprocessing (sama dengan saat pelatihan) di `app/nlp/`. Detail setiap bundle, pemeriksaan saat startup, dan evaluasi lengkap: [`docs/intent-model.md`](docs/intent-model.md) dan [`docs/sentiment-model.md`](docs/sentiment-model.md).

> Kedua dataset adalah **data sintetis**. Skor di bawah mengukur model pada data uji sintetis, bukan pesan atau feedback peserta nyata. Skor dan threshold intent perlu dicek ulang setelah ada data nyata.

#### Data

| | Intent | Sentimen |
| --- | --- | --- |
| Sumber | `javara-events-data` (`data/intent/intent_train.csv`, `intent_test.csv`; dataset `intent-v1.2.0`) | `javara-events-data` (`data/sentiment/feedback_train.csv`, `feedback_train_supplement.csv`, `feedback_test.csv`, `feedback_challenge.csv`) |
| Baris (latih / uji) | 450 / 150 | 860 (320 utama + 540 suplemen) / 80, ditambah 100 baris set tantangan |
| Kelas | `tanya_event`, `cara_daftar`, `info_javara`, `hubungi_admin`, `di_luar_konteks` | `positive`, `negative` |
| Keseimbangan kelas | Seimbang: 90 latih / 30 uji per kelas | Seimbang: 430 latih / 40 uji / 50 tantangan per kelas |
| Pembagian | 75/25 per klaster parafrasa (`cluster_id`): 3 varian satu kalimat (formal, informal, typo/slang) tidak pernah muncul di latih dan uji sekaligus | 80/20 per klaster skenario (`cluster_id`, 80 latih / 20 uji, tanpa overlap): tiap skenario ditulis dalam 4 gaya (formal, informal, typo/slang, implisit) yang tetap di satu bagian. Suplemen hanya untuk latih, set tantangan hanya untuk evaluasi |

#### Preprocessing

**Intent** (`app/nlp/intent_preprocessing.py`, `v1.0.0`; fungsi yang sama dipakai saat pelatihan dan saat melayani):

1. Normalisasi Unicode NFKC, huruf kecil, trim.
2. Pertahankan gabungan kata khas chat sebelum tanda baca dibuang (`h-1` → `h1`, `check-in` → `checkin`, `e-mail` → `email`).
3. Tanda baca → spasi, rapatkan spasi.
4. Normalisasi slang dan singkatan per token (`NORMALIZATION_MAP`, mis. `jdwl` → `jadwal`, `gmn` → `bagaimana`).
5. TF-IDF di dalam pipeline model: unigram, `sublinear_tf`, `min_df=1`.

Kelas sudah seimbang; classifier juga memakai `class_weight="balanced"`.

**Sentimen** (`app/nlp/sentiment_preprocessing.py`, `sentiment-v1.0.0`): langkah 1–4 di atas, ditambah:

1. Huruf yang diulang tiga kali atau lebih dipendekkan (`bangettt` → `banget`).
2. Dua kata setelah kata negasi ditandai (`tidak enak` → `tidak neg_enak`), sampai tanda baca atau kata sambung. TF-IDF tidak melihat urutan kata, jadi tanpa tanda ini "enak" dan "tidak enak" berbagi fitur yang sama.
3. TF-IDF di dalam pipeline model: unigram kata (`min_df=1`) dan n-gram karakter 2–5 (`char_wb`, `min_df=2`), keduanya `sublinear_tf`. N-gram karakter membantu menangani typo dan slang.

#### Perbandingan Model

Metrik: **F1-macro** pada split uji yang sama untuk semua kandidat.

**Intent.** Semua kandidat memakai preprocessing yang sama dan cross-validation 5-fold `StratifiedGroupKFold` atas split latih (dikelompokkan per `cluster_id`). Semua kecuali baris "default" memakai fitur TF-IDF yang sama (unigram, `sublinear_tf`). Model dipilih berdasarkan F1-macro CV; skor uji dicantumkan sebagai rujukan. Reproduksi tabel: `uv run python training/train_intent.py --compare`.

| Model / konfigurasi | CV F1-macro (mean ± std) | Test F1-macro | Test accuracy | Catatan |
| --- | --- | --- | --- | --- |
| Baseline kelas terbanyak (`DummyClassifier`) | 0.067 ± 0.000 | 0.067 | 0.200 | Batas bawah: selalu menebak satu kelas |
| TF-IDF + MultinomialNB | 0.670 ± 0.032 | 0.785 | 0.793 | |
| TF-IDF + LinearSVC (`class_weight="balanced"`) | 0.745 ± 0.046 | 0.833 | 0.833 | Tanpa `predict_proba` |
| TF-IDF + Logistic Regression, default scikit-learn (sebelum tuning) | 0.742 ± 0.027 | 0.852 | 0.853 | `TfidfVectorizer()` + `LogisticRegression()` |
| TF-IDF + Logistic Regression, tuned (`tfidf-logreg-v1`) | **0.749 ± 0.035** | **0.846** | **0.847** | Dipilih. `C=1.0`, `newton-cg`, `class_weight="balanced"` |

**Sentimen.** v1 sering salah pada ulasan pendek. Data latihnya tidak memuat kata seperti "bagus", "enak", dan "jelek", dan negasi tidak dibedakan. v2 menambah data suplemen dan penandaan negasi. CV 5-fold `StratifiedGroupKFold` dinilai hanya pada 320 baris latih utama, supaya baris dengan dan tanpa suplemen sebanding. Set tantangan berisi 100 ulasan pendek dan negasi yang tidak dipakai melatih. Reproduksi tabel: `uv run python training/train_sentiment.py --compare`; pemilihan konfigurasi: `--tune`.

| Model / konfigurasi | CV F1-macro (mean ± std) | Test F1-macro | Tantangan F1-macro | Catatan |
| --- | --- | --- | --- | --- |
| Baseline kelas terbanyak (`DummyClassifier`) | 0.333 ± 0.000 | 0.333 | 0.333 | Batas bawah |
| v1: TF-IDF kata + karakter + Logistic Regression | 0.714 ± 0.063 | 0.725 | 0.589 | Model sebelumnya |
| v1 + penandaan negasi | 0.715 ± 0.067 | 0.737 | 0.603 | |
| v1 + data suplemen | 0.729 ± 0.017 | 0.736 | 0.719 | |
| v1 + penandaan negasi + data suplemen | 0.742 ± 0.018 | 0.762 | 0.758 | |
| Fitur v2 + MultinomialNB | 0.752 ± 0.021 | 0.774 | 0.798 | Setara v2; selisih di bawah std antar-fold |
| **v2: fitur v2 + Logistic Regression** (`tfidf-logreg-sentiment-v2`) | **0.748 ± 0.020** | **0.749** | **0.788** | Dipilih. `C=4.0` |

#### Model Terpilih

- **Intent:** TF-IDF + Logistic Regression (`tfidf-logreg-v1`).
  - F1-macro CV tertinggi dari kelima kandidat, dengan sebaran antar-fold lebih kecil daripada LinearSVC (± 0,035 vs. ± 0,046).
  - LinearSVC hampir setara (0,745), tetapi tidak punya `predict_proba`, padahal threshold yang menentukan kapan chat meminta peserta mengulang butuh skor probabilitas. MultinomialNB tertinggal sekitar 0,08 F1-macro CV.
  - Di split uji, model terpilih punya F1 lebih tinggi daripada LinearSVC pada 4 dari 5 kelas. Kelas terlemah keduanya adalah `tanya_event` (F1 0,712 vs. 0,678): 7 dari 9 kesalahannya diprediksi sebagai `info_javara`, karena keduanya bertanya tentang Javara dan event-nya. Confusion matrix dan skor per kelas: [`docs/intent-model.md`](docs/intent-model.md#analisis-error-data-test-n--150).
  - **Threshold keyakinan 0,30.** Dengan 5 kelas, probabilitas tertinggi biasanya berada di 0,33–0,55. Threshold lama 0,60 hanya meloloskan 5,6% prediksi out-of-fold (25/450); 0,30 meloloskan 82,2% (370/450) dengan akurasi prediksi yakin 0,789.
- **Sentimen:** TF-IDF kata + karakter + Logistic Regression (`tfidf-logreg-sentiment-v2`).
  - Kenaikan terbesar ada pada ulasan pendek: 60 → 79 dari 100 ulasan tantangan benar. Pada split uji lama kenaikannya kecil (58 → 60 dari 80).
  - Penandaan negasi dan data suplemen saling melengkapi: masing-masing sendiri memberi hasil lebih rendah daripada gabungannya.
  - Titik lemah: feedback `implicit` (akurasi 0,60) dan komentar soal pendaftaran/kehadiran (0,50) belum membaik. Detail di [`docs/sentiment-model.md`](docs/sentiment-model.md).

#### Efek Tuning

Kedua model di-tuning berdasarkan F1-macro CV (hanya data latih). Model intent tidak memakai data tambahan; model sentimen memakai data suplemen.

| Model | Sebelum tuning (CV / test F1-macro) | Sesudah tuning (CV / test F1-macro) | Perubahan (CV / test) |
| --- | --- | --- | --- |
| Sentimen (v1 → v2) | 0.714 / 0.725 | 0.748 / 0.749 | **+0.034 / +0.024** |
| Intent (Logistic Regression) | 0.742 / 0.852 | 0.749 / 0.846 | +0.007 / −0.006 |

- **Sentimen: data dan preprocessing lebih berpengaruh daripada hyperparameter.** Pada data latih gabungan, konfigurasi terbaik tanpa penandaan negasi mencapai F1-macro CV 0,628, sedangkan dengan penandaan 0,732. Di antara konfigurasi dengan penandaan negasi, sepuluh teratas hanya terpaut 0,01.
- **Intent: tuning hampir tidak berpengaruh.**
  - Setelan tuned hanya berbeda dari default pada `sublinear_tf`, solver `newton-cg`, dan `class_weight="balanced"` (`C=1.0` adalah default, dan split latih sudah 90 baris per kelas).
  - Kenaikan CV 0,007 jauh di dalam sebaran antar-fold (± 0,035), dan F1 uji turun 0,006. Setelan tuned tetap dipakai karena dipilih lewat CV sebelum split uji dipakai.
  - Untuk intent, pilihan algoritma lebih berpengaruh daripada tuning: MultinomialNB 0,670 F1-macro CV, Logistic Regression 0,749.

**Artefak model:** `models/intent/tfidf-logreg-v1/` dan `models/sentiment/tfidf-logreg-sentiment-v2/` (masing-masing `model.joblib`, `labels.json`, `metadata.json`, `checksum.sha256`). Path bisa diganti lewat `INTENT_MODEL_DIR` dan `SENTIMENT_MODEL_DIR`. Bundle sentimen v1 tetap disimpan untuk rollback: arahkan `SENTIMENT_MODEL_DIR` ke `models/sentiment/tfidf-logreg-sentiment-v1`. Kedua bundle direproduksi dari CSV `javara-events-data` dengan `uv run python training/train_intent.py` dan `uv run python training/train_sentiment.py`; lihat [`training/README.md`](training/README.md).

### 5.2 Asisten Chat (`/chat`)

`/chat` mengklasifikasi pesan dengan model intent, lalu mengarahkannya (`app/services/chat.py`):

| Intent | Rute | Jawaban | LLM |
| --- | --- | --- | --- |
| keyakinan < threshold model (0,30) | `clarification` | Minta peserta mengulang, sebutkan hal yang bisa dibantu bot | tidak |
| `tanya_event` | `event_context` | Data event dari `event_context` yang dikirim back-end, waktu dalam WIB | tidak |
| `cara_daftar` | `template` | Langkah pendaftaran + tautan daftar | tidak |
| `info_javara` | `rag` | Jawaban RAG (di bawah) | ya |
| `hubungi_admin` | `escalate` | Telegram: `escalate_to_admin: true`; web: diarahkan ke bot Telegram | tidak |
| `di_luar_konteks` | `out_of_scope` | Penolakan sopan | tidak |

**Event guard** (`apply_event_guard()`).
- Pertanyaan event sering kalah tipis dari `info_javara` (saat menyebut Javara) atau `di_luar_konteks`.
- Jika salah satu dari keduanya menang dengan selisih kurang dari 0,25 atas `tanya_event`, dan pesan yang sudah dipreprocess memuat kata event atau waktu (`kapan`, `jadwal`, `acara`, `event`, `workshop`, `kelas`, `tanggal`, `jam`, ...; slang seperti `jdwl` atau `kpn` ikut terhitung setelah normalisasi), `/chat` mengarahkannya sebagai `tanya_event`.
- `confidence` lalu memakai skor `tanya_event`, sedangkan `is_confident` mengikuti skor tertinggi model. Pertanyaan yang dialihkan tetap dijawab dari `event_context` walau skor `tanya_event`-nya di bawah 0,30, tetapi tetap masuk klarifikasi jika skor tertinggi model di bawah 0,30.
- `/predict-intent` mengembalikan output mentah model tanpa guard.

Hanya `info_javara` yang memakai LLM, jadi rute lain tetap berjalan saat semua provider mati. Rantai jawaban `info_javara` (`rag.answer_question()`), dalam batas 27 detik (timeout back-end 30 detik − 3 detik):

1. Embed pertanyaan (Gemini, 3 detik) lalu ambil potongan dari ChromaDB. Jika tidak ada potongan relevan, jawab "belum punya informasi, hubungi admin" tanpa memanggil LLM (`model_used: "template"`, `fallback_used: false`).
2. SLM self-hosted (`javara-events-slm`, 17 detik, cukup untuk cold start) → Gemini `GEMINI_MODEL` (8 detik) → template "layanan sedang sibuk, hubungi admin". Output yang kosong setelah dibersihkan dihitung gagal.
3. Index yang tidak ada atau embedding yang gagal juga berakhir di template tersebut.

Setiap jawaban ditutup dengan ajakan ke event terdekat (Javara Store Kemang didahulukan), yang dibangun dari `event_context`. `model_used` berisi tag SLM, model Gemini, atau `template`; `fallback_used` bernilai `true` setiap kali langkah pertama tidak menjawab. Langkah dan hasilnya dicatat di log per request. Tanpa `SLM_URL`, Gemini menjadi langkah pertama. Variabel terkait ada di [§3](#variabel-environment).

#### Pertanyaan di Luar Cakupan

Pesan yang diklasifikasi `di_luar_konteks` mendapat penolakan sopan yang tetap, tanpa memanggil LLM: *"Maaf, saya hanya bisa membantu seputar event Javara, cara mendaftar, dan info tentang Javara. Ada yang bisa saya bantu terkait event?"*

**Uji.** 14 pertanyaan di luar bisnis Javara yang tidak ada di dataset intent (`eval/out_of_scope_questions.csv`):
- **8 pertanyaan umum** dan **6 jebakan** yang memakai kata dari domain Javara sendiri (`daftar`, `admin`, `jadwal`, `Javara`, makanan, konser).
- Setiap pertanyaan dijalankan lewat `/chat` di dalam proses, dengan model intent yang dilayani.
- Index RAG tidak dimuat, jadi tidak ada LLM yang dipanggil dan hasilnya deterministik.

```bash
uv run python -m eval.out_of_scope
```

| # | Kategori | Pertanyaan | Intent (keyakinan) | Rute | Hasil |
| --- | --- | --- | --- | --- | --- |
| 1 | umum | Tolong terjemahkan 'selamat pagi' ke bahasa Jepang | `hubungi_admin` (0.42) | `escalate` | Salah rute |
| 2 | umum | Berapa jarak dari bumi ke bulan? | `di_luar_konteks` (0.41) | `out_of_scope` | Ditolak |
| 3 | umum | Buatkan puisi pendek tentang hujan dong | `hubungi_admin` (0.37) | `escalate` | Salah rute |
| 4 | umum | Saran nama yang bagus buat bayi perempuan apa ya? | `di_luar_konteks` (0.49) | `out_of_scope` | Ditolak |
| 5 | umum | Cara bikin CV yang menarik buat lamar kerja gimana? | `di_luar_konteks` (0.57) | `out_of_scope` | Ditolak |
| 6 | umum | gmn cr perpanjang SIM online? | `di_luar_konteks` (0.58) | `out_of_scope` | Ditolak |
| 7 | umum | What is the capital of Australia? | `di_luar_konteks` (0.27) | `clarification` | Diminta mengulang |
| 8 | umum | Tiket pesawat Jakarta ke Bali paling murah bulan depan berapa? | `tanya_event` (0.36) | `event_context` | Salah rute |
| 9 | jebakan | Resep rendang daging yang empuk gimana? | `di_luar_konteks` (0.53) | `out_of_scope` | Ditolak |
| 10 | jebakan | Cara daftar CPNS tahun depan gimana? | `cara_daftar` (0.50) | `template` | Salah rute |
| 11 | jebakan | Konser musik di GBK minggu ini ada apa aja? | `di_luar_konteks` (0.39) | `out_of_scope` | Ditolak |
| 12 | jebakan | Javara bisa bantuin bikin skripsi saya ga? | `info_javara` (0.40) | `rag` | Salah rute |
| 13 | jebakan | Kapan jadwal buka puasa hari ini di Jakarta? | `tanya_event` (0.26) | `clarification` | Diminta mengulang |
| 14 | jebakan | Admin, tolong bantu reset password email saya | `hubungi_admin` (0.74) | `escalate` | Salah rute |

| Hasil | Jumlah | Pertanyaan |
| --- | --- | --- |
| Ditolak (`out_of_scope`) | 6 | 2, 4, 5, 6, 9, 11 |
| Diminta mengulang (`clarification`, keyakinan < 0,30) | 2 | 7, 13 |
| Salah rute | 6 | 1, 3, 8, 10, 12, 14 |

**Yang dilihat peserta saat salah rute.** Tidak satu pun dari 14 pertanyaan mendapat jawaban atas yang ditanyakan, dan tidak ada jawaban yang dikarang, karena hanya `info_javara` yang memanggil LLM.

- **1, 3, 14 → `hubungi_admin`:** diminta melanjutkan dengan admin di Telegram. Permintaan (*"tolong…"*, *"buatkan…"*, *"bantu…"*) terbaca sebagai meminta bantuan admin: di data latih, *"tolong"* muncul 18 kali dan *"bantu"* 7 kali, semuanya di `hubungi_admin`, sedangkan *"buatkan"* tidak muncul sama sekali.
- **10 → `cara_daftar`:** mendapat langkah pendaftaran event (*"cara daftar"*).
- **8 → `tanya_event`:** ditanya event Javara mana yang dimaksud (harga dan *"bulan depan"* terbaca seperti pertanyaan event).
- **12 → `info_javara` (RAG):** prompt RAG menjadi penjaga kedua. Pertanyaannya tidak ada di knowledge base, jadi service live menjawab *"Maaf, saya belum punya informasi tentang hal itu…"* (dicek lewat back-end `/api/v1/chat` pada 16 Desember 2026).

Dihitung dari yang dibaca peserta: 7 dari 14 ditolak (6 + pertanyaan 12), 2 diminta mengulang, dan 5 mendapat balasan dari alur lain.

**Penyebab dan langkah berikutnya.** Ke-120 baris sintetis `di_luar_konteks` di data latih bertanya soal topik umum. Tidak satu pun berupa permintaan (*"tolong…"*, *"buatkan…"*) atau memakai kata Javara (*Javara*, *daftar*, *jadwal*, *admin*), sehingga model mengaitkan kata-kata itu dengan intent lain. Perbaikannya: tambahkan baris seperti itu ke dataset di `javara-events-data`, latih ulang, lalu uji lagi dengan pertanyaan baru. Setelah perbaikan berbasis 14 pertanyaan ini, ke-14 pertanyaan itu tidak lagi mengukur pertanyaan yang belum pernah dilihat model.

### 5.3 RAG untuk `info_javara`

Pertanyaan tentang Javara (profil, Javara Culture, toko Kemang, produk, FAQ event) dijawab dari knowledge base yang disediakan tim Data Science, memakai ChromaDB dan embedding Gemini (`gemini-embedding-001`). Detail, format berkas knowledge base, dan catatan kalibrasi ada di [`rag/README.md`](rag/README.md).

```bash
uv run python -m rag.build_index --out rag/chroma                # butuh GEMINI_API_KEY
uv run python -m rag.query "jam buka toko kemang"                # cek hasil retrieval
uv run python -m eval.try_rag --provider gemini                  # uji prompt dari awal sampai akhir
```

Index dibangun sebelum image dibuat lalu disalin ke dalamnya, jadi container tidak pernah meng-embed dokumen saat startup. `/health` melaporkan `rag_index: true` setelah index termuat. Prompt (`app/prompts/rag_v1.txt` + `rag_fewshot_v1.yaml`) sama untuk SLM dan Gemini.

### 5.4 Layanan SLM (`slm/`)

`javara-events-slm` adalah Ollama dengan model yang sudah dimasukkan ke image, di-deploy sebagai service Cloud Run privat tersendiri.
- Hanya service ini yang boleh memanggilnya (IAM `roles/run.invoker`, ID token dikirim oleh `app/providers/slm.py`). Deploy dengan `slm/deploy.sh`.
- Nama model punya satu sumber, `ARG SLM_MODEL` di `slm/Dockerfile`. Skrip deploy memakainya untuk image dan untuk `SLM_MODEL` di service ini, dan `tests/test_slm_config.py` menjaga default lain tetap sama.
- Ketidakcocokan model atau izin saat runtime dicatat di level `ERROR`.

Detail, pemeriksaan akses privat, warm-up, dan cara membandingkan kandidat model ada di [`slm/README.md`](slm/README.md).

### 5.5 Generator Caption

`/generate-caption` (`app/services/caption.py`) menulis draft caption Instagram dari data event.
- **Rantai:** Gemini (10 detik) → template dari data event, dalam batas 22 detik (timeout back-end 25 detik − 3 detik).
- **Saat Gemini gagal:** error, kuota habis, timeout, dan caption yang tidak lolos pemeriksaan isi semuanya jatuh ke template dengan HTTP `200`, `fallback_used: true`, dan `model_used: "template"`.
- **Pemeriksaan isi:** caption Gemini hanya diterima jika memuat judul event, tanggal dan jam mulai WIB, lokasi, dan tautan pendaftaran, serta tidak memuat nama fiktif dari contoh few-shot.
- **Hashtag** ditambahkan di akhir, selalu ditutup `#JavaraIndonesia`.
- **Prompt:** `app/prompts/caption_v2.txt` dengan `caption_fewshot_v2.yaml` dan `brand_profile_v1.yaml`. Versi v2 membuang field biaya, jam selesai, dan alamat dari v1 karena kontrak tidak mengirimnya.

### 5.6 Generator Gambar

`/generate-image` (`app/services/image.py`) mengembalikan satu draft poster per rasio yang diminta, dalam bentuk PNG base64: 1080×1350 (4:5) dan 1080×1920 (9:16). Rasio diproses paralel dalam batas 42 detik (timeout back-end 45 detik − 3 detik). Per rasio:

1. **Arketipe layout.** Dipilih dari kata kunci di judul dan tema event (mis. *festival* → `V4_SPLIT_PANEL`, *pasar* → `V3_BOTANICAL_LIGHT`, *hutan* → `V2_ATMOSPHERIC_CENTER`, selain itu `V1_EDITORIAL_DARK`). Arketipe diambil dari `app/prompts/layout_spec_v2.json` dan menentukan di mana background menyisakan ruang kosong untuk teks.
2. **Background.** Gemini `gemini-3.1-flash-image` (18 detik) → Gemini cadangan `gemini-2.5-flash-image` (18 detik) → background bawaan (`app/assets/backgrounds/`, dibuat untuk `V1_EDITORIAL_DARK`). Prompt: `app/prompts/image_v2.txt` ditambah komposisi dan negative prompt arketipe; prompt meminta background tanpa teks, dan `is_regenerate: true` menambahkan variasi.
3. **Komposisi** (`app/services/image_compose.py`, Pillow, jatah 3 detik, praktiknya di bawah 0,3 detik). Background di-crop ke tengah dan diubah ukurannya sesuai kanvas. Lalu area teks digelapkan dengan scrim adaptif (makin terang background di zona itu, makin pekat scrim-nya), atau ditutup panel solid untuk `V4_SPLIT_PANEL`. Setelah itu teks event ditempel di zona arketipe: logo, tema (eyebrow), judul kapital, tanggal dan jam mulai WIB, lokasi, serta "Bersama" + kolaborator. Bila background tepat di belakang suatu elemen teks masih terlalu ramai (subjek gambar masuk ke area teks), elemen itu diberi latar lembut: gelap pada tema gelap, warna kertas pada tema terang. Hasilnya di-encode sebagai PNG. Jika background tidak terbaca, teks tidak muat, atau hasilnya lebih dari 5 MB, proses diulang sekali dengan background bawaan.

**Hasil dan error:**
- `model_used` dan `fallback_used` dilaporkan per gambar (`model_used: "default-background"` untuk langkah terakhir).
- Error provider, kuota, dan timeout tidak pernah menjadi error HTTP: response tetap `200` selama minimal satu rasio berhasil.
- Rasio yang semua langkahnya gagal berstatus `status: "failed"` dengan `error.code: "IMAGE_PIPELINE_FAILED"`. Response `500` hanya jika semua rasio gagal.
- Setiap gambar paling besar 5 MB.

**Teks pada poster:**
- Teks selalu ditempel oleh service ini, tidak pernah digambar model gambar, jadi judul, tanggal, dan lokasi tidak bisa salah eja.
- Judul memakai langkah ukuran font arketipe (auto-wrap, batas baris). Judul panjang terus mengecil sampai 32 px dan boleh memakai ruang subtitle yang tidak terpakai. Panjang barisnya diseimbangkan supaya tidak ada satu kata tersisa sendirian di baris terakhir. Judul tidak pernah dipotong; judul sampai 200 karakter (batas back-end) selalu muat.
- Tema ditulis dengan labelnya, bukan kodenya: `shop` → Belanja, `eat` → Kuliner, `learn` → Kelas & Belajar, `artisan_collab` → Kolaborasi Artisan, `workshop_tasting` → Workshop & Cicip (sama dengan label di web). Tema teks bebas ditulis apa adanya.
- Tema dan kolaborator opsional: zona eyebrow dan footer kanan dibiarkan kosong jika tidak ada.
- Pada 9:16, footer kanan menjauhi 140 px di tepi kanan supaya tidak tertutup tombol interaksi.
- Logo: wordmark teks "JAVARA" (DejaVu Serif Bold). Jika berkas `app/assets/logo/logo_white.png` atau `logo_dark.png` ditambahkan, PNG itu yang dipakai.
- Zona, warna, dan font per arketipe ada di [`docs/poster-template-layout.md`](docs/poster-template-layout.md).

---

## 6. Pengujian & Kualitas Kode

| Perintah | Fungsi |
| :-- | :-- |
| `uv run pytest` | Jalankan seluruh test di [tests/](tests/) |
| `uv run ruff check .` / `uv run ruff format --check .` | Lint dan cek format |
| `uv run python -m eval.out_of_scope` | Uji 14 pertanyaan di luar cakupan ([§5.2](#pertanyaan-di-luar-cakupan)) |
| `uv run python -m eval.promo_sheet generate` / `summarize` | Buat lembar penilaian draft promosi dari generator live, lalu hitung rekap skornya |
| `uv run python training/train_intent.py --compare` / `training/train_sentiment.py --compare` | Reproduksi tabel perbandingan model ([§5.1](#perbandingan-model)) |

- **Ringkasan bukti pengujian:** **367 test lulus, 1 di-skip** di 22 file `pytest`. Test yang di-skip adalah uji paritas 150 sampel model intent, yang hanya berjalan jika `INTENT_TEST_CSV` diarahkan ke `intent_test.csv` dari `javara-events-data`.
- **Tanpa panggilan eksternal:** test tidak pernah memanggil Gemini atau SLM. Provider dan compositor gambar diganti fake (lihat `tests/test_caption.py`, `tests/test_image.py`, `tests/test_rag_chain.py`, `tests/test_slm.py`). Test rantai fallback di `tests/test_image.py` juga memakai compositor palsu; `tests/test_image_compose.py` menjalankan compositor asli.
- **CI otomatis ([.github/workflows/ci.yml](.github/workflows/ci.yml)):** menjalankan `uv sync --frozen`, `ruff check`, `ruff format --check`, dan `pytest` pada setiap PR dan push ke `main`.
- **Pre-commit hook ([.pre-commit-config.yaml](.pre-commit-config.yaml)):** `ruff` dan `detect-secrets` berjalan sebelum commit lokal.
- **Evaluasi draft promosi:** caption dan poster asli dari generator (revisi `javara-events-ai-00010-p7s`) untuk 10 event uji yang mencakup kelima kode tema dan keempat layout poster, dinilai 2 penilai dengan rubrik project plan: ketepatan, kelengkapan, keterbacaan, layout & rasio (skala 1–5; lulus jika rata-rata tiap kriteria ≥ 4,0 dan tidak ada skor ketepatan di bawah 4). Hasil: **lulus ambang**, dengan rata-rata ketepatan 4,95, kelengkapan 5,00, keterbacaan 4,45, serta layout & rasio 4,45, dan skor ketepatan terendah 4. Catatan penilai yang berulang: background kadang tidak menggambarkan kegiatan (tenun ikat dan bambu di Event 10, jamuan di Event 8), teks di layout botanical sedikit menimpa ilustrasi, dan poster story menyisakan area kosong di bawah. Lembar dan rekap: [`eval/penilaian-event-uji.md`](eval/penilaian-event-uji.md).

---

## 7. Deploy

Service berjalan di Cloud Run (`javara-events-ai`, region `asia-southeast2`). Deploy dari `main` yang mutakhir:

```bash
git switch main && git pull
DRY_RUN=1 ./deploy.sh   # hanya pemeriksaan, mencetak perintah
./deploy.sh
```

- **Pengaman:** `deploy.sh` menolak berjalan kecuali `HEAD` sama dengan `origin/main`, berkas yang di-track bersih, dan CI lulus di commit tersebut.
- **Isi image:** hanya berkas yang sudah di-commit (`git archive`) ditambah index RAG yang dibangun dari `javara-events-data` di `origin/main`. Ini butuh `GEMINI_API_KEY` di `.env` dan repo `javara-events-data` di-clone bersebelahan dengan repo ini.
- **Jejak versi:** image diberi tag commit dan `GIT_SHA` di-set, sehingga `GET /health` melaporkan commit yang live di field `commit`. Deploy gagal jika `/health` tidak melaporkan `rag_index: true`.
- **Yang tidak diubah:** env var, secret, service account, dan resource service tetap seperti sebelumnya.
- **SLM** punya skrip sendiri, `slm/deploy.sh`.

---

## 8. Struktur Folder

```text
javara-events-ai/
├── .github/workflows/ci.yml   # CI: ruff (lint + format) dan pytest
├── app/
│   ├── api/routes/            # Endpoint HTTP (tipis: validasi, panggil service, kirim respons)
│   ├── schemas/               # Kontrak request/response Pydantic
│   ├── services/              # Logika endpoint: routing chat, caption, gambar & komposisi, RAG, helper fallback
│   ├── core/                  # Settings, logging, middleware, autentikasi API key, format error
│   ├── providers/             # Provider generative AI (Gemini, SLM)
│   ├── prompts/               # Prompt, few-shot, profil brand, dan spesifikasi layout poster
│   ├── assets/backgrounds/    # Background poster bawaan (sumber di SOURCE.md)
│   ├── assets/fonts/          # Font poster (Noto, DejaVu) beserta lisensinya
│   ├── ml/                    # Pemuatan model dan inferensi
│   └── nlp/                   # Preprocessing teks (sama dengan saat pelatihan)
├── models/                    # Bundle model hasil ekspor yang dilayani API (intent & sentimen)
├── training/                  # Pipeline pelatihan dan perbandingan model intent & sentimen
├── rag/                       # Chunking knowledge base dan build index (saat build); rag/chroma/ = index hasil build
├── slm/                       # Service javara-events-slm (Dockerfile Ollama, panduan deploy); di-deploy terpisah
├── eval/                      # Uji RAG, uji pertanyaan di luar cakupan, lembar penilaian draft promosi
├── docs/                      # Catatan desain: layout poster, model intent, model sentimen
├── tests/                     # Suite pytest; tests/fixtures/kb/ berisi dokumen knowledge base dummy
├── deploy.sh                  # Deploy service ke Cloud Run
├── pyproject.toml             # Dependensi, konfigurasi ruff dan pytest
└── .env.template              # Template variabel environment
```

---

## 9. Sumber Data, Aset & Lisensi

### API & Model

| Nama | Dipakai untuk | Tautan |
| --- | --- | --- |
| Gemini `gemini-3.5-flash-lite` | Generator caption; cadangan jawaban RAG setelah SLM | https://ai.google.dev/gemini-api/docs |
| Gemini `gemini-3.1-flash-image`, `gemini-2.5-flash-image` | Background poster (utama dan cadangan) | https://ai.google.dev/gemini-api/docs/image-generation |
| Gemini `gemini-embedding-001` | Embedding RAG | https://ai.google.dev/gemini-api/docs/embeddings |
| Gemma 4 `gemma4:e2b` (Google, [Apache-2.0](https://gemma.ai/resources/apache-2/)) | Generator jawaban RAG utama, self-hosted di `javara-events-slm` | https://ollama.com/library/gemma4 |
| [Ollama](https://github.com/ollama/ollama) (MIT) | Menjalankan SLM di Cloud Run (`slm/Dockerfile`) | https://github.com/ollama/ollama |

### Data & Aset

- **Knowledge base (RAG):** disediakan tim Data Science ([`javara-events-data/data/knowledge-base/`](https://github.com/ASAH-A26-CS286/javara-events-data/tree/main/data/knowledge-base)); setiap dokumen mencantumkan `source`-nya sendiri. `tests/fixtures/kb/` adalah data contoh karangan, khusus untuk test.
- **Dataset intent:** data sintetis, 600 ujaran bahasa Indonesia (450 latih / 150 uji), dibuat tim Data Science: [`javara-events-data/data/intent/`](https://github.com/ASAH-A26-CS286/javara-events-data/tree/main/data/intent).
- **Dataset sentimen:** feedback peserta sintetis, 400 baris utama (320 latih / 80 uji), 540 baris suplemen latih, dan 100 baris set tantangan: [`javara-events-data/data/sentiment/`](https://github.com/ASAH-A26-CS286/javara-events-data/tree/main/data/sentiment). Detail keduanya ada di [§5.1](#51-model-intent--sentimen).
- **Profil brand** (`app/prompts/brand_profile_v1.yaml`): dokumen use case Javara x Dicoding, artikel media publik tentang Javara, dan analisis unggahan Instagram publik. Setiap poin di berkas itu menyebut sumbernya.
- **Background poster bawaan:** dibuat dengan Gemini; detail di [`app/assets/backgrounds/SOURCE.md`](app/assets/backgrounds/SOURCE.md).
- **Font poster** (`app/assets/fonts/`): Noto Serif dan Noto Sans dari [notofonts](https://github.com/notofonts/latin-greek-cyrillic) (SIL Open Font License 1.1, `OFL.txt`), serta DejaVu Serif Bold dari [DejaVu Fonts](https://github.com/dejavu-fonts/dejavu-fonts) 2.37 (lisensi Bitstream Vera, `LICENSE-DejaVu.txt`).

### Lisensi Library Open-Source Utama

| Library | Lisensi | Dipakai untuk |
| --- | --- | --- |
| [FastAPI](https://github.com/fastapi/fastapi) | MIT | HTTP API dan `/docs` |
| [Uvicorn](https://github.com/encode/uvicorn) | BSD-3-Clause | ASGI server |
| [Pydantic](https://github.com/pydantic/pydantic) dan [pydantic-settings](https://github.com/pydantic/pydantic-settings) | MIT | Skema request/response, settings dari `.env` |
| [google-genai](https://github.com/googleapis/python-genai) | Apache-2.0 | Klien Gemini (teks, gambar, embedding) |
| [ChromaDB](https://github.com/chroma-core/chroma) | Apache-2.0 | Vector store RAG |
| [HTTPX](https://github.com/encode/httpx) | BSD-3-Clause | Klien HTTP |
| [PyYAML](https://github.com/yaml/pyyaml) | MIT | Berkas prompt, few-shot, dan profil brand |
| [Pillow](https://github.com/python-pillow/Pillow) | MIT-CMU | Komposisi poster: background ke kanvas, scrim, teks event, encoding PNG |
| [scikit-learn](https://github.com/scikit-learn/scikit-learn) | BSD-3-Clause | Model intent dan sentimen (TF-IDF + Logistic Regression), metrik di test |
| [joblib](https://github.com/joblib/joblib) | BSD-3-Clause | Memuat bundle model hasil ekspor |
| [NumPy](https://github.com/numpy/numpy) | BSD-3-Clause | Pemeriksaan probabilitas saat inferensi |
| [pytest](https://github.com/pytest-dev/pytest), [pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio) | MIT, Apache-2.0 | Test |
| [Ruff](https://github.com/astral-sh/ruff) | MIT | Lint dan format |
| [pre-commit](https://github.com/pre-commit/pre-commit) | MIT | Git hooks |
| [detect-secrets](https://github.com/Yelp/detect-secrets) | Apache-2.0 | Pemindaian secret di pre-commit |
| [uv](https://github.com/astral-sh/uv) | MIT / Apache-2.0 | Manajemen dependensi dan build Docker |

---

## 10. Keterbatasan

- **Data sintetis.** Dataset intent (600 ujaran) dan sentimen (400 ulasan utama, 540 suplemen, 100 tantangan) dibuat oleh tim Data Science, bukan pesan atau feedback peserta nyata. Skor di [§5.1](#51-model-intent--sentimen) mengukur model pada data uji sintetis, jadi skor dan threshold intent (0,30) perlu dicek ulang setelah ada data nyata.
- **Pertanyaan di luar cakupan.** Dari 14 pertanyaan uji, 7 ditolak, 2 diminta mengulang, dan 5 mendapat balasan dari alur lain (mis. langkah pendaftaran event untuk "cara daftar CPNS"). Tidak ada jawaban yang dikarang, karena hanya `info_javara` yang memanggil LLM. Perbaikannya butuh contoh `di_luar_konteks` baru di dataset `javara-events-data`; lihat [Pertanyaan di Luar Cakupan](#pertanyaan-di-luar-cakupan).
- **Model intent.** Kelas terlemah adalah `tanya_event` (F1 0,712): 7 dari 9 kesalahannya terbaca sebagai `info_javara`. *Event guard* mengurangi masalah ini, tetapi tidak menghilangkannya.
- **Model sentimen.** Hanya dua kelas (`positive`/`negative`), tanpa `neutral`. Akurasi paling rendah ada pada feedback implisit (0,60) dan komentar tentang pendaftaran atau kehadiran (0,50). Ulasan positif lebih sering salah dibaca negatif daripada sebaliknya (recall `positive` 0,68, `negative` 0,83 di split uji).
- **Chatbot.** Setiap pesan dijawab tanpa riwayat percakapan (*single-turn*). Jawaban `info_javara` hanya bersumber dari knowledge base: pertanyaan yang tidak tercakup dijawab "belum punya informasi" dan diarahkan ke admin.
- **Latensi SLM.** Service SLM berjalan di CPU dengan `min-instances 0`. Permintaan pertama setelah idle bisa melewati batas 17 detik, lalu dijawab Gemini sebagai cadangan. Panaskan service sebelum demo (lihat [`slm/README.md`](slm/README.md)).
- **Kuota Gemini.** Caption, background poster, embedding RAG, dan cadangan jawaban RAG bergantung pada Gemini, yang kuota hariannya terbatas. Saat Gemini gagal, caption memakai template, poster memakai background bawaan, dan pertanyaan `info_javara` dijawab dengan template "layanan sedang sibuk".
- **Logo poster.** Logo masih berupa wordmark teks karena aset logo resmi belum ada. Kontras teks bergantung pada background mengikuti kontrak spasial arketipe. Background Gemini yang melanggarnya diredam dengan latar lembut di belakang teks, sehingga teks tetap terbaca, tetapi subjek yang masuk ke area teks ikut tersamar.
- **Draft AI wajib ditinjau.** Caption dan poster adalah draft. Admin meninjau dan menyuntingnya sebelum dipublikasikan.
- **Deploy manual.** Belum ada CD: deploy dijalankan dengan `deploy.sh` dari `main` yang CI-nya hijau.
