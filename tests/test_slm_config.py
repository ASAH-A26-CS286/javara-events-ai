"""The SLM model name must be the same everywhere the repo sets a default.

slm/deploy.sh reads the model from slm/Dockerfile and passes it to both the
image build and the AI service, so a deploy cannot drift. These tests guard
the defaults the script does not touch: the Settings default (local runs and
a deploy without the script) and .env.template (what developers copy).
"""

import re
from pathlib import Path

from app.core.config import Settings

ROOT = Path(__file__).resolve().parents[1]


def _dockerfile_model() -> str:
    text = (ROOT / "slm" / "Dockerfile").read_text(encoding="utf-8")
    [model] = re.findall(r"^ARG SLM_MODEL=(\S+)\s*$", text, flags=re.MULTILINE)
    return model


def _env_template_model() -> str | None:
    text = (ROOT / ".env.template").read_text(encoding="utf-8")
    values = re.findall(r"^SLM_MODEL=(.*)$", text, flags=re.MULTILINE)
    return values[0].strip() if values else None


def test_settings_default_matches_slm_image():
    # The class default, not get_settings(): a local .env may override it.
    assert Settings.model_fields["slm_model"].default == _dockerfile_model()


def test_env_template_matches_slm_image():
    # Empty or absent is fine: the Settings default then applies.
    value = _env_template_model()
    assert value in (None, "", _dockerfile_model())


def test_deploy_script_reads_the_model_from_the_dockerfile():
    script = (ROOT / "slm" / "deploy.sh").read_text(encoding="utf-8")
    assert "s/^ARG SLM_MODEL=//p' slm/Dockerfile" in script
    assert "SLM_MODEL=$SLM_MODEL" in script  # same value sent to the AI service
