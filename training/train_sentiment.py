"""Train the sentiment classifier (tfidf-logreg-sentiment-v2) and export its bundle.

TF-IDF word unigrams + TF-IDF char_wb 2-5 grams, then LogisticRegression (C=4),
on texts whose negated words are marked (`app/nlp/sentiment_preprocessing.py`).
Trained on the main train split plus the short-feedback supplement.

--compare prints the README table: v1, each v2 change on its own, and v2.
--tune prints the cross-validation grid v2 was picked from. Neither exports.

Usage:
    uv run python training/train_sentiment.py
    uv run python training/train_sentiment.py --compare
    uv run python training/train_sentiment.py --tune
    uv run python training/train_sentiment.py --data-dir DIR --out DIR

The dataset CSVs must be committed in their git repo; see training/README.md.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from functools import partial
from itertools import product
from pathlib import Path

from bundle import (
    check_clean,
    class_report,
    cross_validate,
    evaluate,
    export_bundle,
    file_provenance,
    load_dataset,
    print_class_report,
)
from joblib import Parallel, delayed
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline

from app.nlp import (
    SENTIMENT_PREPROCESSING_VERSION,
    preprocess_sentiment_text,
    preprocess_text,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT.parent / "javara-events-data" / "data" / "sentiment"
BUNDLE_NAME = "tfidf-logreg-sentiment-v2"
LABEL_ORDER = ["negative", "positive"]
FILES = {
    "train": "feedback_train.csv",
    "supplement": "feedback_train_supplement.csv",
    "test": "feedback_test.csv",
    "challenge": "feedback_challenge.csv",
}

Preprocess = Callable[[str], str]


def _features(
    *,
    word_ngrams: tuple[int, int] = (1, 1),
    char_ngrams: tuple[int, int],
    word_min_df: int,
) -> FeatureUnion:
    """Word n-grams + char_wb n-grams; char n-grams absorb typos and slang."""
    return FeatureUnion(
        [
            (
                "word",
                TfidfVectorizer(
                    ngram_range=word_ngrams, min_df=word_min_df, sublinear_tf=True
                ),
            ),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=char_ngrams,
                    min_df=2,
                    sublinear_tf=True,
                ),
            ),
        ]
    )


def build_v1_pipeline() -> Pipeline:
    return Pipeline(
        [
            ("features", _features(char_ngrams=(3, 5), word_min_df=2)),
            ("clf", LogisticRegression(C=0.5)),
        ]
    )


def build_pipeline() -> Pipeline:
    return Pipeline(
        [
            ("features", _features(char_ngrams=(2, 5), word_min_df=1)),
            ("clf", LogisticRegression(C=4.0, max_iter=1000)),
        ]
    )


def comparison_candidates() -> list[tuple[str, Pipeline, Preprocess, bool]]:
    """(name, pipeline, preprocessing, trained with the supplement) for --compare."""
    naive_bayes = Pipeline(
        [
            ("features", _features(char_ngrams=(2, 5), word_min_df=1)),
            ("clf", MultinomialNB()),
        ]
    )
    dummy = Pipeline([("features", TfidfVectorizer()), ("clf", DummyClassifier())])
    marked = preprocess_sentiment_text
    return [
        ("Most-frequent-class baseline", dummy, preprocess_text, False),
        ("v1", build_v1_pipeline(), preprocess_text, False),
        ("v1 + negation marking", build_v1_pipeline(), marked, False),
        ("v1 + supplement", build_v1_pipeline(), preprocess_text, True),
        ("v1 + negation marking + supplement", build_v1_pipeline(), marked, True),
        ("v2 features + MultinomialNB", naive_bayes, marked, True),
        (f"v2 ({BUNDLE_NAME})", build_pipeline(), marked, True),
    ]


def _load(paths: dict[str, Path], role: str, preprocess: Preprocess):
    return load_dataset(
        paths[role],
        text_column="text",
        label_column="sentiment",
        preprocess=preprocess,
    )


def compare(paths: dict[str, Path]) -> None:
    """Print the comparison table. CV scores the main train split only, so rows
    trained with and without the supplement are comparable."""
    print("| Model | CV F1-macro (mean ± std) | Test F1-macro | Challenge F1-macro |")
    print("|---|---|---|---|")
    for name, pipeline, preprocess, with_supplement in comparison_candidates():
        texts, labels, clusters = _load(paths, "train", preprocess)
        extra: tuple[list[str], list[str]] = ([], [])
        if with_supplement:
            extra = _load(paths, "supplement", preprocess)[:2]
        cv = cross_validate(pipeline, texts, labels, clusters, extra=extra)
        pipeline.fit(texts + extra[0], labels + extra[1])
        test, challenge = (
            evaluate(pipeline, *_load(paths, role, preprocess)[:2])
            for role in ("test", "challenge")
        )
        print(
            f"| {name} | {cv['cv_f1_macro_mean']:.3f} ± {cv['cv_f1_macro_std']:.3f} "
            f"| {test['test_f1_macro']:.3f} | {challenge['test_f1_macro']:.3f} |"
        )


TUNING_C = (0.5, 1.0, 2.0, 4.0, 8.0)


def _tuning_scores(
    features: FeatureUnion, texts: list[str], labels: list[str], clusters: list[str]
) -> list[float]:
    """Mean out-of-fold macro F1 over three fold assignments, one per TUNING_C.

    Features do not depend on C, so each fold computes them once.
    """
    totals = [0.0] * len(TUNING_C)
    for seed in range(3):
        splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        predicted = [[""] * len(labels) for _ in TUNING_C]
        for train_idx, valid_idx in splitter.split(texts, labels, clusters):
            fold_labels = [labels[i] for i in train_idx]
            train_x = features.fit_transform([texts[i] for i in train_idx])
            valid_x = features.transform([texts[i] for i in valid_idx])
            for row, c in zip(predicted, TUNING_C, strict=True):
                model = LogisticRegression(C=c, max_iter=1000)
                model.fit(train_x, fold_labels)
                for i, label in zip(valid_idx, model.predict(valid_x), strict=True):
                    row[i] = str(label)
        for position, row in enumerate(predicted):
            totals[position] += f1_score(labels, row, average="macro") / 3
    return totals


def tune(paths: dict[str, Path], *, top: int = 10) -> None:
    """Score the grid on train + supplement. Test and challenge are not read."""
    names, jobs = [], []
    for window in (0, 1, 2, 3):
        preprocess = partial(preprocess_sentiment_text, window=window)
        main, supplement = (
            _load(paths, role, preprocess) for role in ("train", "supplement")
        )
        texts, labels, clusters = (a + b for a, b in zip(main, supplement, strict=True))
        for words, chars, min_df in product(((1, 1), (1, 2)), ((3, 5), (2, 5)), (1, 2)):
            names.append(f"window={window} word={words} char={chars} min_df={min_df}")
            features = _features(
                word_ngrams=words, char_ngrams=chars, word_min_df=min_df
            )
            jobs.append((features, texts, labels, clusters))
    results = Parallel(n_jobs=4)(delayed(_tuning_scores)(*job) for job in jobs)
    ranked = sorted(
        (
            (score, f"{name} C={c}")
            for name, scores in zip(names, results, strict=True)
            for c, score in zip(TUNING_C, scores, strict=True)
        ),
        reverse=True,
    )
    print(f"{len(ranked)} configurations, best {top} by macro F1:")
    for score, config in ranked[:top]:
        print(f"{score:.4f}  {config}")
    without = next(row for row in ranked if row[1].startswith("window=0"))
    print(f"best without negation marking: {without[0]:.4f}  {without[1]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "training" / "output" / BUNDLE_NAME,
        help=f"Bundle output directory (default: training/output/{BUNDLE_NAME}). "
        f"Pass models/sentiment/{BUNDLE_NAME} explicitly to replace the served bundle.",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--compare", action="store_true", help="Print the table and exit."
    )
    mode.add_argument("--tune", action="store_true", help="Print the grid and exit.")
    parser.add_argument(
        "--allow-dirty-data",
        action="store_true",
        help="Train even if the dataset CSVs are untracked or have uncommitted changes.",
    )
    args = parser.parse_args()

    paths = {role: args.data_dir / name for role, name in FILES.items()}
    data = {role: _load(paths, role, preprocess_sentiment_text) for role in FILES}
    provenance = {
        role: file_provenance(path, rows=len(data[role][1]))
        for role, path in paths.items()
    }
    check_clean(provenance, allow_dirty=args.allow_dirty_data)

    if args.tune:
        tune(paths)
        return
    if args.compare:
        compare(paths)
        return

    texts, labels, clusters = data["train"]
    extra = data["supplement"][:2]
    pipeline = build_pipeline()
    cv = cross_validate(pipeline, texts, labels, clusters, extra=extra)
    pipeline.fit(texts + extra[0], labels + extra[1])

    metrics = {
        "cv_macro_f1": cv["cv_f1_macro_mean"],
        "cv_macro_f1_std": cv["cv_f1_macro_std"],
        "oof_accuracy": cv["oof_accuracy"],
        "oof_f1_macro": cv["oof_f1_macro"],
    }
    for role in ("test", "challenge"):
        role_texts, role_labels, _ = data[role]
        scores = evaluate(pipeline, role_texts, role_labels)
        report = class_report(pipeline, role_texts, role_labels, LABEL_ORDER)
        metrics[f"{role}_accuracy"] = scores["test_accuracy"]
        metrics[f"{role}_macro_f1"] = scores["test_f1_macro"]
        metrics[f"per_class_{role}"] = report["per_class_test"]
        metrics[f"confusion_matrix_{role}"] = report["confusion_matrix"]
        print(f"{role}: macro F1 {scores['test_f1_macro']:.4f}")
        print_class_report(report)
    metrics["dataset"] = {f"{role}_rows": len(data[role][1]) for role in FILES}
    print(f"CV macro F1 {cv['cv_f1_macro_mean']:.4f} ± {cv['cv_f1_macro_std']:.4f}")

    out_dir = export_bundle(
        pipeline,
        args.out,
        model_name="tfidf-logreg-sentiment",
        model_version="v2",
        dataset_version="feedback-v1+supplement-v1",
        data_provenance=provenance,
        label_order=LABEL_ORDER,
        threshold=0.5,
        metrics=metrics,
        best_params={
            "clf__C": 4.0,
            "features__char__min_df": 2,
            "features__char__ngram_range": [2, 5],
            "features__word__min_df": 1,
            "features__word__ngram_range": [1, 1],
        },
        preprocessing_version=SENTIMENT_PREPROCESSING_VERSION,
    )
    print(f"bundle written to {out_dir}")


if __name__ == "__main__":
    main()
