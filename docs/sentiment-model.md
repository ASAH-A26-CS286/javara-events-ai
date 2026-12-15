# Model Klasifikasi Sentimen — `tfidf-logreg-sentiment-v1`

Cara service ini memuat dan melayani model sentimen feedback peserta (`positive` / `negative`) di `POST /predict-sentiment` dan `POST /predict-sentiment/batch`, beserta hasil evaluasinya. Ringkasan data, preprocessing, dan perbandingan model ada di [README](../README.md#intent-and-sentiment-models).

> [!IMPORTANT]
> Model dilatih dan dievaluasi dengan **dataset feedback sintetis** (320 baris train, 80 baris test). Skornya mengukur model pada data sintetis yang disisihkan, bukan pada feedback peserta sungguhan. Evaluasi ulang setelah feedback nyata terkumpul.

## Ringkasan model

| | |
|---|---|
| `model_used` | `tfidf-logreg-sentiment-v1` (`model_name` + `model_version` di metadata) |
| Algoritma | Pipeline scikit-learn: `FeatureUnion` TF-IDF kata (unigram) + TF-IDF karakter (`char_wb`, 3–5 gram), keduanya `min_df=2` dan `sublinear_tf`, lalu Logistic Regression (`C=0.5`) |
| Keputusan | Label dengan probabilitas tertinggi (`predict_proba`). Untuk 2 kelas, ini sama dengan threshold 0.5 di metadata. |
| Preprocessing | `app/nlp/intent_preprocessing.py`, `v1.0.0` (modul yang sama dengan model intent) |
| Runtime | scikit-learn 1.9.x, joblib 1.6.x (dilatih di Python 3.11, dilayani di Python 3.12) |
| Test F1-macro / akurasi | 0.7248 / 0.725 (80 baris test sintetis) |

## Data

Sumber: `javara-events-data`, `data/sentiment/feedback_train.csv` dan `feedback_test.csv`.

- 400 feedback sintetis berbahasa Indonesia, seimbang: train 160 `positive` / 160 `negative`, test 40 / 40.
- Setiap skenario (`cluster_id`) ditulis dalam 4 gaya: `formal`, `informal`, `typo_slang`, `implicit` (kepuasan atau kritik tanpa kata sifat klise seperti *bagus* atau *kecewa*).
- Split 80:20 per `cluster_id` (80 cluster train, 20 cluster test, 0 overlap), jadi variasi gaya dari skenario yang sama tidak pernah ada di train dan test sekaligus.

## Perbandingan model

Model dipilih berdasarkan **F1-macro cross-validation 5-fold `StratifiedGroupKFold`** (dikelompokkan per `cluster_id`) pada data train saja. Data test baru dipakai setelah pemilihan.

| Model | CV F1-macro | Test akurasi | Test F1-macro | F1 `negative` | F1 `positive` |
|---|:---:|:---:|:---:|:---:|:---:|
| TF-IDF kata (1,2) + Logistic Regression (baseline) | 0.6787 | 0.6875 | 0.6875 | 0.6914 | 0.6835 |
| TF-IDF kata (1,2) + MultinomialNB (baseline) | 0.6891 | 0.7250 | 0.7234 | 0.7442 | 0.7027 |
| TF-IDF kata + karakter + MultinomialNB (tuned) | 0.7103 | 0.6750 | 0.6698 | 0.7111 | 0.6286 |
| **TF-IDF kata + karakter + Logistic Regression (tuned, terpilih)** | **0.7143** | **0.7250** | **0.7248** | **0.7317** | **0.7179** |

**Alasan pemilihan:** CV F1-macro tertinggi. Di data test, NB baseline hampir setara (0.7234), tapi skor CV-nya lebih rendah. Model terpilih juga lebih seimbang antar kelas: selisih F1 `negative` dan `positive` 0.014, sedangkan NB baseline 0.042. Tuning menaikkan F1-macro Logistic Regression dari 0.6787 ke 0.7143 (CV) dan dari 0.6875 ke 0.7248 (test).

Angka model terpilih sudah diukur ulang terhadap `feedback_test.csv` dengan bundle yang dilayani service ini, dan hasilnya sama. Keempat baris tabel bisa direproduksi dengan `uv run python training/train_sentiment.py --compare` (fold CV dan split test yang sama untuk semua kandidat). Lihat [`training/README.md`](../training/README.md).

## Analisis error (data test, n = 80)

Confusion matrix:

| Aktual \ Prediksi | `negative` | `positive` |
|---|:---:|:---:|
| **`negative`** | 30 | 10 |
| **`positive`** | 12 | 28 |

Precision / recall: `negative` 0.714 / 0.750, `positive` 0.737 / 0.700.

| Gaya | n | Akurasi |
|---|:---:|:---:|
| `informal` | 20 | 0.90 |
| `formal` | 20 | 0.80 |
| `implicit` | 20 | 0.60 |
| `typo_slang` | 20 | 0.60 |

| Aspek | n | Akurasi |
|---|:---:|:---:|
| `event_experience` | 8 | 0.875 |
| `speaker_collaborator` | 8 | 0.875 |
| `venue_facilities` | 12 | 0.833 |
| `overall_experience` | 16 | 0.750 |
| `event_execution` | 16 | 0.688 |
| `material_content` | 8 | 0.625 |
| `registration_attendance` | 12 | 0.500 |

Titik lemah model ada pada feedback `implicit` dan `typo_slang`, serta aspek registrasi/kehadiran. Ringkasan sentimen per event sebaiknya dibaca dengan memperhitungkan hal ini.

## Isi bundle

Bundle ada di `models/sentiment/tfidf-logreg-sentiment-v1/`. Path bisa diganti lewat env `SENTIMENT_MODEL_DIR`.

| Berkas | Isi |
|---|---|
| `model.joblib` | Pipeline TF-IDF kata + karakter + Logistic Regression |
| `labels.json` | Urutan label (`negative`, `positive`), sama dengan `model.classes_` |
| `metadata.json` | Versi, metrik CV/test, hyperparameter, ringkasan dataset |
| `checksum.sha256` | SHA-256 dari `model.joblib`, `labels.json`, `metadata.json` (format `sha256sum`, dua spasi) |

## Pemeriksaan saat startup

Model dimuat sekali di `lifespan` (`app/main.py`) lewat `load_sentiment_classifier()` (`app/ml/sentiment_classifier.py`). Loader menolak bundle jika:

1. Salah satu dari 4 berkas tidak ada, atau checksum-nya tidak cocok.
2. `metadata.json` atau `labels.json` tidak terbaca atau bentuknya salah, atau field wajib metadata tidak ada atau bernilai `null`.
3. `preprocessing_version` atau versi major.minor scikit-learn berbeda dengan runtime.
4. Urutan label di `labels.json`, `metadata.label_order`, dan `model.classes_` tidak sama, atau tidak berisi tepat `negative` dan `positive`.
5. `model.joblib` gagal dibuka, tidak punya `predict_proba`, atau satu kali inferensi uji gagal.

Kalau pemuatan gagal, service **tetap jalan**. `/health` melaporkan `models_loaded.sentiment: false`, dan kedua endpoint sentimen menjawab `503 MODEL_NOT_READY`. Endpoint lain tidak terpengaruh.

## Perilaku endpoint

| Status | Kode | Kapan |
|---|---|---|
| `200` | — | `{"sentiment": "positive", "confidence": 0.6249, "model_used": "tfidf-logreg-sentiment-v1"}`; batch mengembalikan hasil sesuai urutan request beserta `id` tiap item |
| `401` | `UNAUTHORIZED` | API key tidak ada atau salah |
| `422` | `VALIDATION_ERROR` | Body tidak valid |
| `503` | `MODEL_NOT_READY` | Model gagal dimuat saat startup |
| `500` | `INTERNAL_SERVER_ERROR` | Inferensi gagal; detail error hanya masuk log |

`confidence` adalah probabilitas label terpilih, dibulatkan 4 desimal. `event_id` hanya dicatat di log.

## Menjalankan dan memverifikasi

```bash
uv run uvicorn app.main:app --port 8000

# Simulasi model gagal dimuat: /health tetap 200, endpoint sentimen 503
SENTIMENT_MODEL_DIR=/nonexistent/sentiment-model uv run uvicorn app.main:app --port 8000
```

Test yang relevan ada di `tests/test_sentiment.py`, `tests/test_sentiment_model.py`, dan `tests/test_health_contract.py`.

## Mengganti bundle

1. Salin 4 berkas bundle baru ke `models/sentiment/<versi>/` dan arahkan `sentiment_model_dir` (atau `SENTIMENT_MODEL_DIR`) ke sana.
2. Jika preprocessing berubah, naikkan `PREPROCESSING_VERSION` lalu latih ulang **kedua** model (intent dan sentimen), karena keduanya memakai modul yang sama.
3. Jika scikit-learn naik versi minor, latih ulang dan export ulang bundle dengan versi tersebut.
4. Setiap kali `metadata.json` diubah, buat ulang `checksum.sha256` (`sha256sum model.joblib labels.json metadata.json > checksum.sha256`).
