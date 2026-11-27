import json
from functools import lru_cache
from pathlib import Path

import yaml

PROMPTS_DIR = Path(__file__).parent


@lru_cache
def load_json(name: str) -> dict:
    return json.loads((PROMPTS_DIR / name).read_text(encoding="utf-8"))


@lru_cache
def load_yaml(name: str) -> dict:
    return yaml.safe_load((PROMPTS_DIR / name).read_text(encoding="utf-8"))


@lru_cache
def load_text(name: str) -> str:
    return (PROMPTS_DIR / name).read_text(encoding="utf-8")


def _bullets(entries: list[dict]) -> list[str]:
    return [f"- {e['text']}" for e in entries]


def _flatten(groups: list[dict]) -> list[str]:
    return [item for group in groups for item in group["items"]]


def format_brand(brand: dict) -> str:
    """Renders the brand profile into prompt text. `source` fields are for documentation and are not sent to the LLM."""
    lines = ["Nilai brand:", *_bullets(brand.get("values", []))]
    lines += ["Nada bicara:", *_bullets(brand.get("tone", []))]
    lines.append("Kosakata khas: " + ", ".join(_flatten(brand.get("vocabulary", []))))
    lines.append(
        "Hashtag brand & tema: " + " ".join(_flatten(brand.get("hashtags", [])))
    )
    if rule := brand.get("hashtag_rule"):
        lines.append(f"Aturan hashtag: {rule['text']}")
    lines += ["Hindari:", *_bullets(brand.get("avoid", []))]
    return "\n".join(lines)
