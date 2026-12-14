"""Production sentiment classification model loader and inference service."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import sklearn

from app.nlp import PREPROCESSING_VERSION, preprocess_text
from app.schemas.sentiment import (
    PredictSentimentResponse,
    Sentiment,
    SentimentBatchItemResult,
)

DEFAULT_SENTIMENT_MODEL_DIR = Path("models/sentiment/tfidf-logreg-sentiment-v1")

REQUIRED_ARTIFACT_FILES = (
    "model.joblib",
    "labels.json",
    "metadata.json",
    "checksum.sha256",
)

REQUIRED_METADATA_FIELDS = (
    "model_name",
    "model_version",
    "trained_at",
    "dataset_version",
    "python_version",
    "sklearn_version",
    "label_order",
    "threshold",
    "metrics",
    "preprocessing_version",
    "score_method",
)

EXPECTED_SENTIMENT_VALUES = {member.value for member in Sentiment}


class SentimentModelLoadError(RuntimeError):
    """Raised when the sentiment artifact bundle is missing, corrupt, or incompatible."""


class SentimentInferenceError(RuntimeError):
    """Raised when runtime prediction fails on a loaded sentiment model."""


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _major_minor(version_str: str) -> tuple[str, str]:
    parts = str(version_str).strip().split(".")
    if len(parts) < 2:
        raise SentimentModelLoadError(f"Invalid version format: {version_str!r}")
    return parts[0], parts[1]


def _verify_checksums(model_dir: Path) -> None:
    checksum_path = model_dir / "checksum.sha256"
    parsed: dict[str, str] = {}
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split("  ", 1)
        if len(parts) != 2:
            raise SentimentModelLoadError(
                f"Malformed line in checksum.sha256: {stripped!r}"
            )
        parsed[parts[1]] = parts[0]

    expected_targets = {"model.joblib", "labels.json", "metadata.json"}
    if set(parsed.keys()) != expected_targets:
        raise SentimentModelLoadError(
            f"checksum.sha256 must list {sorted(expected_targets)}, got {sorted(parsed.keys())}"
        )

    for filename, expected_sha in parsed.items():
        actual_sha = _sha256_file(model_dir / filename)
        if actual_sha != expected_sha:
            raise SentimentModelLoadError(f"SHA-256 mismatch for {filename}")


def resolve_sentiment_model_dir(model_dir: Path | str | None = None) -> Path:
    """Resolve sentiment model directory against CWD or repository root."""
    candidate = (
        Path(model_dir) if model_dir is not None else DEFAULT_SENTIMENT_MODEL_DIR
    )
    if candidate.is_absolute() or candidate.exists():
        return candidate
    repo_root = Path(__file__).resolve().parents[2]
    return repo_root / candidate


class SentimentClassifierService:
    """Thread-safe stateless inference wrapper around a preloaded TF-IDF + LogisticRegression pipeline."""

    def __init__(
        self,
        *,
        model: Any,
        metadata: dict[str, Any],
        label_order: list[str],
    ) -> None:
        self._model = model
        self.metadata = metadata
        self.model_name: str = str(metadata["model_name"])
        self.model_version: str = str(metadata["model_version"])
        self.model_used: str = f"{self.model_name}-{self.model_version}"
        self.threshold: float = float(metadata["threshold"])
        self.preprocessing_version: str = str(metadata["preprocessing_version"])
        self.score_method: str = str(metadata["score_method"])
        self.label_order: list[str] = list(label_order)

    def predict(self, text: str) -> PredictSentimentResponse:
        """Preprocess feedback identically to training and run `predict_proba` inference."""
        try:
            cleaned = preprocess_text(text)
            raw_probs = np.asarray(self._model.predict_proba([cleaned])[0], dtype=float)
            best_idx = int(np.argmax(raw_probs))
            label = self.label_order[best_idx]
            confidence = round(float(np.clip(raw_probs[best_idx], 0.0, 1.0)), 4)
            return PredictSentimentResponse(
                sentiment=Sentiment(label),
                confidence=confidence,
                model_used=self.model_used,
            )
        except Exception as exc:
            raise SentimentInferenceError(f"Sentiment inference failed: {exc}") from exc

    def predict_batch(
        self, items: list[tuple[str, str]]
    ) -> list[SentimentBatchItemResult]:
        """Classify a batch of `(item_id, text)` pairs preserving request order."""
        try:
            cleaned = [preprocess_text(text) for _, text in items]
            probs_matrix = np.asarray(self._model.predict_proba(cleaned), dtype=float)
            results: list[SentimentBatchItemResult] = []
            for (item_id, _), raw_probs in zip(items, probs_matrix, strict=True):
                best_idx = int(np.argmax(raw_probs))
                label = self.label_order[best_idx]
                confidence = round(float(np.clip(raw_probs[best_idx], 0.0, 1.0)), 4)
                results.append(
                    SentimentBatchItemResult(
                        id=item_id,
                        sentiment=Sentiment(label),
                        confidence=confidence,
                    )
                )
            return results
        except Exception as exc:
            raise SentimentInferenceError(
                f"Sentiment batch inference failed: {exc}"
            ) from exc


def load_sentiment_classifier(
    model_dir: Path | str | None = None,
) -> SentimentClassifierService:
    """Verify checksums, metadata, sklearn version, and load the sentiment model."""
    resolved_dir = resolve_sentiment_model_dir(model_dir)
    missing = [
        name for name in REQUIRED_ARTIFACT_FILES if not (resolved_dir / name).is_file()
    ]
    if missing:
        raise SentimentModelLoadError(
            f"Missing required sentiment artifact file(s) in {resolved_dir}: {missing}"
        )

    try:
        _verify_checksums(resolved_dir)
        metadata = json.loads(
            (resolved_dir / "metadata.json").read_text(encoding="utf-8")
        )
        labels = json.loads((resolved_dir / "labels.json").read_text(encoding="utf-8"))
    except SentimentModelLoadError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SentimentModelLoadError(
            f"Unreadable sentiment artifact metadata/labels/checksum: {exc}"
        ) from exc

    if not isinstance(metadata, dict):
        raise SentimentModelLoadError("metadata.json root must be a JSON object")
    if not isinstance(labels, list) or not all(isinstance(x, str) for x in labels):
        raise SentimentModelLoadError("labels.json must be a list of strings")

    missing_fields = [
        f for f in REQUIRED_METADATA_FIELDS if f not in metadata or metadata[f] is None
    ]
    if missing_fields:
        raise SentimentModelLoadError(
            f"metadata.json missing required fields: {missing_fields}"
        )

    if str(metadata["preprocessing_version"]) != PREPROCESSING_VERSION:
        raise SentimentModelLoadError(
            f"preprocessing_version mismatch: artifact={metadata['preprocessing_version']!r}, "
            f"runtime={PREPROCESSING_VERSION!r}"
        )

    if _major_minor(str(metadata["sklearn_version"])) != _major_minor(
        sklearn.__version__
    ):
        raise SentimentModelLoadError(
            f"scikit-learn version mismatch: artifact={metadata['sklearn_version']!r}, "
            f"runtime={sklearn.__version__!r}"
        )

    if (
        not isinstance(metadata["label_order"], list)
        or labels != metadata["label_order"]
        or set(labels) != EXPECTED_SENTIMENT_VALUES
    ):
        raise SentimentModelLoadError(
            f"Label contract mismatch: labels.json={labels}, metadata={metadata['label_order']}"
        )

    try:
        model = joblib.load(resolved_dir / "model.joblib")
    except Exception as exc:
        raise SentimentModelLoadError(
            f"Failed to deserialize sentiment model.joblib: {exc}"
        ) from exc
    if not hasattr(model, "predict_proba"):
        raise SentimentModelLoadError(
            "Loaded sentiment model must expose predict_proba"
        )

    model_classes = [str(c) for c in getattr(model, "classes_", [])]
    if model_classes != labels:
        raise SentimentModelLoadError(
            f"model.classes_ {model_classes} does not match labels.json {labels}"
        )

    try:
        service = SentimentClassifierService(
            model=model, metadata=metadata, label_order=labels
        )
    except (TypeError, ValueError) as exc:
        raise SentimentModelLoadError(f"Invalid sentiment metadata: {exc}") from exc
    # Smoke test inference once during startup to confirm end-to-end readiness.
    try:
        service.predict("Acara workshop Javara ini sangat bermanfaat dan rapi.")
    except SentimentInferenceError as exc:
        raise SentimentModelLoadError(f"Startup smoke inference failed: {exc}") from exc
    return service
