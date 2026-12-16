"""Train the intent classifier (tfidf-logreg-v1) and export its bundle.

Reproduces the served bundle in models/intent/tfidf-logreg-v1:
TF-IDF unigram (sublinear_tf) + LogisticRegression (C=1.0, newton-cg,
class_weight=balanced), threshold 0.3. Expected on the current dataset:
CV F1-macro about 0.749, test F1-macro about 0.846, test accuracy 0.8467.
Also prints the test confusion matrix and per-class scores, and records
both in metadata.json under metrics.

With --compare, scores the candidate models behind the README comparison
table on the same CV folds and test split, and exports nothing.

Usage:
    uv run python training/train_intent.py
    uv run python training/train_intent.py --compare
    uv run python training/train_intent.py --train PATH --test PATH --out DIR

The dataset CSVs must be committed in their git repo; see training/README.md.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from bundle import (
    class_report,
    compare,
    cross_validate,
    evaluate,
    export_bundle,
    load_splits,
    print_class_report,
)
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT.parent / "javara-events-data" / "data" / "intent"
LABEL_ORDER = [
    "cara_daftar",
    "di_luar_konteks",
    "hubungi_admin",
    "info_javara",
    "tanya_event",
]


def _tfidf() -> TfidfVectorizer:
    return TfidfVectorizer(ngram_range=(1, 1), min_df=1, max_df=1.0, sublinear_tf=True)


def build_pipeline() -> Pipeline:
    return Pipeline(
        [
            ("tfidf", _tfidf()),
            (
                "classifier",
                LogisticRegression(C=1.0, solver="newton-cg", class_weight="balanced"),
            ),
        ]
    )


def comparison_candidates() -> dict[str, Pipeline]:
    """Candidates for --compare: same TF-IDF features, different classifiers,
    plus Logistic Regression at scikit-learn defaults to show the effect of tuning."""
    return {
        "Most-frequent-class baseline (DummyClassifier)": Pipeline(
            [("tfidf", _tfidf()), ("classifier", DummyClassifier())]
        ),
        "TF-IDF + MultinomialNB": Pipeline(
            [("tfidf", _tfidf()), ("classifier", MultinomialNB())]
        ),
        "TF-IDF + LinearSVC (balanced)": Pipeline(
            [("tfidf", _tfidf()), ("classifier", LinearSVC(class_weight="balanced"))]
        ),
        # Before tuning: scikit-learn defaults for both steps.
        "TF-IDF + Logistic Regression (defaults, before tuning)": Pipeline(
            [("tfidf", TfidfVectorizer()), ("classifier", LogisticRegression())]
        ),
        "TF-IDF + Logistic Regression (tfidf-logreg-v1)": build_pipeline(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=DATA_DIR / "intent_train.csv")
    parser.add_argument("--test", type=Path, default=DATA_DIR / "intent_test.csv")
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "training" / "output" / "tfidf-logreg-v1",
        help="Bundle output directory (default: training/output/tfidf-logreg-v1). "
        "Pass models/intent/tfidf-logreg-v1 explicitly to replace the served bundle.",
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
        args.train, args.test, label_column="intent", allow_dirty=args.allow_dirty_data
    )
    train_texts, train_labels, train_clusters = train
    test_texts, test_labels, _ = test

    if args.compare:
        compare(comparison_candidates(), train, test)
        return

    pipeline = build_pipeline()
    metrics = cross_validate(pipeline, train_texts, train_labels, train_clusters)
    print(
        f"CV F1-macro {metrics['cv_f1_macro_mean']:.4f} "
        f"+/- {metrics['cv_f1_macro_std']:.4f}, "
        f"OOF F1-macro {metrics['oof_f1_macro']:.4f}"
    )

    pipeline.fit(train_texts, train_labels)
    metrics.update(evaluate(pipeline, test_texts, test_labels))
    print(
        f"test accuracy {metrics['test_accuracy']:.4f}, "
        f"test F1-macro {metrics['test_f1_macro']:.4f}"
    )
    report = class_report(pipeline, test_texts, test_labels, LABEL_ORDER)
    print_class_report(report)
    metrics.update(report)

    out_dir = export_bundle(
        pipeline,
        args.out,
        model_name="TF-IDF + Tuned LogisticRegression",
        model_version="tfidf-logreg-v1",
        dataset_version=f"intent-v1.2.0 (train={len(train_labels)} rows)",
        data_provenance=provenance,
        label_order=LABEL_ORDER,
        threshold=0.3,
        metrics=metrics,
        best_params={
            "tfidf__sublinear_tf": True,
            "tfidf__ngram_range": [1, 1],
            "tfidf__min_df": 1,
            "tfidf__max_df": 1.0,
            "classifier__solver": "newton-cg",
            "classifier__class_weight": "balanced",
            "classifier__C": 1.0,
        },
    )
    print(f"bundle written to {out_dir}")


if __name__ == "__main__":
    main()
