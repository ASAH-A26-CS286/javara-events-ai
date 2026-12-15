"""Shared helpers for the intent and sentiment training scripts.

A bundle is `model.joblib`, `labels.json`, `metadata.json`, and a
`checksum.sha256` listing the SHA-256 of the other three, matching the
format the loaders in `app/ml/` verify at startup.

Texts are preprocessed to plain strings before fitting, so the exported
pipeline only contains scikit-learn objects and stays self-contained
(no custom pickle dependencies).
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import sklearn
from sklearn.base import clone
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.nlp import PREPROCESSING_VERSION, preprocess_series  # noqa: E402


def load_dataset(
    path: Path, *, text_column: str, label_column: str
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
    return preprocess_series(texts), labels, clusters


def cross_validate(
    pipeline: Any,
    texts: list[str],
    labels: list[str],
    clusters: list[str],
    *,
    n_splits: int = 5,
) -> dict[str, float]:
    """StratifiedGroupKFold CV by cluster_id; returns macro F1 mean/std and OOF scores."""
    splitter = StratifiedGroupKFold(n_splits=n_splits)
    fold_scores: list[float] = []
    oof_predictions: list[str] = [""] * len(labels)
    for train_idx, valid_idx in splitter.split(texts, labels, clusters):
        model = clone(pipeline)
        model.fit([texts[i] for i in train_idx], [labels[i] for i in train_idx])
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


def export_bundle(
    pipeline: Any,
    out_dir: Path,
    *,
    model_name: str,
    model_version: str,
    dataset_version: str,
    label_order: list[str],
    threshold: float,
    metrics: dict[str, Any],
    best_params: dict[str, Any],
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
        "python_version": platform.python_version(),
        "sklearn_version": sklearn.__version__,
        "joblib_version": joblib.__version__,
        "label_order": label_order,
        "threshold": threshold,
        "metrics": metrics,
        "preprocessing_version": PREPROCESSING_VERSION,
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
