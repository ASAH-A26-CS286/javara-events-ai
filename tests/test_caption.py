"""/generate-caption: prompt input, output checks, template, and fallback (S12)."""

import asyncio
import json

import pytest
from fastapi import status

from app.core.config import get_settings
from app.providers import gemini
from app.providers.gemini import ProviderError
from app.schemas.generate import MAX_CAPTION_LENGTH, CaptionEvent
from app.services import caption as svc

HEADERS = {"X-API-Key": "test-internal-key"}  # matches tests/conftest.py
GEMINI_MODEL = get_settings().gemini_model

EVENT = {
    "id": "evt_001",
    "title": "Workshop Fermentasi Pangan Nusantara",
    "theme": "Kuliner & Fermentasi",
    "description": "Belajar membuat olahan fermentasi alami dari bahan lokal Indonesia.",
    "scheduled_at": "2026-12-05T03:00:00Z",
    "location_type": "javara_store_kemang",
    "location_name": "Javara Store Kemang, Jakarta Selatan",
    "collaborator": "Chef Budi & Komunitas Pangan Lokal",
    "target_participants": 30,
    "registration_url": "https://javara-events.web.app/events/evt_001",
}

GOOD_BODY = (
    "Penasaran bagaimana bahan lokal diolah jadi pangan fermentasi? 🌿\n\n"
    "Workshop Fermentasi Pangan Nusantara bersama Chef Budi & Komunitas Pangan Lokal "
    "mengajak kamu membuat olahan fermentasi alami dari bahan lokal Indonesia.\n\n"
    "🗓️ Sabtu, 5 Desember 2026\n"
    "⏰ 10.00 WIB\n"
    "📍 Javara Store Kemang, Jakarta Selatan\n"
    "👥 Kuota 30 orang\n\n"
    "📝 Daftar di sini: https://javara-events.web.app/events/evt_001"
)
GOOD_JSON = json.dumps(
    {"caption": GOOD_BODY, "hashtags": ["#FermentasiNusantara", "PanganLokal"]}
)


def _data(**overrides):
    return svc.event_to_prompt_data(CaptionEvent(**{**EVENT, **overrides}))


def _fake_gemini(monkeypatch, behavior):
    """Replace gemini.generate_text; record the prompts it receives."""
    prompts = []

    async def fake(prompt, **kwargs):
        prompts.append(prompt)
        if isinstance(behavior, BaseException):
            raise behavior
        if callable(behavior):
            return await behavior()
        return behavior

    monkeypatch.setattr(gemini, "generate_text", fake)
    return prompts


# ------------------------------------------------------------ prompt input


def test_prompt_data_uses_wib_and_contract_fields():
    data = _data()
    assert data["tanggal"] == "Sabtu, 5 Desember 2026"  # 03:00Z = 10.00 WIB
    assert data["jam_mulai"] == "10.00"
    assert data["lokasi_is_kemang"] is True
    assert data["kuota"] == 30
    assert "biaya" not in data and "jam_selesai" not in data


def test_theme_code_reaches_prompt_and_template_as_its_label():
    data = svc.event_to_prompt_data(
        CaptionEvent(**{**EVENT, "theme": "workshop_tasting"})
    )

    assert data["tema"] == "Workshop & Cicip"
    caption = svc.template_caption(data)
    assert "#WorkshopCicip" in caption
    assert "workshop_tasting" not in caption.casefold()


def test_prompt_data_crosses_midnight_in_wib():
    data = _data(scheduled_at="2026-12-05T18:30:00Z")
    assert data["tanggal"] == "Minggu, 6 Desember 2026"
    assert data["jam_mulai"] == "01.30"


def test_prompt_contains_event_and_no_placeholders():
    data = _data()
    prompt = svc.build_caption_prompt(data)
    assert EVENT["title"] in prompt
    assert "#JavaraIndonesia" in prompt
    assert "$" not in prompt.replace("${", "")  # every placeholder substituted


def test_regenerate_adds_variation_instruction():
    assert svc.variation_instruction(False, 1) == ""
    second = svc.variation_instruction(True, 2)
    third = svc.variation_instruction(True, 3)
    assert "draft ke-2" in second and second != third


# ---------------------------------------------------------- output checks


def test_finalize_appends_hashtags_and_forces_brand_tag():
    caption = svc.finalize_caption(svc.parse_draft(GOOD_JSON), _data())
    body, tags = caption.rsplit("\n\n", 1)
    assert body == GOOD_BODY
    assert tags == "#FermentasiNusantara #PanganLokal #JavaraIndonesia"


def test_finalize_does_not_repeat_hashtags_already_in_body():
    draft = svc.CaptionDraft(
        caption=GOOD_BODY + "\n\n#JavaraIndonesia", hashtags=["#JavaraIndonesia"]
    )
    caption = svc.finalize_caption(draft, _data())
    assert caption.count("#JavaraIndonesia") == 1


@pytest.mark.parametrize(
    ("needle", "missing_field"),
    [
        ("Sabtu, 5 Desember 2026", "tanggal"),
        ("10.00", "jam_mulai"),
        ("https://javara-events.web.app/events/evt_001", "link_pendaftaran"),
        ("Workshop Fermentasi Pangan Nusantara", "judul"),
    ],
)
def test_finalize_rejects_missing_facts(needle, missing_field):
    draft = svc.CaptionDraft(caption=GOOD_BODY.replace(needle, "..."), hashtags=[])
    with pytest.raises(svc.CaptionRejected, match=missing_field):
        svc.finalize_caption(draft, _data())


