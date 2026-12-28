# Model Klasifikasi Sentimen — `tfidf-logreg-sentiment-v2`

Cara service ini memuat dan melayani model sentimen feedback peserta (`positive` / `negative`) di `POST /predict-sentiment` dan `POST /predict-sentiment/batch`, beserta hasil evaluasinya. Ringkasan data, preprocessing, dan perbandingan model ada di [README](../README.md#51-model-intent--sentimen).

> [!IMPORTANT]
> Model dilatih dan dievaluasi dengan **dataset feedback sintetis** (860 baris latih, 80 baris test, 100 baris tantangan). Skornya mengukur model pada data sintetis yang disisihkan, bukan pada feedback peserta sungguhan. Evaluasi ulang setelah feedback nyata terkumpul.

## Ringkasan model

| | |
|---|---|
| `model_used` | `tfidf-logreg-sentiment-v2` (`model_name` + `model_version` di metadata) |
| Algoritma | Pipeline scikit-learn: `FeatureUnion` TF-IDF kata (unigram, `min_df=1`) + TF-IDF karakter (`char_wb`, 2–5 gram, `min_df=2`), keduanya `sublinear_tf`, lalu Logistic Regression (`C=4.0`) |
| Keputusan | Label dengan probabilitas tertinggi (`predict_proba`). Untuk 2 kelas, ini sama dengan threshold 0.5 di metadata. |
| Preprocessing | `app/nlp/sentiment_preprocessing.py`, `sentiment-v1.0.0`: preprocessing intent ditambah penandaan negasi |
| Runtime | scikit-learn 1.9.x, joblib 1.6.x (dilayani di Python 3.12) |
| Test F1-macro / akurasi | 0.7486 / 0.750 (80 baris test sintetis) |
| Tantangan F1-macro / akurasi | 0.7883 / 0.790 (100 ulasan pendek sintetis) |

## Data

Sumber: `javara-events-data`, folder `data/sentiment/`. Semua sintetis dan seimbang antar-kelas.

| Berkas | Baris | Peran |
|---|:---:|---|
| `feedback_train.csv` | 320 | Latih. Setiap skenario ditulis dalam 4 gaya: `formal`, `informal`, `typo_slang`, `implicit` |
| `feedback_train_supplement.csv` | 540 | Latih. Ulasan pendek, kata sentimen sehari-hari, dan bentuk negasinya |
| `feedback_test.csv` | 80 | Uji. Sama dengan yang dipakai v1 |
| `feedback_challenge.csv` | 100 | Uji. Ulasan pendek dan negasi |

Tidak ada `cluster_id` atau teks yang sama antara data latih dan data uji.

## Kenapa v2

v1 sering salah pada ulasan pendek karena dua hal:

1. **Kosakata.** 320 baris latihnya tidak memuat "bagus", "enak", "lezat", "menarik", atau "jelek".
2. **Negasi.** TF-IDF tidak melihat urutan kata. "tidak" lebih sering muncul di ulasan negatif, jadi "tidak mengecewakan" ikut dibaca negatif.

Pada 18 kalimat unik di data seed dashboard, v1 salah di 5 kalimat dan v2 benar semua. Kalimat itu tidak ada di data latih, tetapi jumlahnya sedikit dan sudah diketahui saat v2 dibuat. Karena itu, angka ini bukan ukuran kinerja umum.

## Perbandingan model

CV 5-fold `StratifiedGroupKFold` per `cluster_id`, dinilai hanya pada 320 baris latih utama. Data suplemen masuk ke sisi latih setiap fold.

| Model / konfigurasi | CV F1-macro (mean ± std) | Test F1-macro | Tantangan F1-macro | Catatan |
| --- | --- | --- | --- | --- |
| Baseline kelas terbanyak (`DummyClassifier`) | 0.333 ± 0.000 | 0.333 | 0.333 | Batas bawah |
| v1: TF-IDF kata + karakter + Logistic Regression | 0.714 ± 0.063 | 0.725 | 0.589 | Model sebelumnya |
| v1 + penandaan negasi | 0.715 ± 0.067 | 0.737 | 0.603 | |
| v1 + data suplemen | 0.729 ± 0.017 | 0.736 | 0.719 | |
| v1 + penandaan negasi + data suplemen | 0.742 ± 0.018 | 0.762 | 0.758 | |
| Fitur v2 + MultinomialNB | 0.752 ± 0.021 | 0.774 | 0.798 | Setara v2; selisih di bawah std antar-fold |
| **v2: fitur v2 + Logistic Regression** (`tfidf-logreg-sentiment-v2`) | **0.748 ± 0.020** | **0.749** | **0.788** | Dipilih. `C=4.0` |

**Cara memilih.** `--tune` menilai 160 konfigurasi dengan CV pada data latih gabungan, tanpa membaca data uji maupun tantangan. Penandaan negasi menaikkan F1-macro terbaik dari 0,628 ke 0,732. Sepuluh konfigurasi teratas hanya terpaut 0,01, lebih kecil daripada variasi antar-fold (± 0,02). Dari kelompok itu dipakai jendela 2 kata dan `C=4.0`, bukan `C=8.0`, karena regularisasinya lebih kuat dengan skor setara. MultinomialNB juga setara; Logistic Regression dipertahankan agar jenis modelnya sama dengan v1.

**Batas pembacaan.** Data suplemen dan set tantangan disusun oleh pihak yang sama, dan pasangan kata di suplemen ditambahkan setelah hasil tantangan pertama terlihat. Skor tantangan karena itu cenderung optimistis. Uji yang lebih kuat membutuhkan ulasan yang ditulis orang lain atau peserta nyata.

## Analisis error

| | Test v1 | Test v2 | Tantangan v1 | Tantangan v2 |
|---|:---:|:---:|:---:|:---:|
| Benar | 58/80 | 60/80 | 60/100 | 79/100 |
| `formal` | 16/20 | 16/20 | 18/24 | 20/24 |
| `informal` | 18/20 | 17/20 | 28/55 | 44/55 |
| `typo_slang` | 12/20 | 15/20 | 9/13 | 11/13 |
| `implicit` | 12/20 | 12/20 | 5/8 | 4/8 |
| Memuat negasi | 19/23 | 18/23 | 18/31 | 22/31 |

Confusion matrix v2 (baris aktual, kolom prediksi):

| | Test `negative` | Test `positive` | Tantangan `negative` | Tantangan `positive` |
|---|:---:|:---:|:---:|:---:|
| **`negative`** | 33 | 7 | 44 | 6 |
| **`positive`** | 13 | 27 | 15 | 35 |

Yang masih lemah:

- **Kalimat implisit**, misalnya "Anak saya minta dibuatkan lagi di rumah". Tidak ada kata sentimen yang bisa ditangkap TF-IDF.
- **Negasi pada kata yang jarang**, misalnya "Tempatnya tidak susah dicari".
- **Aspek pendaftaran/kehadiran** tetap 6/12 di data test.
- **Positif dibaca negatif** lebih sering terjadi daripada sebaliknya.

Ringkasan sentimen per event sebaiknya dibaca dengan memperhitungkan hal ini.

## Isi bundle

Bundle ada di `models/sentiment/tfidf-logreg-sentiment-v2/`. Path bisa diganti lewat env `SENTIMENT_MODEL_DIR`.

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
3. `preprocessing_version` tidak dikenal (daftarnya di `SENTIMENT_PREPROCESSORS`), atau versi major.minor scikit-learn berbeda dengan runtime.
4. Urutan label di `labels.json`, `metadata.label_order`, dan `model.classes_` tidak sama, atau tidak berisi tepat `negative` dan `positive`.
5. `model.joblib` gagal dibuka, tidak punya `predict_proba`, atau satu kali inferensi uji gagal.

Kalau pemuatan gagal, service **tetap jalan**. `/health` melaporkan `models_loaded.sentiment: false`, dan kedua endpoint sentimen menjawab `503 MODEL_NOT_READY`. Endpoint lain tidak terpengaruh.

## Perilaku endpoint

| Status | Kode | Kapan |
|---|---|---|
| `200` | — | `{"sentiment": "positive", "confidence": 0.8735, "model_used": "tfidf-logreg-sentiment-v2"}`; batch mengembalikan hasil sesuai urutan request beserta `id` tiap item |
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

Test yang relevan ada di `tests/test_sentiment.py`, `tests/test_sentiment_model.py`, `tests/test_sentiment_preprocessing.py`, dan `tests/test_health_contract.py`.

## Mengganti bundle

1. Salin 4 berkas bundle baru ke `models/sentiment/<versi>/` dan arahkan `sentiment_model_dir` (atau `SENTIMENT_MODEL_DIR`) ke sana.
2. Jika penandaan negasi berubah, naikkan `SENTIMENT_PREPROCESSING_VERSION` lalu latih ulang model sentimen. Jika `preprocess_text` berubah, naikkan `PREPROCESSING_VERSION` dan latih ulang **kedua** model, karena model sentimen memakainya juga.
3. Jika scikit-learn naik versi minor, latih ulang dan export ulang bundle dengan versi tersebut.
4. Setiap kali `metadata.json` diubah, buat ulang `checksum.sha256` (`sha256sum model.joblib labels.json metadata.json > checksum.sha256`).

## Kembali ke v1

Bundle v1 tetap ada di `models/sentiment/tfidf-logreg-sentiment-v1/`. Atur `SENTIMENT_MODEL_DIR` ke folder itu dan jalankan ulang service. Loader memilih preprocessing dari `metadata.json`, jadi kode tidak perlu diubah. Label yang sudah tersimpan di database tidak ikut berubah; jalankan backfill ulang di back-end.
