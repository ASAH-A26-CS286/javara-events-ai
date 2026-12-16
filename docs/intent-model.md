# Model Klasifikasi Intent — `tfidf-logreg-v1`

Cara service ini memuat dan melayani model intent 5 kelas di `POST /predict-intent`. Data latih, preprocessing, perbandingan model, dan alasan pemilihan ada di [README](../README.md#51-model-intent--sentimen).

> [!IMPORTANT]
> Model dilatih dan dievaluasi dengan **dataset sintetis** (`intent-v1.2.0`: 450 baris train, 150 baris test, `is_synthetic_dataset: true`). Threshold `0.30` dan kalibrasi probabilitas perlu dievaluasi ulang dengan log percakapan nyata sebelum dianggap final.

## Ringkasan model

| | |
|---|---|
| `model_version` (dikirim sebagai `model_used`) | `tfidf-logreg-v1` |
| Algoritma | Pipeline scikit-learn: TF-IDF unigram + Logistic Regression (`C=1.0`, `newton-cg`, `class_weight="balanced"`) |
| Skor | `predict_proba`, dinormalisasi agar jumlahnya 1 |
| Threshold | `0.30` (dibaca dari `metadata.json`) |
| Preprocessing | `app/nlp/intent_preprocessing.py`, `v1.0.0` |
| Runtime | Python 3.12, scikit-learn 1.9.x, joblib 1.6.x |
| Test F1-macro / akurasi | 0.8457 / 0.8467 (150 baris test sintetis) |

## Analisis error (data test, n = 150)

Confusion matrix model terpilih di `intent_test.csv` (30 baris per kelas). Baris adalah label aktual, kolom adalah prediksi:

| Aktual \ Prediksi | `cara_daftar` | `di_luar_konteks` | `hubungi_admin` | `info_javara` | `tanya_event` |
|---|:---:|:---:|:---:|:---:|:---:|
| **`cara_daftar`** | **25** | 0 | 2 | 0 | 3 |
| **`di_luar_konteks`** | 1 | **24** | 1 | 0 | 4 |
| **`hubungi_admin`** | 2 | 0 | **28** | 0 | 0 |
| **`info_javara`** | 0 | 0 | 0 | **29** | 1 |
| **`tanya_event`** | 0 | 1 | 1 | 7 | **21** |

| Kelas | Precision | Recall | F1 |
|---|:---:|:---:|:---:|
| `cara_daftar` | 0.893 | 0.833 | 0.862 |
| `di_luar_konteks` | 0.960 | 0.800 | 0.873 |
| `hubungi_admin` | 0.875 | 0.933 | 0.903 |
| `info_javara` | 0.806 | 0.967 | 0.879 |
| `tanya_event` | 0.724 | 0.700 | 0.712 |

- **`tanya_event` → `info_javara`** adalah kesalahan terbesar. 7 dari 9 pesan `tanya_event` yang salah diprediksi sebagai `info_javara`, dan ketujuh prediksi `info_javara` yang salah berasal dari `tanya_event`. Pesan-pesan itu menyebut Javara atau kolaboratornya tanpa nama event yang jelas (mis. "Weekend ini di Javara Kemang ada acara apa aja?", "fine dining jvra sm chef sp kolaborasinya?"). Akibatnya, pertanyaan tentang event bisa dijawab lewat RAG, bukan dari data event yang dikirim back-end.
- **`di_luar_konteks` jarang salah tebak, tetapi sering terlewat.** Precision-nya tertinggi (0.960), tetapi 6 dari 30 pesan di luar konteks lolos ke kelas lain, 4 di antaranya ke `tanya_event` (pertanyaan kurs dolar dan perawatan kaktus). Pesan seperti itu dijawab dengan konteks event, bukan ditolak.
- **`tanya_event` juga menarik kesalahan dari kelas lain:** 3 pesan `cara_daftar` dan 4 pesan `di_luar_konteks`. Dari 29 prediksi `tanya_event`, 8 salah (precision 0.724).
- **`cara_daftar` ↔ `hubungi_admin`** tertukar 2 kali ke tiap arah. Pesannya menyebut pendaftaran sekaligus meminta bantuan admin, mis. "Dapatkah pihak admin mengirimkan kembali tautan formulir kegiatan ke nomor saya?" (`cara_daftar`) dan "Saya tidak sengaja salah mengetikkan alamat surel saya pada formulir pendaftaran" (`hubungi_admin`).

Angka ini tersimpan di `metadata.json` (`metrics.confusion_matrix`, `metrics.per_class_test`). `training/train_intent.py` mencetak dan merekamnya setiap kali melatih ulang, dan uji paritas di bawah mencocokkan confusion matrix bundle dengan metadata.

## Isi bundle

Bundle ada di `models/intent/tfidf-logreg-v1/`. Path bisa diganti lewat env `INTENT_MODEL_DIR`.

| Berkas | Isi |
|---|---|
| `model.joblib` | Pipeline TF-IDF + Logistic Regression. Tidak bergantung pada kode kustom saat di-unpickle: preprocessing dijalankan di luar pipeline. |
| `labels.json` | Urutan 5 label, sama dengan `model.classes_` |
| `metadata.json` | Versi, threshold, metrik CV/test (termasuk confusion matrix dan skor per kelas), hyperparameter, versi preprocessing dan hash-nya |
| `checksum.sha256` | SHA-256 dari `model.joblib`, `labels.json`, `metadata.json` (format `sha256sum`, dua spasi) |

## Pemeriksaan saat startup

Model dimuat sekali di `lifespan` (`app/main.py`) lewat `load_intent_classifier()` (`app/ml/intent_classifier.py`). Loader menolak bundle jika:

1. Salah satu dari 4 berkas tidak ada.
2. Checksum salah satu berkas tidak cocok, atau `checksum.sha256` tidak memuat tepat 3 berkas itu.
3. `metadata.json` tidak lengkap, atau threshold di luar rentang `(0, 1)`.
4. `preprocessing_version` berbeda dengan `PREPROCESSING_VERSION` di runtime.
5. Versi major.minor scikit-learn di artefak berbeda dengan versi runtime.
6. Urutan label di `labels.json`, `metadata.label_order`, dan `model.classes_` tidak sama, atau himpunan labelnya berbeda dengan enum `Intent`.
7. Model tidak punya `predict_proba`, atau satu kali inferensi uji (smoke test) gagal.

Kalau pemuatan gagal, termasuk karena error tak terduga di luar pemeriksaan di atas, service **tetap jalan**. Error dicatat di log, `/health` melaporkan `models_loaded.intent: false`, dan `/predict-intent` menjawab `503 MODEL_NOT_READY`. Endpoint lain tidak terpengaruh.

## Perilaku `POST /predict-intent`

Request `{"text": "..."}` (1–500 karakter setelah strip), header `X-API-Key` wajib.

```json
{
  "intent": "tanya_event",
  "confidence": 0.4849,
  "is_confident": true,
  "threshold": 0.3,
  "model_used": "tfidf-logreg-v1",
  "scores": {
    "cara_daftar": 0.1885,
    "di_luar_konteks": 0.1194,
    "hubungi_admin": 0.1326,
    "info_javara": 0.0745,
    "tanya_event": 0.4849
  }
}
```

Contoh di atas untuk teks "Kapan event masak bareng chef?". `confidence` adalah skor kelas teratas, dan `is_confident` bernilai `confidence >= threshold`.

| Status | Kode | Kapan |
|---|---|---|
| `401` | `UNAUTHORIZED` | API key tidak ada atau salah |
| `422` | `VALIDATION_ERROR` | Teks kosong, hanya spasi, tidak ada, atau lebih dari 500 karakter |
| `503` | `MODEL_NOT_READY` | Model gagal dimuat saat startup |
| `500` | `INTERNAL_SERVER_ERROR` | Inferensi gagal; detail error hanya masuk log, tidak dikirim ke klien |

Setiap prediksi dicatat sebagai log JSON (`model_name`, `model_version`, `latency_ms`, `predicted_intent`, `is_confident`). Teks pesan peserta tidak pernah ditulis ke log.

## Alasan threshold 0.30

Dengan 5 kelas, probabilitas kelas teratas Logistic Regression umumnya berada di kisaran 0.33–0.55. Pada prediksi out-of-fold data train:

| Threshold | Coverage (prediksi dianggap yakin) | Akurasi prediksi yakin |
|---|---|---|
| 0.60 | 5.6% (25/450) | — |
| 0.30 | 82.2% (370/450) | 0.789 (vs. 0.749 untuk semua prediksi) |

Threshold 0.60 akan membuat hampir semua pesan dibalas dengan permintaan klarifikasi.

## Menjalankan dan memverifikasi

```bash
uv sync --group dev
uv run uvicorn app.main:app --port 8000

# Simulasi model gagal dimuat: /health tetap 200, /predict-intent 503
INTENT_MODEL_DIR=/nonexistent/intent-model uv run uvicorn app.main:app --port 8000
```

Test yang relevan ada di `tests/test_intent.py`, `tests/test_intent_loader.py`, dan `tests/test_health_contract.py`. Uji paritas 150 baris test hanya jalan bila `INTENT_TEST_CSV` diset. Uji ini mencocokkan akurasi, F1-macro, dan confusion matrix dengan `metadata.json`:

```bash
INTENT_TEST_CSV=/path/ke/intent_test.csv uv run pytest tests/test_intent.py -k heldout
```

`intent_test.csv` dari `javara-events-data` bisa langsung dipakai karena sudah memakai 5 label kanonis. Untuk CSV versi lama, test ini masih memetakan label `info_event` dan `out_of_context` ke `tanya_event` dan `di_luar_konteks`.

Model dilatih ulang dengan `uv run python training/train_intent.py`, dan tabel perbandingan model bisa direproduksi dengan `--compare`. Lihat [`training/README.md`](../training/README.md).

## Mengganti bundle

1. Salin 4 berkas bundle baru ke `models/intent/<versi>/` dan arahkan `intent_model_dir` (atau `INTENT_MODEL_DIR`) ke sana.
2. Jika preprocessing berubah, naikkan `PREPROCESSING_VERSION` di `app/nlp/intent_preprocessing.py`, latih ulang, lalu isi `preprocessing_version` dan `preprocessing_sha256` di metadata dengan nilai baru.
3. Jika scikit-learn naik versi minor, latih ulang dan export ulang bundle dengan versi tersebut. Loader menolak artefak yang versi major.minor-nya berbeda.
4. Setiap kali `metadata.json` diubah, buat ulang `checksum.sha256` (`sha256sum model.joblib labels.json metadata.json > checksum.sha256`).
