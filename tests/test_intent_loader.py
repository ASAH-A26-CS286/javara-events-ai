import hashlib
import json
import shutil
from pathlib import Path

import joblib
import pytest

from app.ml import IntentModelLoadError, load_intent_classifier

MODEL_SRC_DIR = (
    Path(__file__).resolve().parents[1] / "models" / "intent" / "tfidf-logreg-v1"
)


def _copy_bundle(tmp_path: Path) -> Path:
    dst = tmp_path / "tfidf-logreg-v1"
    shutil.copytree(MODEL_SRC_DIR, dst)
    return dst


def _rehash_checksums(bundle_dir: Path) -> None:
    lines = []
    for name in ("model.joblib", "labels.json", "metadata.json"):
        digest = hashlib.sha256((bundle_dir / name).read_bytes()).hexdigest()
        lines.append(f"{digest}  {name}")
    (bundle_dir / "checksum.sha256").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def test_load_valid_intent_bundle():
    service = load_intent_classifier(MODEL_SRC_DIR)

    assert service.model_version == "tfidf-logreg-v1"
    assert service.threshold == pytest.approx(0.30)
    assert service.preprocessing_version == "v1.0.0"
    assert service.score_method == "predict_proba"


def test_load_fails_when_dir_missing(tmp_path):
    with pytest.raises(IntentModelLoadError, match="not found"):
        load_intent_classifier(tmp_path / "missing-dir")


def test_load_fails_when_artifact_file_missing(tmp_path):
    bundle = _copy_bundle(tmp_path)
    (bundle / "labels.json").unlink()

    with pytest.raises(IntentModelLoadError, match="Missing required artifact"):
        load_intent_classifier(bundle)


def test_load_fails_when_checksum_corrupted(tmp_path):
    bundle = _copy_bundle(tmp_path)
    (bundle / "model.joblib").write_bytes(b"corrupted-model-bytes")

    with pytest.raises(IntentModelLoadError, match="SHA-256 mismatch"):
        load_intent_classifier(bundle)


def test_load_fails_when_metadata_missing_required_field(tmp_path):
    bundle = _copy_bundle(tmp_path)
    meta = json.loads((bundle / "metadata.json").read_text(encoding="utf-8"))
    del meta["score_method"]
    (bundle / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    _rehash_checksums(bundle)

    with pytest.raises(IntentModelLoadError, match="missing required fields"):
        load_intent_classifier(bundle)


def test_load_fails_when_labels_mismatch_intent_enum(tmp_path):
    bundle = _copy_bundle(tmp_path)
    bad_labels = [
        "cara_daftar",
        "di_luar_konteks",
        "hubungi_admin",
        "info_javara",
        "unknown",
    ]
    (bundle / "labels.json").write_text(json.dumps(bad_labels), encoding="utf-8")
    meta = json.loads((bundle / "metadata.json").read_text(encoding="utf-8"))
    meta["label_order"] = bad_labels
    (bundle / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    _rehash_checksums(bundle)

    with pytest.raises(IntentModelLoadError, match="Label set mismatch"):
        load_intent_classifier(bundle)


def test_load_fails_when_preprocessing_version_incompatible(tmp_path):
    bundle = _copy_bundle(tmp_path)
    meta = json.loads((bundle / "metadata.json").read_text(encoding="utf-8"))
    meta["preprocessing_version"] = "v9.9.9"
    (bundle / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    _rehash_checksums(bundle)

    with pytest.raises(IntentModelLoadError, match="preprocessing version"):
        load_intent_classifier(bundle)


def test_load_fails_when_sklearn_version_incompatible(tmp_path):
    bundle = _copy_bundle(tmp_path)
    meta = json.loads((bundle / "metadata.json").read_text(encoding="utf-8"))
    meta["sklearn_version"] = "1.5.0"
    (bundle / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    _rehash_checksums(bundle)

    with pytest.raises(IntentModelLoadError, match="scikit-learn major.minor"):
        load_intent_classifier(bundle)


def test_load_fails_when_model_lacks_predict_proba(tmp_path):
    bundle = _copy_bundle(tmp_path)
    joblib.dump({"not": "a classifier"}, bundle / "model.joblib")
    _rehash_checksums(bundle)

    with pytest.raises(IntentModelLoadError, match="predict_proba"):
        load_intent_classifier(bundle)
