# Training pipeline

Reproducible training for the two served model bundles:

| Script | Bundle | Model |
| --- | --- | --- |
| `train_intent.py` | `models/intent/tfidf-logreg-v1` | TF-IDF unigram (sublinear) + LogisticRegression (C=1.0, newton-cg, balanced), threshold 0.3 |
| `train_sentiment.py` | `models/sentiment/tfidf-logreg-sentiment-v1` | FeatureUnion TF-IDF word unigram + TF-IDF char_wb 3-5 gram (both min_df=2, sublinear) + LogisticRegression (C=0.5), threshold 0.5 |

Both scripts share `bundle.py`: dataset loading, StratifiedGroupKFold
cross-validation by `cluster_id`, test evaluation, and bundle export
(`model.joblib`, `labels.json`, `metadata.json`, `checksum.sha256`, the
format the loaders in `app/ml/` verify). Texts are preprocessed with
`app/nlp` `preprocess_text` (version v1.0.0) before fitting, same as
serving, so the exported pipeline contains only scikit-learn objects.

## Data

Datasets live in the sibling repo `javara-events-data`, not in this repo.
Clone it next to this repo, or pass explicit paths:

```bash
uv run python training/train_intent.py
uv run python training/train_sentiment.py
uv run python training/train_intent.py --train PATH --test PATH --out DIR
uv run python training/train_intent.py --compare
```

`--compare` scores the intent candidates (most-frequent-class baseline,
MultinomialNB, LinearSVC, and the served Logistic Regression) with the same
TF-IDF features, CV folds, and test split, prints the Markdown table used
in the main README's model comparison, and exports nothing.

Default dataset paths:

- Intent: `../javara-events-data/data/intent/intent_train.csv` and
  `intent_test.csv` (columns `text`, `intent`, `cluster_id`; 450 train /
  150 test rows, cluster split).
- Sentiment: `../javara-events-data/data/sentiment/feedback_train.csv` and
  `feedback_test.csv` (columns `text`, `sentiment`, `cluster_id`; 320
  train / 80 test rows, cluster split).

## Output

Bundles are written to `training/output/<bundle>` by default so a training
run never overwrites the served bundle by accident. To replace the served
bundle, pass the target explicitly, for example
`--out models/intent/tfidf-logreg-v1`, then run the test suite.

## Expected metrics

On the current datasets:

- Intent: CV F1-macro about 0.749, test accuracy 0.8467, test F1-macro
  about 0.846.
- Sentiment: CV macro F1 about 0.714, test accuracy 0.7250, test macro F1
  about 0.7248.

Small differences can appear across scikit-learn patch versions or solver
runs; a large drop means the dataset or preprocessing changed.

## scikit-learn version

`pyproject.toml` pins `scikit-learn>=1.9.1,<1.10` and the loaders reject a
bundle whose recorded major.minor version differs from the runtime. When
scikit-learn moves to a new minor version, retrain and re-export both
bundles with that version, then update the pin.
