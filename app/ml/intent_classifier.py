"""Production intent classification model loader and inference service (WBS 6.4.1)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import sklearn

from app.core.config import Settings
from app.nlp import PREPROCESSING_VERSION, preprocess_text
from app.schemas.intent import Intent, PredictIntentResponse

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

EXPECTED_INTENT_VALUES = {member.value for member in Intent}


class IntentModelLoadError(RuntimeError):
    """Raised when the intent artifact bundle is missing, corrupt, or incompatible."""


class IntentInferenceError(RuntimeError):
    """Raised when runtime prediction fails on a loaded intent model."""


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _major_minor(version_str: str) -> tuple[str, str]:
    parts = str(version_str).strip().split(".")
    if len(parts) < 2:
        raise IntentModelLoadError(f"Invalid version format: {version_str!r}")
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
            raise IntentModelLoadError(
                f"Malformed line in checksum.sha256: {stripped!r}"
            )
        parsed[parts[1]] = parts[0]

    expected_targets = {"model.joblib", "labels.json", "metadata.json"}
    if set(parsed.keys()) != expected_targets:
        raise IntentModelLoadError(
            f"checksum.sha256 must list {sorted(expected_targets)}, got {sorted(parsed.keys())}"
        )

    for filename, expected_sha in parsed.items():
        target = model_dir / filename
        actual_sha = _sha256_file(target)
        if actual_sha != expected_sha:
            raise IntentModelLoadError(f"SHA-256 mismatch for {filename}")


def resolve_intent_model_dir(settings: Settings) -> Path:
    """Resolve `settings.intent_model_dir` against CWD or project root."""
    candidate = Path(settings.intent_model_dir)
    if candidate.is_absolute() or candidate.exists():
        return candidate
    repo_root = Path(__file__).resolve().parents[2]
    return repo_root / candidate


class IntentClassifierService:
    """Thread-safe stateless inference wrapper around a preloaded TF-IDF + classifier pipeline."""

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
        self.threshold: float = float(metadata["threshold"])
        self.preprocessing_version: str = str(metadata["preprocessing_version"])
        self.score_method: str = str(metadata["score_method"])
        self.label_order: list[str] = list(label_order)

    def predict(self, text: str) -> PredictIntentResponse:
        """Preprocess input identically to training and run `predict_proba` inference."""
        try:
            cleaned = preprocess_text(text)
            raw_probs = np.asarray(self._model.predict_proba([cleaned])[0], dtype=float)
            if raw_probs.shape != (len(self.label_order),):
                raise IntentInferenceError(
                    f"Unexpected probability shape {raw_probs.shape}, expected ({len(self.label_order)},)"
                )
            if not np.all(np.isfinite(raw_probs)):
                raise IntentInferenceError("Model returned non-finite probabilities")

            total = float(np.sum(raw_probs))
            if total <= 0.0:
                raise IntentInferenceError("Model probability sum must be positive")
            if abs(total - 1.0) > 1e-6:
                raw_probs = raw_probs / total

            raw_probs = np.clip(raw_probs, 0.0, 1.0)
            scores = {
                lbl: float(prob)
                for lbl, prob in zip(self.label_order, raw_probs, strict=True)
            }
            best_label = max(self.label_order, key=lambda lbl: scores[lbl])
            confidence = scores[best_label]
            return PredictIntentResponse(
                intent=Intent(best_label),
                confidence=confidence,
                is_confident=confidence >= self.threshold,
                threshold=self.threshold,
                model_used=self.model_version,
                scores=scores,
            )
        except IntentInferenceError:
            raise
        except Exception as exc:
            raise IntentInferenceError(
                f"Failed during intent inference: {exc}"
            ) from exc


def load_intent_classifier(model_dir: Path) -> IntentClassifierService:
    """Validate artifact files, checksums, metadata compatibility, and load model once."""
    if not model_dir.is_dir():
        raise IntentModelLoadError(f"Intent model directory not found: {model_dir}")

    for filename in REQUIRED_ARTIFACT_FILES:
        if not (model_dir / filename).is_file():
            raise IntentModelLoadError(
                f"Missing required artifact file: {model_dir / filename}"
            )

    _verify_checksums(model_dir)

    try:
        labels_data = json.loads(
            (model_dir / "labels.json").read_text(encoding="utf-8")
        )
        metadata = json.loads((model_dir / "metadata.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IntentModelLoadError(
            f"Invalid JSON in artifact metadata/labels: {exc}"
        ) from exc

    if not isinstance(metadata, dict):
        raise IntentModelLoadError("metadata.json root must be a JSON object")

    missing = [
        key
        for key in REQUIRED_METADATA_FIELDS
        if key not in metadata or metadata[key] is None
    ]
    if missing:
        raise IntentModelLoadError(f"metadata.json missing required fields: {missing}")

    try:
        threshold = float(metadata["threshold"])
    except (TypeError, ValueError) as exc:
        raise IntentModelLoadError(
            f"Invalid threshold in metadata.json: {metadata['threshold']!r}"
        ) from exc
    if not (0.0 < threshold < 1.0):
        raise IntentModelLoadError(
            f"Threshold must lie strictly within (0, 1), got {threshold}"
        )

    if metadata["preprocessing_version"] != PREPROCESSING_VERSION:
        raise IntentModelLoadError(
            f"Incompatible preprocessing version: artifact={metadata['preprocessing_version']!r}, "
            f"runtime={PREPROCESSING_VERSION!r}"
        )

    if _major_minor(str(metadata["sklearn_version"])) != _major_minor(
        sklearn.__version__
    ):
        raise IntentModelLoadError(
            f"Incompatible scikit-learn major.minor version: artifact={metadata['sklearn_version']!r}, "
            f"runtime={sklearn.__version__!r}"
        )

    if not isinstance(labels_data, list) or [str(x) for x in labels_data] != list(
        metadata["label_order"]
    ):
        raise IntentModelLoadError("labels.json does not match metadata['label_order']")

    label_order = [str(lbl) for lbl in labels_data]
    if (
        len(label_order) != len(EXPECTED_INTENT_VALUES)
        or set(label_order) != EXPECTED_INTENT_VALUES
    ):
        raise IntentModelLoadError(
            f"Label set mismatch with Intent enum: got {label_order}, expected {sorted(EXPECTED_INTENT_VALUES)}"
        )

    try:
        model = joblib.load(model_dir / "model.joblib")
    except Exception as exc:
        raise IntentModelLoadError(
            f"Failed to deserialize model.joblib: {exc}"
        ) from exc

    if not hasattr(model, "predict_proba"):
        raise IntentModelLoadError("Loaded model does not implement predict_proba")

    classes_attr = getattr(model, "classes_", None)
    if (
        classes_attr is None
        and hasattr(model, "named_steps")
        and "classifier" in model.named_steps
    ):
        classes_attr = getattr(model.named_steps["classifier"], "classes_", None)
    if classes_attr is None or [str(c) for c in classes_attr] != label_order:
        raise IntentModelLoadError(
            "Loaded model.classes_ does not match labels.json order"
        )

    service = IntentClassifierService(
        model=model, metadata=metadata, label_order=label_order
    )
    # Smoke test inference once during startup to confirm end-to-end readiness.
    try:
        service.predict("cek jadwal workshop javara")
    except Exception as exc:
        raise IntentModelLoadError(f"Startup smoke inference failed: {exc}") from exc

    return service
