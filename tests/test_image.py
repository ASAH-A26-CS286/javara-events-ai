"""/generate-image: prompt input, fallback chain, compositing retry, and endpoint."""

import asyncio
import base64
import random
import time

import pytest
from fastapi import status

from app.core.config import get_settings
from app.providers import gemini
from app.providers.gemini import ProviderError
from app.schemas.generate import MAX_IMAGE_BYTES, ImageRatio, PromoEvent
from app.services import image as svc
from app.services import image_compose

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py

EVENT = {
    "id": "evt_001",
    "title": "Workshop Fermentasi Pangan Nusantara",
    "theme": "Kuliner & Fermentasi",
    "scheduled_at": "2026-12-05T03:00:00Z",
    "location_type": "javara_store_kemang",
    "location_name": "Javara Store Kemang, Jakarta Selatan",
    "collaborator": "Chef Budi & Komunitas Pangan Lokal",
}

AI_IMAGE = b"ai-background"


def _body(ratios=("4:5", "9:16"), **event_patch):
    return {"event": {**EVENT, **event_patch}, "ratios": list(ratios)}


def _models():
    settings = get_settings()
    return settings.gemini_image_model, settings.gemini_image_fallback_model


def _fake_gemini(monkeypatch, behaviors=None):
    """Replace Gemini image calls. behaviors maps model name -> exception
    instance or async callable; models not listed return AI_IMAGE.
    Returns the list of calls made."""
    behaviors = behaviors or {}
    calls = []

    async def fake(prompt, *, model=None, aspect_ratio=None, timeout=None):
        calls.append({"prompt": prompt, "model": model, "aspect_ratio": aspect_ratio})
        behavior = behaviors.get(model)
        if isinstance(behavior, Exception):
            raise behavior
        if callable(behavior):
            return await behavior()
        return AI_IMAGE

    monkeypatch.setattr(gemini, "generate_image", fake)
    return calls


def _fake_compose(monkeypatch, fail=lambda background, ratio: False, size=None):
    """Replace text compositing. Output encodes which background and archetype
    were used, so tests can check what reached the compositor."""
    calls = []

    def fake(background, event, ratio, archetype):
        calls.append({"background": background, "ratio": ratio, "archetype": archetype})
        if fail(background, ratio):
            raise image_compose.ComposeError("cannot composite")
        if size is not None and background == AI_IMAGE:
            return b"x" * size
        source = b"ai" if background == AI_IMAGE else b"default"
        return source + b"|" + archetype.encode()

    monkeypatch.setattr(image_compose, "compose", fake)
    return calls


def _decoded(item):
    return base64.b64decode(item["image_base64"])


# ---------------------------------------------------------------- prompt input


@pytest.mark.parametrize(
    ("title", "theme", "archetype"),
    [
        (
            "Workshop Fermentasi Pangan Nusantara",
            "Kuliner & Fermentasi",
            "V1_EDITORIAL_DARK",
        ),
        ("Festival Pangan Lokal", None, "V4_SPLIT_PANEL"),
        ("Pop-up Market Petani Kemang", None, "V3_BOTANICAL_LIGHT"),
        ("Jamuan Malam", "Cerita masyarakat adat", "V2_ATMOSPHERIC_CENTER"),
    ],
)
def test_choose_archetype_from_title_and_theme(title, theme, archetype):
    event = PromoEvent(**{**EVENT, "title": title, "theme": theme})
    assert svc.choose_archetype(event) == archetype


def test_every_archetype_exists_in_layout_spec():
    archetypes = svc.load_json(svc.LAYOUT_FILE)["archetypes"]
    assert svc.DEFAULT_ARCHETYPE in archetypes
    for archetype, _ in svc._ARCHETYPE_KEYWORDS:
        assert "ai_prompt_contract" in archetypes[archetype]


@pytest.mark.parametrize("ratio", list(ImageRatio))
def test_prompt_uses_archetype_contract_and_ratio(ratio):
    contract = svc.load_json(svc.LAYOUT_FILE)["archetypes"]["V3_BOTANICAL_LIGHT"][
        "ai_prompt_contract"
    ]
    prompt = svc.build_image_prompt(PromoEvent(**EVENT), ratio, "V3_BOTANICAL_LIGHT")

    assert contract["composition"] in prompt
    assert contract["negative_prompt"] in prompt
    assert ratio.value in prompt
    assert "Workshop Fermentasi Pangan Nusantara (Kuliner & Fermentasi)" in prompt
    assert "$" not in prompt  # every template placeholder was filled


