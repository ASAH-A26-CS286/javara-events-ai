import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT = Path(__file__).resolve().parents[2]
_PYPROJECT = _ROOT / "pyproject.toml"
with _PYPROJECT.open("rb") as f:
    _project = tomllib.load(f)["project"]

APP_NAME: str = _project["name"]
APP_VERSION: str = _project["version"]
APP_DESCRIPTION: str = _project.get("description", "")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ROOT / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )

    # App Metadata
    environment: Literal["local", "staging", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Mandatory
    internal_api_key: SecretStr
    gemini_api_key: SecretStr
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_image_model: str = "gemini-3.1-flash-image"
    # Backup step of the image chain; a different model generation than the
    # primary so a single-generation outage does not take out both steps.
    gemini_image_fallback_model: str = "gemini-2.5-flash-image"
    gemini_embedding_model: str = "gemini-embedding-001"

    # Optional
    anthropic_api_key: SecretStr | None = None
    # Ollama service (javara-events-slm). Unset = /chat skips the SLM step and
    # answers info_javara with Gemini.
    slm_url: AnyHttpUrl | None = None
    # Ollama model tag; must match the model baked into the SLM image.
    slm_model: str = "gemma4:e2b"
    # The SLM Cloud Run service is private (IAM invoker): send a Google ID
    # token minted from the metadata server. Off for a local Ollama.
    slm_use_id_token: bool = False

    # Tuning & Path
    upstream_timeout_seconds: float = 30.0
    # /generate-caption budget: BE timeout 25 s - 3 s = 22 s
    # deadline; each LLM step gets at most 10s.
    caption_deadline_seconds: float = 22.0
    caption_step_timeout_seconds: float = 10.0
    # /generate-image budget: BE timeout 45 s - 3 s = 42 s deadline. Each
    # Gemini step gets at most 18 s; text compositing gets the last 3 s.
    image_deadline_seconds: float = 42.0
    image_step_timeout_seconds: float = 18.0
    image_compose_timeout_seconds: float = 3.0
    model_dir: Path = Path("models")
    intent_model_dir: Path = Path("models/intent/tfidf-logreg-v1")
    sentiment_model_dir: Path = Path("models/sentiment/tfidf-logreg-sentiment-v1")
    # RAG index built by `python -m rag.build_index` and copied into the image.
    # Not under data/: that folder is gitignored, so Cloud Build would not upload it.
    chroma_dir: Path = Path("rag/chroma")
    rag_top_k: int = 4
    # Cosine distance cut-off; chunks farther than this are not sent to the LLM.
    # Calibrate with `python -m rag.query` on the real knowledge base.
    rag_max_distance: float = 0.40
    rag_embed_timeout_seconds: float = 3.0
    # /chat budget: BE timeout 30 s - 3 s = 27 s deadline. Intent and
    # retrieval take the first few seconds; the info_javara answer chain is
    # SLM (17 s, covers a cold start) -> Gemini (8 s) -> template.
    chat_deadline_seconds: float = 27.0
    rag_slm_timeout_seconds: float = 17.0
    rag_gemini_timeout_seconds: float = 8.0

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


def _format_errors(err: ValidationError) -> str:
    lines = []
    for e in err.errors():
        name = str(e["loc"][0]).upper()
        reason = "required" if e["type"] == "missing" else e["msg"]
        lines.append(f"  - {name}: {reason}")
    return (
        "Invalid configuration. Please check .env file or environment variable:\n"
        + "\n".join(lines)
    )


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as err:
        raise SystemExit(_format_errors(err)) from None
