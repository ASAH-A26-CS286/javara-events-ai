"""Dataset provenance recorded by the training scripts (training/bundle.py)."""

import hashlib
import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "training_bundle", REPO_ROOT / "training" / "bundle.py"
)
assert _spec is not None and _spec.loader is not None
training_bundle = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(training_bundle)

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")

CSV = "text,sentiment,cluster_id\nacara seru,positive,c1\n"
# Fake credentials: the test checks they are stripped before reaching metadata.
REMOTE_WITH_CREDENTIALS = (
    "https://user:secret@example.com/org/data.git"  # pragma: allowlist secret
)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture
def data_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "data-repo"
    (repo / "data").mkdir(parents=True)
    (repo / "data" / "train.csv").write_text(CSV, encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "remote", "add", "origin", REMOTE_WITH_CREDENTIALS)
    _git(repo, "add", ".")
    _git(
        repo,
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "-qm",
        "data",
    )
    return repo


def test_committed_file_records_commit_hash_and_clean_state(data_repo: Path) -> None:
    csv_path = data_repo / "data" / "train.csv"
    record = training_bundle.file_provenance(csv_path, rows=1)

    assert record["path"] == "data/train.csv"
    assert record["sha256"] == hashlib.sha256(csv_path.read_bytes()).hexdigest()
    assert record["rows"] == 1
    assert record["git_commit"] == _git(data_repo, "rev-parse", "HEAD")
    assert record["dirty"] is False
    training_bundle.check_clean({"train": record}, allow_dirty=False)


def test_remote_credentials_are_not_recorded(data_repo: Path) -> None:
    record = training_bundle.file_provenance(data_repo / "data" / "train.csv", rows=1)

    assert record["git_remote"] == "https://example.com/org/data.git"


def test_modified_file_is_dirty_and_refused(data_repo: Path) -> None:
    csv_path = data_repo / "data" / "train.csv"
    csv_path.write_text(CSV + "acara sepi,negative,c2\n", encoding="utf-8")
    record = training_bundle.file_provenance(csv_path, rows=2)

    assert record["dirty"] is True
    with pytest.raises(SystemExit, match="allow-dirty-data"):
        training_bundle.check_clean({"train": record}, allow_dirty=False)
    training_bundle.check_clean({"train": record}, allow_dirty=True)


@pytest.mark.parametrize("ignored", [False, True])
def test_untracked_or_ignored_file_is_dirty(data_repo: Path, ignored: bool) -> None:
    if ignored:
        (data_repo / ".gitignore").write_text("extra.csv\n", encoding="utf-8")
    csv_path = data_repo / "data" / "extra.csv"
    csv_path.write_text(CSV, encoding="utf-8")

    assert training_bundle.file_provenance(csv_path, rows=1)["dirty"] is True


def test_file_outside_git_records_only_its_name(tmp_path: Path) -> None:
    csv_path = tmp_path / "loose.csv"
    csv_path.write_text(CSV, encoding="utf-8")
    record = training_bundle.file_provenance(csv_path, rows=1)

    assert record["path"] == "loose.csv"
    assert record["git_commit"] is None
    assert record["dirty"] is True
    with pytest.raises(SystemExit, match="not in a git repo"):
        training_bundle.check_clean({"train": record}, allow_dirty=False)