@pytest.mark.parametrize(
    "archetype", list(svc.load_json(svc.LAYOUT_FILE)["archetypes"])
)
def test_composition_contract_has_no_numbers_the_model_could_draw(archetype):
    # Gemini has drawn percentages from the contract onto the background as
    # labels, so positions are described in words only.
    contract = svc.load_json(svc.LAYOUT_FILE)["archetypes"][archetype][
        "ai_prompt_contract"
    ]
    prompt = svc.build_image_prompt(
        PromoEvent(**EVENT), ImageRatio.STORY_9_16, archetype
    )
    composition = contract["composition"]

    assert not any(ch.isdigit() for ch in composition)
    # Asking for a calm "band" where "the title goes" made the model draw a
    # translucent box there; the scene itself must provide the space.
    assert "band" not in composition and "title" not in composition
    assert "%" not in composition and "#" not in composition
    assert "percentage labels" in contract["negative_prompt"]
    assert "percentages" not in prompt.casefold()


def test_prompt_names_the_theme_label_not_the_code():
    event = PromoEvent(
        **{**EVENT, "title": "Kelas Sambal", "theme": "workshop_tasting"}
    )
    prompt = svc.build_image_prompt(event, ImageRatio.PORTRAIT_4_5, "V1_EDITORIAL_DARK")
    assert "Kelas Sambal (Workshop & Cicip)" in prompt
    assert "workshop_tasting" not in prompt


def test_prompt_does_not_repeat_theme_already_in_title():
    event = PromoEvent(**{**EVENT, "title": "Kelas Fermentasi", "theme": "fermentasi"})
    prompt = svc.build_image_prompt(event, ImageRatio.PORTRAIT_4_5, "V1_EDITORIAL_DARK")
    assert "Kelas Fermentasi (" not in prompt


def test_variation_only_on_regenerate():
    assert svc.variation_instruction(False) == ""
    variation = svc.variation_instruction(True, random.Random(0))
    assert any(choice in variation for choice in svc._VARIATIONS)


# ----------------------------------------------------------------- background


@pytest.mark.parametrize("ratio", list(ImageRatio))
def test_default_background_is_bundled_for_every_ratio(ratio):
    data = svc.load_default_background(ratio)
    assert data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"


def test_missing_default_background_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(svc, "BACKGROUNDS_DIR", tmp_path)
    with pytest.raises(FileNotFoundError):
        svc.load_default_background(ImageRatio.PORTRAIT_4_5)


# ------------------------------------------------------------------- endpoint


