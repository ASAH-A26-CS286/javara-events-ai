"""Checksum and version checks shared by the model bundle loaders."""

import hashlib
from pathlib import Path

import pytest

from app.ml.bundle import major_minor, verify_checksums


class BundleError(Exception):
    pass


FILES = {
    "model.joblib": b"model-bytes",
    "labels.json": b'["negative", "positive"]',
    "metadata.json": b'{"model_name": "x"}',
}


def _bundle(tmp_path: Path, line_format: str = "{sha}  {name}") -> Path:
    for name, content in FILES.items():
        (tmp_path / name).write_bytes(content)
    lines = [
        line_format.format(sha=hashlib.sha256(content).hexdigest(), name=name)
        for name, content in FILES.items()
    ]
    (tmp_path / "checksum.sha256").write_text("\n".join(lines) + "\n")
    return tmp_path


@pytest.mark.parametrize(
    "line_format",
    [
        "{sha}  {name}",  # sha256sum text mode
        "{sha} *{name}",  # sha256sum -b (binary mode)
        "{sha} {name}",  # single space
    ],
)
def test_verify_checksums_accepts_sha256sum_formats(tmp_path, line_format):
    verify_checksums(_bundle(tmp_path, line_format), BundleError)


def test_verify_checksums_accepts_uppercase_hex(tmp_path):
    bundle = _bundle(tmp_path)
    path = bundle / "checksum.sha256"
    path.write_text(
        "\n".join(
            f"{sha.upper()}  {name}"
            for sha, name in (
                line.split("  ") for line in path.read_text().split("\n") if line
            )
        )
    )
    verify_checksums(bundle, BundleError)


def test_verify_checksums_rejects_hash_mismatch(tmp_path):
    bundle = _bundle(tmp_path)
    (bundle / "labels.json").write_bytes(b'["positive", "negative"]')

    with pytest.raises(BundleError, match="mismatch for labels.json"):
        verify_checksums(bundle, BundleError)


def test_verify_checksums_rejects_malformed_line(tmp_path):
    bundle = _bundle(tmp_path)
    (bundle / "checksum.sha256").write_text("not-a-hash  model.joblib\n")

    with pytest.raises(BundleError, match="Malformed line"):
        verify_checksums(bundle, BundleError)


def test_verify_checksums_requires_exactly_the_three_files(tmp_path):
    bundle = _bundle(tmp_path)
    lines = (bundle / "checksum.sha256").read_text().splitlines()
    (bundle / "checksum.sha256").write_text("\n".join(lines[:2]) + "\n")

    with pytest.raises(BundleError, match="must list"):
        verify_checksums(bundle, BundleError)


def test_verify_checksums_wraps_unreadable_checksum_file(tmp_path):
    bundle = _bundle(tmp_path)
    (bundle / "checksum.sha256").write_bytes(b"\xff\xfe\x00 not utf-8")

    with pytest.raises(BundleError, match="Unreadable checksum.sha256"):
        verify_checksums(bundle, BundleError)


def test_major_minor():
    assert major_minor("1.9.1", BundleError) == ("1", "9")
    with pytest.raises(BundleError):
        major_minor("1", BundleError)
