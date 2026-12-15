"""Train the sentiment classifier (tfidf-logreg-sentiment-v1) and export its bundle.

Reproduces the served bundle in models/sentiment/tfidf-logreg-sentiment-v1:
FeatureUnion of TF-IDF word unigrams (min_df=2, sublinear_tf) and TF-IDF
char_wb 3-5 grams (min_df=2, sublinear_tf) + LogisticRegression (C=0.5),
threshold 0.5. Expected on the current dataset: CV macro F1 about 0.714,
test accuracy 0.7250, test macro F1 about 0.7248.

With --compare, scores the candidate models behind the README comparison
table on the same CV folds and test split, and exports nothing.

Usage:
    uv run python training/train_sentiment.py
    uv run python training/train_sentiment.py --compare
    uv run python training/train_sentiment.py --train PATH --test PATH --out DIR

The dataset CSVs must be committed in their git repo; see training/README.md.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from bundle import compare, cross_validate, evaluate, export_bundle, load_splits
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT.parent / "javara-events-data" / "data" / "sentiment"
LABEL_ORDER = ["negative", "positive"]


def _word_char_features(*, word_min_df: int) -> FeatureUnion:
    """Word unigrams + char_wb 3-5 grams; char n-grams absorb typos and slang."""
    return FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    ngram_range=(1, 1), min_df=word_min_df, sublinear_tf=True
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb", ngram_range=(3, 5), min_df=2, sublinear_tf=True
                ),
            ),
        ]
    )


def _word_bigram_features() -> TfidfVectorizer:
    return TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)


def build_pipeline() -> Pipeline:
    return Pipeline(
        [
            ("features", _word_char_features(word_min_df=2)),
            ("clf", LogisticRegression(C=0.5)),
        ]
    )


def comparison_candidates() -> dict[str, Pipeline]:
    """Candidates for --compare, with the settings each one was tuned to."""
    return {
        "Most-frequent-class baseline (DummyClassifier)": Pipeline(
            [("features", _word_bigram_features()), ("clf", DummyClassifier())]
        ),
        "TF-IDF word (1,2) + Logistic Regression (baseline)": Pipeline(
            [("features", _word_bigram_features()), ("clf", LogisticRegression())]
        ),
        "TF-IDF word (1,2) + MultinomialNB (baseline)": Pipeline(
            [("features", _word_bigram_features()), ("clf", MultinomialNB())]
        ),
        "TF-IDF word + char + MultinomialNB (tuned)": Pipeline(
            [
                ("features", _word_char_features(word_min_df=1)),
                ("clf", MultinomialNB(alpha=1.0)),
            ]
        ),
        "TF-IDF word + char + Logistic Regression (tfidf-logreg-sentiment-v1)": build_pipeline(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=DATA_DIR / "feedback_train.csv")
    parser.add_argument("--test", type=Path, default=DATA_DIR / "feedback_test.csv")
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "training" / "output" / "tfidf-logreg-sentiment-v1",
        help="Bundle output directory (default: training/output/tfidf-logreg-sentiment-v1). "
        "Pass models/sentiment/tfidf-logreg-sentiment-v1 explicitly to replace the served bundle.",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="Print the model comparison table and exit without exporting a bundle.",
    )
    parser.add_argument(
        "--allow-dirty-data",
        action="store_true",
        help="Train even if the dataset CSVs are untracked or have uncommitted changes.",
    )
    args = parser.parse_args()

    train, test, provenance = load_splits(
        args.train,
        args.test,
        label_column="sentiment",
        allow_dirty=args.allow_dirty_data,
    )
    train_texts, train_labels, train_clusters = train
    test_texts, test_labels, _ = test

    if args.compare:
        compare(comparison_candidates(), train, test)
        return

    pipeline = build_pipeline()
    cv_metrics = cross_validate(pipeline, train_texts, train_labels, train_clusters)
    print(
        f"CV F1-macro {cv_metrics['cv_f1_macro_mean']:.4f} "
        f"+/- {cv_metrics['cv_f1_macro_std']:.4f}, "
        f"OOF F1-macro {cv_metrics['oof_f1_macro']:.4f}"
    )

    pipeline.fit(train_texts, train_labels)
    test_metrics = evaluate(pipeline, test_texts, test_labels)
    print(
        f"test accuracy {test_metrics['test_accuracy']:.4f}, "
        f"test F1-macro {test_metrics['test_f1_macro']:.4f}"
    )

    metrics = {
        "cv_macro_f1": cv_metrics["cv_f1_macro_mean"],
        "cv_macro_f1_std": cv_metrics["cv_f1_macro_std"],
        "oof_accuracy": cv_metrics["oof_accuracy"],
        "oof_f1_macro": cv_metrics["oof_f1_macro"],
        "test_accuracy": test_metrics["test_accuracy"],
        "test_macro_f1": test_metrics["test_f1_macro"],
        "dataset": {
            "train_rows": len(train_labels),
            "test_rows": len(test_labels),
            "train_clusters": len(set(train_clusters)),
        },
    }
    out_dir = export_bundle(
        pipeline,
        args.out,
        model_name="tfidf-logreg-sentiment",
        model_version="v1",
        dataset_version="5.5.2-feedback-v1",
        data_provenance=provenance,
        label_order=LABEL_ORDER,
        threshold=0.5,
        metrics=metrics,
        best_params={
            "clf__C": 0.5,
            "features__char__min_df": 2,
            "features__char__ngram_range": [3, 5],
            "features__word__min_df": 2,
            "features__word__ngram_range": [1, 1],
        },
    )
    print(f"bundle written to {out_dir}")


if __name__ == "__main__":
    main()