def test_endpoint_returns_primary_images_in_ratio_order(client, monkeypatch):
    primary, _ = _models()
    calls = _fake_gemini(monkeypatch)
    _fake_compose(monkeypatch)

    response = client.post(
        "/generate-image", json=_body(("9:16", "4:5")), headers=HEADERS
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert [i["ratio"] for i in body["images"]] == ["9:16", "4:5"]
    for item, size in zip(body["images"], [(1080, 1920), (1080, 1350)], strict=True):
        assert item["status"] == "success"
        assert item["mime_type"] == "image/png"
        assert (item["width"], item["height"]) == size
        assert item["model_used"] == primary
        assert item["fallback_used"] is False
        assert item["error"] is None
        assert _decoded(item) == b"ai|V1_EDITORIAL_DARK"
    assert body["disclaimer"] == "Draft AI — wajib ditinjau"
    assert body["latency_ms"] >= 0
    assert sorted(c["aspect_ratio"] for c in calls) == ["4:5", "9:16"]
    assert {c["model"] for c in calls} == {primary}


def test_endpoint_single_ratio_calls_gemini_once(client, monkeypatch):
    calls = _fake_gemini(monkeypatch)
    _fake_compose(monkeypatch)

    response = client.post("/generate-image", json=_body(("9:16",)), headers=HEADERS)

    assert [i["ratio"] for i in response.json()["images"]] == ["9:16"]
    assert len(calls) == 1


def test_endpoint_falls_back_to_backup_model(client, monkeypatch):
    primary, backup = _models()
    _fake_gemini(monkeypatch, {primary: ProviderError("gemini image error 429")})
    _fake_compose(monkeypatch)

    item = client.post("/generate-image", json=_body(("4:5",)), headers=HEADERS).json()[
        "images"
    ][0]

    assert item["status"] == "success"
    assert item["model_used"] == backup
    assert item["fallback_used"] is True
    assert _decoded(item) == b"ai|V1_EDITORIAL_DARK"


def test_endpoint_falls_back_to_default_background_with_default_archetype(
    client, monkeypatch
):
    primary, backup = _models()
    _fake_gemini(
        monkeypatch,
        {primary: ProviderError("quota"), backup: ProviderError("no image")},
    )
    compose_calls = _fake_compose(monkeypatch)

    # A festival event picks V4, but the default background is made for V1.
    body = _body(title="Festival Pangan Lokal")
    images = client.post("/generate-image", json=body, headers=HEADERS).json()["images"]

    for item in images:
        assert item["status"] == "success"
        assert item["model_used"] == "default-background"
        assert item["fallback_used"] is True
    assert {c["archetype"] for c in compose_calls} == {svc.DEFAULT_ARCHETYPE}


def test_endpoint_falls_back_when_gemini_is_too_slow(client, monkeypatch):
    monkeypatch.setenv("IMAGE_STEP_TIMEOUT_SECONDS", "0.05")
    get_settings.cache_clear()
    primary, backup = _models()

    async def slow():
        await asyncio.sleep(1)
        return AI_IMAGE

    _fake_gemini(monkeypatch, {primary: slow, backup: slow})
    _fake_compose(monkeypatch)

    item = client.post("/generate-image", json=_body(("4:5",)), headers=HEADERS).json()[
        "images"
    ][0]

    assert item["model_used"] == "default-background"


def test_endpoint_answers_within_deadline(client, monkeypatch):
    # The deadline leaves no room for Gemini after the compositing budget,
    # so the chain goes straight to the default background.
    monkeypatch.setenv("IMAGE_DEADLINE_SECONDS", "0.5")
    get_settings.cache_clear()
    calls = _fake_gemini(monkeypatch)
    _fake_compose(monkeypatch)

    started = time.monotonic()
    response = client.post("/generate-image", json=_body(), headers=HEADERS)

    assert time.monotonic() - started < 2
    assert calls == []
    assert {i["model_used"] for i in response.json()["images"]} == {
        "default-background"
    }


def test_endpoint_retries_compositing_on_default_background(client, monkeypatch):
    _fake_gemini(monkeypatch)
    compose_calls = _fake_compose(
        monkeypatch, fail=lambda background, ratio: background == AI_IMAGE
    )

    item = client.post("/generate-image", json=_body(("4:5",)), headers=HEADERS).json()[
        "images"
    ][0]

    assert item["status"] == "success"
    assert item["model_used"] == "default-background"
    assert item["fallback_used"] is True
    assert [c["background"] == AI_IMAGE for c in compose_calls] == [True, False]


def test_endpoint_rejects_oversized_image(client, monkeypatch):
    _fake_gemini(monkeypatch)
    _fake_compose(monkeypatch, size=MAX_IMAGE_BYTES + 1)

    item = client.post("/generate-image", json=_body(("4:5",)), headers=HEADERS).json()[
        "images"
    ][0]

    assert item["model_used"] == "default-background"


def test_endpoint_reports_one_failed_ratio_with_200(client, monkeypatch):
    _fake_gemini(monkeypatch)
    _fake_compose(
        monkeypatch, fail=lambda background, ratio: ratio is ImageRatio.STORY_9_16
    )

    response = client.post("/generate-image", json=_body(), headers=HEADERS)

    assert response.status_code == status.HTTP_200_OK
    ok, failed = response.json()["images"]
    assert ok["ratio"] == "4:5" and ok["status"] == "success"
    assert failed == {
        "ratio": "9:16",
        "status": "failed",
        "mime_type": None,
        "width": None,
        "height": None,
        "image_base64": None,
        "model_used": None,
        "fallback_used": True,
        "error": {
            "code": "IMAGE_PIPELINE_FAILED",
            "message": "Image could not be composited",
        },
    }


def test_endpoint_returns_500_when_every_ratio_fails(client, monkeypatch):
    _fake_gemini(monkeypatch)
    _fake_compose(monkeypatch, fail=lambda background, ratio: True)

    response = client.post("/generate-image", json=_body(), headers=HEADERS)

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"


def test_endpoint_fails_ratio_when_no_background_is_available(
    client, monkeypatch, tmp_path
):
    primary, backup = _models()
    _fake_gemini(monkeypatch, {primary: ProviderError("x"), backup: ProviderError("y")})
    _fake_compose(monkeypatch)
    monkeypatch.setattr(svc, "BACKGROUNDS_DIR", tmp_path)

    response = client.post("/generate-image", json=_body(), headers=HEADERS)

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR


def test_endpoint_regenerate_adds_variation_to_prompt(client, monkeypatch):
    calls = _fake_gemini(monkeypatch)
    _fake_compose(monkeypatch)

    body = {**_body(("4:5",)), "is_regenerate": True}
    client.post("/generate-image", json=body, headers=HEADERS)

    assert "new version of an earlier image" in calls[0]["prompt"]


@pytest.mark.parametrize(
    "ratios", [[], ["4:5", "4:5"], ["1:1"]], ids=["empty", "duplicate", "unknown"]
)
def test_endpoint_rejects_invalid_ratios(client, ratios):
    response = client.post("/generate-image", json=_body(ratios), headers=HEADERS)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_endpoint_requires_api_key(client):
    response = client.post("/generate-image", json=_body())

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
