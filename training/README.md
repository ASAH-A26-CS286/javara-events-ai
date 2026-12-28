# Training pipeline

Reproducible training for the two served model bundles:

| Script | Bundle | Model |
| --- | --- | --- |
| `train_intent.py` | `models/intent/tfidf-logreg-v1` | TF-IDF unigram (sublinear) + LogisticRegression (C=1.0, newton-cg, balanced), threshold 0.3 |
| `train_sentiment.py` | `models/sentiment/tfidf-logreg-sentiment-v2` | FeatureUnion TF-IDF word unigram (min_df=1) + TF-IDF char_wb 2-5 gram (min_df=2), both sublinear, + LogisticRegression (C=4.0), threshold 0.5 |

Both scripts share `bundle.py`: dataset loading, StratifiedGroupKFold
cross-validation by `cluster_id`, test evaluation, and bundle export
(`model.joblib`, `labels.json`, `metadata.json`, `checksum.sha256`, the
format the loaders in `app/ml/` verify). Texts are preprocessed with
`app/nlp` before fitting (`preprocess_text` for intent,
`preprocess_sentiment_text` for sentiment), same as serving, so the
exported pipeline contains only scikit-learn objects.

## Data

Datasets live in the sibling repo `javara-events-data`, not in this repo.
Clone it next to this repo, or pass explicit paths:

```bash
uv run python training/train_intent.py
uv run python training/train_sentiment.py
uv run python training/train_intent.py --train PATH --test PATH --out DIR
uv run python training/train_sentiment.py --data-dir DIR --out DIR
uv run python training/train_intent.py --compare
uv run python training/train_sentiment.py --compare
uv run python training/train_sentiment.py --tune
```

`--compare` scores every candidate in the main README's model comparison
on the same CV folds and test split, prints that Markdown table, and
exports nothing:

- Intent: most-frequent-class baseline, MultinomialNB, LinearSVC, and the
  served Logistic Regression, all on the same TF-IDF features.
- Sentiment: most-frequent-class baseline, v1, each v2 change on its own
  (negation marking, supplement data), v2 features with MultinomialNB, and
  the served v2. CV is scored on the main train split only.

`train_sentiment.py --tune` prints the cross-validation grid (about a
minute). It never reads the test or challenge sets.

## Data provenance

Training only runs on dataset CSVs that are committed and unchanged in
their git repo. Pull `javara-events-data` to the version you want before
training. Each run prints the data commit, and the exported
`metadata.json` records it under `data_provenance`:

```json
"data_provenance": {
  "train": {
    "path": "data/intent/intent_train.csv",
    "sha256": "…",
    "rows": 450,
    "git_remote": "git@github.com:ASAH-A26-CS286/javara-events-data.git",
    "git_commit": "0e414f3…",
    "dirty": false
  },
  "test": { "…": "same fields" }
}
```

To check which data a bundle came from, compare `sha256` with
`sha256sum` of the CSV, or check out `git_commit` in the data repo.

If a CSV is untracked, ignored, or has uncommitted changes, training stops.
`--allow-dirty-data` overrides this for experiments; the bundle then
records `"dirty": true` and should not replace a served bundle. Credentials
in an http(s) remote URL are stripped before they are written.

Default dataset paths:

- Intent: `../javara-events-data/data/intent/intent_train.csv` and
  `intent_test.csv` (columns `text`, `intent`, `cluster_id`; 450 train /
  150 test rows, cluster split).
- Sentiment: `../javara-events-data/data/sentiment/` (columns `text`,
  `sentiment`, `cluster_id`): `feedback_train.csv` (320 rows) and
  `feedback_train_supplement.csv` (540) for training,
  `feedback_test.csv` (80) and `feedback_challenge.csv` (100) for
  evaluation only.

## Output

Bundles are written to `training/output/<bundle>` by default so a training
run never overwrites the served bundle by accident. To replace the served
bundle, pass the target explicitly, for example
`--out models/intent/tfidf-logreg-v1`, then run the test suite.

## Expected metrics

On the current datasets:

- Intent: CV F1-macro about 0.749, test accuracy 0.8467, test F1-macro
  about 0.846.
  `train_intent.py` also prints the test confusion matrix and per-class
  precision/recall/F1, and records both in `metadata.json` under
  `metrics.confusion_matrix` and `metrics.per_class_test`.
- Sentiment: CV macro F1 about 0.748, test macro F1 about 0.749,
  challenge macro F1 about 0.788.

Small differences can appear across scikit-learn patch versions or solver
runs; a large drop means the dataset or preprocessing changed.

## scikit-learn version

`pyproject.toml` pins `scikit-learn>=1.9.1,<1.10` and the loaders reject a
bundle whose recorded major.minor version differs from the runtime. When
scikit-learn moves to a new minor version, retrain and re-export both
bundles with that version, then update the pin.
