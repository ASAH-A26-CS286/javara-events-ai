# Rekap Uji Model Sentimen Tanya Javara (WBS 9.1.1-9.1.3 & 11.2.2)

## 1. Ringkasan Konfigurasi & Validasi Dataset (WBS 9.1.1)
- **Model terpilih**: `tfidf-logreg-sentiment-v1` (TF-IDF Word + Char `FeatureUnion` + Logistic Regression)
- **Dataset**: `javara-events-data` (`5.5.2`) - `feedback_train.csv` (320 baris, 80 cluster: 160 `negative`, 160 `positive`) dan `feedback_test.csv` (80 baris, 20 cluster: 40 `negative`, 40 `positive`)
- **Verifikasi anti-leakage**: Overlap `cluster_id` antara train dan test = **0**
- **Preprocessing**: Reuse `app/nlp/intent_preprocessing.py` (`PREPROCESSING_VERSION = "v1.0.0"`)
- **Lingkungan training**: Python `3.11.2`, `scikit-learn 1.9.1`, `joblib 1.6.0`

## 2. Perbandingan Model Baseline vs Tuned (WBS 9.1.2 & 9.1.3)

Pemilihan model final dilakukan ketat berdasarkan **5-Fold StratifiedGroupKFold CV** (dikelompokkan per `cluster_id`) pada `feedback_train.csv` saja tanpa menyentuh `feedback_test.csv`.

| Model | CV Macro F1 (Train 5-Fold) | Test Accuracy | Test Macro F1 | Neg F1 | Pos F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| TF-IDF Word (1,2) + LogisticRegression (Baseline) | 0.6787 | 0.6875 | 0.6875 | 0.6914 | 0.6835 |
| TF-IDF Word (1,2) + MultinomialNB (Baseline) | 0.6891 | 0.7250 | 0.7234 | 0.7442 | 0.7027 |
| TF-IDF Word+Char + MultinomialNB (Tuned) | 0.7103 | 0.6750 | 0.6698 | 0.7111 | 0.6286 |
| **TF-IDF Word+Char + LogisticRegression (Tuned - Final)** | **0.7143** | **0.7250** | **0.7248** | **0.7317** | **0.7179** |

### Ringkasan Dampak Tuning (WBS 9.1.3)
- **CV Macro F1 (LogisticRegression)**: `0.6787` -> `0.7143` (**`+0.0356`**)
- **Held-out Test Macro F1 (LogisticRegression)**: `0.6875` -> `0.7248` (**`+0.0373`**)
- **Best Hyperparameters**: `{"clf__C": 0.5, "features__char__min_df": 2, "features__char__ngram_range": [3, 5], "features__word__min_df": 2, "features__word__ngram_range": [1, 1]}`

## 3. Confusion Matrix Model Final (Held-Out Test, n = 80)

| Actual \\ Predicted | `negative` | `positive` |
| :--- | :---: | :---: |
| **`negative`** | 30 | 10 |
| **`positive`** | 12 | 28 |

- Precision / Recall `negative`: `0.7143` / `0.7500`
- Precision / Recall `positive`: `0.7368` / `0.7000`

## 4. Analisis Error per Style & Aspect (Held-Out Test)

### Per Style
| Style | Jumlah | Accuracy | Macro F1 |
| :--- | :---: | :---: | :---: |
| `formal` | 20 | 0.8000 | 0.7980 |
| `implicit` | 20 | 0.6000 | 0.6000 |
| `informal` | 20 | 0.9000 | 0.8990 |
| `typo_slang` | 20 | 0.6000 | 0.5960 |

### Per Aspect
| Aspect | Jumlah | Accuracy | Macro F1 |
| :--- | :---: | :---: | :---: |
| `event_execution` | 16 | 0.6875 | 0.6761 |
| `event_experience` | 8 | 0.8750 | 0.8730 |
| `material_content` | 8 | 0.6250 | 0.5636 |
| `overall_experience` | 16 | 0.7500 | 0.7460 |
| `registration_attendance` | 12 | 0.5000 | 0.5000 |
| `speaker_collaborator` | 8 | 0.8750 | 0.8730 |
| `venue_facilities` | 12 | 0.8333 | 0.8286 |

## 5. Artefak Serving Siap Integrasi (WBS 9.2.1)
- Lokasi default: `models/sentiment/tfidf-logreg-sentiment-v1/`
- File artefak: `model.joblib`, `labels.json`, `metadata.json` (11 field wajib lengkap), `checksum.sha256` (terverifikasi SHA-256).
- Kontrak API `/predict-sentiment` dan `/predict-sentiment/batch` (`app/schemas/sentiment.py`) tetap 100% kompatibel tanpa breaking change (`model_used = "tfidf-logreg-sentiment-v1"`).
