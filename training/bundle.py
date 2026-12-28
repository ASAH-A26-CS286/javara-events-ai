"""Shared helpers for the intent and sentiment training scripts.

A bundle is `model.joblib`, `labels.json`, `metadata.json`, and a
`checksum.sha256` listing the SHA-256 of the other three, matching the
format the loaders in `app/ml/` verify at startup.

Texts are preprocessed to plain strings before fitting, so the exported
pipeline only contains scikit-learn objects and stays self-contained
(no custom pickle dependencies).

Every bundle records where its data came from (`data_provenance` in
`metadata.json`): the SHA-256 and row count of each CSV, plus the git
remote, commit, and dirty flag of the repo holding it. Training refuses
CSVs that are untracked or have uncommitted changes, because a bundle
built from them cannot be traced back to a data version.
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import subprocess
import sys
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import joblib
import sklearn
from sklearn.base import clone
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedGroupKFold

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.nlp import PREPROCESSING_VERSION, preprocess_text  # noqa: E402


def load_dataset(
    path: Path,
    *,
    text_column: str,
    label_column: str,
    preprocess: Callable[[str], str] = preprocess_text,
) -> tuple[list[str], list[str], list[str]]:
    """Read a labelled CSV, returning (preprocessed texts, labels, cluster ids)."""
    if not path.is_file():
        raise SystemExit(
            f"Dataset not found: {path}\n"
            "Clone javara-events-data next to this repo or pass --train/--test "
            "with the CSV paths. See training/README.md."
        )
    texts: list[str] = []
    labels: list[str] = []
    clusters: list[str] = []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {text_column, label_column, "cluster_id"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise SystemExit(f"{path} is missing columns: {sorted(missing)}")
        for row in reader:
            texts.append(row[text_column])
            labels.append(row[label_column])
            clusters.append(row["cluster_id"])
    return [preprocess(text) for text in texts], labels, clusters


def _git(cwd: Path, *args: str) -> str | None:
    """Run a git command in cwd; None when git is missing or the command fails."""
    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip()


def _strip_credentials(url: str) -> str:
    """Drop user:token@ from an http(s) remote so it never lands in metadata."""
    parts = urlsplit(url)
    if parts.scheme in {"http", "https"} and "@" in parts.netloc:
        host = parts.netloc.rsplit("@", 1)[1]
        return urlunsplit(parts._replace(netloc=host))
    return url


def file_provenance(path: Path, *, rows: int) -> dict[str, Any]:
    """Describe one dataset CSV: content hash, rows, and the git state behind it.

    `path` is relative to the repo root, or just the file name outside git, so
    no local filesystem layout ends up in metadata. `git_commit` is None when
    the file is not inside a git work tree. `dirty` is True when the file is
    untracked (or ignored) or differs from that commit.
    """
    path = path.resolve()
    record: dict[str, Any] = {
        "path": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": rows,
        "git_remote": None,
        "git_commit": None,
        "dirty": True,
    }
    toplevel = _git(path.parent, "rev-parse", "--show-toplevel")
    if toplevel is None:
        return record
    relative = path.relative_to(Path(toplevel).resolve()).as_posix()
    remote = _git(path.parent, "config", "--get", "remote.origin.url")
    tracked = _git(Path(toplevel), "ls-files", "--error-unmatch", "--", relative)
    status = _git(Path(toplevel), "status", "--porcelain", "--", relative)
    record.update(
        path=relative,
        git_remote=_strip_credentials(remote) if remote else None,
        git_commit=_git(path.parent, "rev-parse", "HEAD"),
        dirty=tracked is None or status != "",
    )
    return record


def check_clean(provenance: Mapping[str, dict[str, Any]], *, allow_dirty: bool) -> None:
    """Stop unless every dataset file is committed and unchanged in git."""
    unclean = [
        f"  {role}: {record['path']}"
        + (" (not in a git repo)" if record["git_commit"] is None else "")
        for role, record in provenance.items()
        if record["dirty"]
    ]
    if not unclean:
        return
    message = (
        "Dataset files are untracked or have uncommitted changes:\n"
        + "\n".join(unclean)
        + "\nCommit them in the data repo, or pass --allow-dirty-data to train "
        "anyway (the bundle then records dirty=true)."
    )
    if not allow_dirty:
        raise SystemExit(message)
    print(f"WARNING: {message}", file=sys.stderr)


Split = tuple[list[str], list[str], list[str]]


def load_splits(
    train_path: Path,
    test_path: Path,
    *,
    label_column: str,
    allow_dirty: bool,
) -> tuple[Split, Split, dict[str, dict[str, Any]]]:
    """Load train and test CSVs, record their provenance, and enforce a clean source."""
    train = load_dataset(train_path, text_column="text", label_column=label_column)
    test = load_dataset(test_path, text_column="text", label_column=label_column)
    provenance = {
        "train": file_provenance(train_path, rows=len(train[1])),
        "test": file_provenance(test_path, rows=len(test[1])),
    }
    check_clean(provenance, allow_dirty=allow_dirty)
    commit = provenance["train"]["git_commit"]
    print(
        f"train={len(train[1])} rows, test={len(test[1])} rows, "
        f"data commit {commit[:12] if commit else 'n/a'}"
    )
    return train, test, provenance


def cross_validate(
    pipeline: Any,
    texts: list[str],
    labels: list[str],
    clusters: list[str],
    *,
    n_splits: int = 5,
    extra: tuple[list[str], list[str]] = ([], []),
) -> dict[str, float]:
    """StratifiedGroupKFold CV by cluster_id; returns macro F1 mean/std and OOF scores.

    `extra` (texts, labels) joins the training side of every fold and is never
    scored, so runs with and without added data are scored on the same rows.
    """
    extra_texts, extra_labels = extra
    splitter = StratifiedGroupKFold(n_splits=n_splits)
    fold_scores: list[float] = []
    oof_predictions: list[str] = [""] * len(labels)
    for train_idx, valid_idx in splitter.split(texts, labels, clusters):
        model = clone(pipeline)
        model.fit(
            [texts[i] for i in train_idx] + extra_texts,
            [labels[i] for i in train_idx] + extra_labels,
        )
        predicted = model.predict([texts[i] for i in valid_idx])
        fold_scores.append(
            f1_score([labels[i] for i in valid_idx], predicted, average="macro")
        )
        for index, label in zip(valid_idx, predicted, strict=True):
            oof_predictions[index] = str(label)
    mean = sum(fold_scores) / len(fold_scores)
    variance = sum((score - mean) ** 2 for score in fold_scores) / len(fold_scores)
    return {
        "cv_f1_macro_mean": round(mean, 6),
        "cv_f1_macro_std": round(variance**0.5, 6),
        "oof_accuracy": round(accuracy_score(labels, oof_predictions), 6),
        "oof_f1_macro": round(f1_score(labels, oof_predictions, average="macro"), 6),
    }


def evaluate(pipeline: Any, texts: list[str], labels: list[str]) -> dict[str, float]:
    predicted = pipeline.predict(texts)
    return {
        "test_accuracy": round(accuracy_score(labels, predicted), 6),
        "test_f1_macro": round(f1_score(labels, predicted, average="macro"), 6),
    }


def class_report(
    pipeline: Any, texts: list[str], labels: list[str], label_order: list[str]
) -> dict[str, Any]:
    """Per-class precision/recall/F1 and the confusion matrix on the test split.

    Matrix rows are actual labels and columns are predicted labels, both in
    `label_order`, so the matrix reads the same way as `labels.json`.
    """
    predicted = pipeline.predict(texts)
    precision, recall, f1, support = precision_recall_fscore_support(
        labels, predicted, labels=label_order, zero_division=0
    )
    matrix = confusion_matrix(labels, predicted, labels=label_order)
    return {
        "per_class_test": {
            label: {
                "precision": round(float(p), 4),
                "recall": round(float(r), 4),
                "f1": round(float(f), 4),
                "support": int(n),
            }
            for label, p, r, f, n in zip(
                label_order, precision, recall, f1, support, strict=True
            )
        },
        "confusion_matrix": {
            "labels": list(label_order),
            "matrix": matrix.tolist(),
        },
    }


def print_class_report(report: Mapping[str, Any]) -> None:
    """Print the confusion matrix (rows actual, columns predicted) and per-class scores."""
    order = report["confusion_matrix"]["labels"]
    width = max(len(label) for label in order)
    print("confusion matrix (rows actual, columns predicted):")
    print(" " * width + " " + " ".join(f"{label:>{width}}" for label in order))
    for label, row in zip(order, report["confusion_matrix"]["matrix"], strict=True):
        print(f"{label:>{width}} " + " ".join(f"{count:>{width}}" for count in row))
    for label, scores in report["per_class_test"].items():
        print(
            f"{label:>{width}}  precision {scores['precision']:.4f}  "
            f"recall {scores['recall']:.4f}  f1 {scores['f1']:.4f}  "
            f"n={scores['support']}"
        )


def compare(candidates: Mapping[str, Any], train: Split, test: Split) -> None:
    """Print a Markdown comparison table; every candidate sees the same folds and split."""
    train_texts, train_labels, train_clusters = train
    test_texts, test_labels, _ = test
    print("| Model | CV F1-macro (mean ± std) | Test F1-macro | Test accuracy |")
    print("|---|---|---|---|")
    for name, pipeline in candidates.items():
        metrics = cross_validate(pipeline, train_texts, train_labels, train_clusters)
        pipeline.fit(train_texts, train_labels)
        metrics.update(evaluate(pipeline, test_texts, test_labels))
        print(
            f"| {name} | {metrics['cv_f1_macro_mean']:.3f} ± "
            f"{metrics['cv_f1_macro_std']:.3f} | {metrics['test_f1_macro']:.3f} | "
            f"{metrics['test_accuracy']:.3f} |"
        )


def export_bundle(
    pipeline: Any,
    out_dir: Path,
    *,
    model_name: str,
    model_version: str,
    dataset_version: str,
    data_provenance: dict[str, dict[str, Any]],
    label_order: list[str],
    threshold: float,
    metrics: dict[str, Any],
    best_params: dict[str, Any],
    preprocessing_version: str = PREPROCESSING_VERSION,
) -> Path:
    """Write model.joblib, labels.json, metadata.json, checksum.sha256 to out_dir."""
    if list(pipeline.classes_) != label_order:
        raise SystemExit(
            f"Pipeline classes {list(pipeline.classes_)} do not match "
            f"label_order {label_order}"
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, out_dir / "model.joblib")
    (out_dir / "labels.json").write_text(
        json.dumps(label_order, indent=2) + "\n", encoding="utf-8"
    )
    metadata = {
        "model_name": model_name,
        "model_version": model_version,
        "trained_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_version": dataset_version,
        "data_provenance": data_provenance,
        "python_version": platform.python_version(),
        "sklearn_version": sklearn.__version__,
        "joblib_version": joblib.__version__,
        "label_order": label_order,
        "threshold": threshold,
        "metrics": metrics,
        "preprocessing_version": preprocessing_version,
        "score_method": "predict_proba",
        "best_params": best_params,
        "custom_pickle_dependencies": False,
    }
    (out_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    lines = [
        f"{hashlib.sha256((out_dir / name).read_bytes()).hexdigest()}  {name}"
        for name in ("model.joblib", "labels.json", "metadata.json")
    ]
    (out_dir / "checksum.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_dir
