"""Checks shared by the model bundle loaders (intent and sentiment).

A bundle is `model.joblib`, `labels.json`, `metadata.json`, and a
`checksum.sha256` listing the SHA-256 of the other three. Each loader passes
its own error class so failures surface as that model's load error.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

CHECKSUM_TARGETS = frozenset({"model.joblib", "labels.json", "metadata.json"})

# `sha256sum` output: "<hash>  <name>" (text mode) or "<hash> *<name>"
# (binary mode, `sha256sum -b`). One space is accepted too.
_CHECKSUM_LINE = re.compile(r"^([0-9a-fA-F]{64})\s+\*?(\S.*)$")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def major_minor(version: str, error: type[Exception]) -> tuple[str, str]:
    """("1", "9") from "1.9.1"; raises `error` for a malformed version."""
    parts = str(version).strip().split(".")
    if len(parts) < 2:
        raise error(f"Invalid version format: {version!r}")
    return parts[0], parts[1]


def verify_checksums(model_dir: Path, error: type[Exception]) -> None:
    """Check `checksum.sha256` lists exactly the three bundle files and that
    each hash matches. Raises `error` on any problem, including an unreadable
    checksum file."""
    checksum_path = model_dir / "checksum.sha256"
    try:
        lines = checksum_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise error(f"Unreadable checksum.sha256: {exc}") from exc

    parsed: dict[str, str] = {}
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        match = _CHECKSUM_LINE.match(stripped)
        if match is None:
            raise error(f"Malformed line in checksum.sha256: {stripped!r}")
        parsed[match.group(2)] = match.group(1).lower()

    if set(parsed) != CHECKSUM_TARGETS:
        raise error(
            f"checksum.sha256 must list {sorted(CHECKSUM_TARGETS)}, got {sorted(parsed)}"
        )

    for filename, expected_sha in parsed.items():
        try:
            actual_sha = sha256_file(model_dir / filename)
        except OSError as exc:
            raise error(f"Unreadable {filename}: {exc}") from exc
        if actual_sha != expected_sha:
            raise error(f"SHA-256 mismatch for {filename}")