def test_finalize_rejects_names_copied_from_fewshot():
    draft = svc.CaptionDraft(
        caption=GOOD_BODY + "\nBersama Chef Laras Pratiwi!", hashtags=[]
    )
    with pytest.raises(svc.CaptionRejected, match="Laras"):
        svc.finalize_caption(draft, _data())


def test_finalize_allows_fewshot_name_that_is_in_the_event():
    data = _data(collaborator="Chef Laras")
    draft = svc.CaptionDraft(caption=GOOD_BODY + "\nBersama Chef Laras", hashtags=[])
    assert "Chef Laras" in svc.finalize_caption(draft, data)


def test_finalize_rejects_too_long_caption():
    draft = svc.CaptionDraft(caption=GOOD_BODY + " x" * 1200, hashtags=[])
    with pytest.raises(svc.CaptionRejected, match="too long"):
        svc.finalize_caption(draft, _data())


def test_parse_rejects_non_json_and_accepts_code_fence():
    with pytest.raises(svc.CaptionRejected):
        svc.parse_draft("Berikut caption-nya: ...")
    assert svc.parse_draft(f"```json\n{GOOD_JSON}\n```").caption == GOOD_BODY


# ---------------------------------------------------------------- template


def test_template_has_every_fact():
    caption = svc.template_caption(_data())
    for fact in (
        EVENT["title"],
        "Sabtu, 5 Desember 2026",
        "10.00 WIB",
        EVENT["location_name"],
        EVENT["collaborator"],
        "Kuota 30 peserta",
        EVENT["registration_url"],
        "#JavaraIndonesia",
    ):
        assert fact in caption
    assert "Mampir juga" not in caption  # event is at Kemang


def test_template_partner_location_without_optional_fields():
    caption = svc.template_caption(
        _data(
            location_type="partner_location",
            location_name="Kopi Teman, Bandung",
            collaborator=None,
            description=None,
            target_participants=None,
            registration_url=None,
        )
    )
    assert "bersama" not in caption
    assert "👥" not in caption
    assert "link bio" in caption
    assert "Mampir juga ke Javara Store Kemang" in caption


def test_template_fits_instagram_limit_at_schema_maximums():
    caption = svc.template_caption(
        _data(
            title="Judul " * 33,
            location_name="Lokasi " * 28,
            collaborator="Kolaborator " * 25,
            description="Deskripsi " * 300,
            registration_url="https://example.com/" + "a" * 470,
            theme="Tema " * 40,
            location_type="partner_location",
        )
    )
    assert len(caption) <= MAX_CAPTION_LENGTH


# ---------------------------------------------------------------- endpoint


def test_endpoint_returns_gemini_caption(client, monkeypatch):
    prompts = _fake_gemini(monkeypatch, GOOD_JSON)
    response = client.post(
        "/generate-caption", json={"event": EVENT, "attempt": 1}, headers=HEADERS
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["caption"].startswith(GOOD_BODY)
    assert body["model_used"] == GEMINI_MODEL
    assert body["fallback_used"] is False
    assert body["disclaimer"] == "Draft AI — wajib ditinjau"
    assert body["latency_ms"] >= 0
    assert len(prompts) == 1


@pytest.mark.parametrize(
    "behavior",
    [
        ProviderError("gemini text error 429"),
        "bukan json",
        json.dumps({"caption": "Caption tanpa fakta event.", "hashtags": []}),
    ],
    ids=["provider-error", "invalid-json", "missing-facts"],
)
def test_endpoint_falls_back_to_template(client, monkeypatch, behavior):
    _fake_gemini(monkeypatch, behavior)
    response = client.post("/generate-caption", json={"event": EVENT}, headers=HEADERS)

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["model_used"] == "template"
    assert body["fallback_used"] is True
    assert EVENT["title"] in body["caption"]


def test_endpoint_falls_back_when_gemini_is_too_slow(client, monkeypatch):
    monkeypatch.setenv("CAPTION_STEP_TIMEOUT_SECONDS", "0.05")
    get_settings.cache_clear()

    async def slow():
        await asyncio.sleep(1)
        return GOOD_JSON

    _fake_gemini(monkeypatch, slow)
    response = client.post("/generate-caption", json={"event": EVENT}, headers=HEADERS)

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["model_used"] == "template"


def test_endpoint_regenerate_changes_prompt(client, monkeypatch):
    prompts = _fake_gemini(monkeypatch, GOOD_JSON)
    client.post(
        "/generate-caption",
        json={"event": EVENT, "is_regenerate": True, "attempt": 3},
        headers=HEADERS,
    )
    assert "draft ke-3" in prompts[0]


@pytest.mark.parametrize(
    ("event_patch", "field"),
    [
        ({"location_type": "mall"}, "event.location_type"),
        ({"title": "   "}, "event.title"),
        ({"scheduled_at": "besok"}, "event.scheduled_at"),
        ({"target_participants": 0}, "event.target_participants"),
    ],
)
def test_endpoint_rejects_invalid_event(client, event_patch, field):
    response = client.post(
        "/generate-caption", json={"event": {**EVENT, **event_patch}}, headers=HEADERS
    )
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["error"]["details"][0]["field"] == field


def test_endpoint_requires_api_key(client):
    response = client.post("/generate-caption", json={"event": EVENT})
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
