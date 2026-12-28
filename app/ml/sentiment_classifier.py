"""Production sentiment classification model loader and inference service."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import sklearn

from app.ml.bundle import major_minor, verify_checksums
from app.nlp import SENTIMENT_PREPROCESSORS
from app.schemas.sentiment import (
    PredictSentimentResponse,
    Sentiment,
    SentimentBatchItemResult,
)

DEFAULT_SENTIMENT_MODEL_DIR = Path("models/sentiment/tfidf-logreg-sentiment-v2")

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
        # The intent bundle's model_version is already the full id
        # ("tfidf-logreg-v1"); this bundle's is only "v2", so the id joins the
        # two ("tfidf-logreg-sentiment-v2"). tests/test_sentiment_model.py
        # pins the result.
        self.model_used: str = f"{self.model_name}-{self.model_version}"
        self.threshold: float = float(metadata["threshold"])
        self.preprocessing_version: str = str(metadata["preprocessing_version"])
        # The bundle decides, so an older bundle still gets the text form it
        # was trained on.
        self._preprocess = SENTIMENT_PREPROCESSORS[self.preprocessing_version]
        self.score_method: str = str(metadata["score_method"])
        self.label_order: list[str] = list(label_order)

    def predict(self, text: str) -> PredictSentimentResponse:
        """Preprocess feedback identically to training and run `predict_proba` inference."""
        try:
            cleaned = self._preprocess(text)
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
            cleaned = [self._preprocess(text) for _, text in items]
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
        verify_checksums(resolved_dir, SentimentModelLoadError)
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

    try:
        threshold = float(metadata["threshold"])
    except (TypeError, ValueError) as exc:
        raise SentimentModelLoadError(
            f"Invalid threshold in metadata.json: {metadata['threshold']!r}"
        ) from exc
    if not (0.0 < threshold < 1.0):
        raise SentimentModelLoadError(
            f"Threshold must lie strictly within (0, 1), got {threshold}"
        )

    if str(metadata["preprocessing_version"]) not in SENTIMENT_PREPROCESSORS:
        raise SentimentModelLoadError(
            f"Unknown preprocessing_version {metadata['preprocessing_version']!r}, "
            f"supported: {sorted(SENTIMENT_PREPROCESSORS)}"
        )

    if major_minor(
        str(metadata["sklearn_version"]), SentimentModelLoadError
    ) != major_minor(sklearn.__version__, SentimentModelLoadError):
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
