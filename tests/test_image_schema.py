"""/generate-image request/response schemas."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.generate import (
    DEFAULT_BACKGROUND_MODEL,
    IMAGE_SIZES,
    GenerateImageRequest,
    GenerateImageResponse,
    ImageRatio,
    ImageResult,
    ImageStatus,
)

LAYOUT_SPEC = Path(__file__).resolve().parents[1] / "app/prompts/layout_spec_v2.json"

EVENT = {
    "id": "evt_001",
    "title": "Workshop Fermentasi Pangan Nusantara",
    "theme": "Kuliner & Fermentasi",
    "scheduled_at": "2026-12-05T03:00:00Z",
    "location_type": "javara_store_kemang",
    "location_name": "Javara Store Kemang, Jakarta Selatan",
    "collaborator": "Chef Budi & Komunitas Pangan Lokal",
}


def test_image_sizes_match_layout_spec():
    canvases = json.loads(LAYOUT_SPEC.read_text())["canvases"]
    for ratio, (width, height) in IMAGE_SIZES.items():
        assert (canvases[ratio.value]["width"], canvases[ratio.value]["height"]) == (
            width,
            height,
        )


def test_request_accepts_contract_example():
    request = GenerateImageRequest.model_validate(
        {"event": EVENT, "ratios": ["4:5", "9:16"], "is_regenerate": False}
    )
    assert request.ratios == [ImageRatio.PORTRAIT_4_5, ImageRatio.STORY_9_16]


def test_request_keeps_ratio_order_and_allows_single_ratio():
    assert GenerateImageRequest(event=EVENT, ratios=["9:16", "4:5"]).ratios == [
        ImageRatio.STORY_9_16,
        ImageRatio.PORTRAIT_4_5,
    ]
    assert GenerateImageRequest(event=EVENT, ratios=["9:16"]).is_regenerate is False


@pytest.mark.parametrize(
    "ratios",
    [[], ["4:5", "4:5"], ["1:1"], None],
    ids=["empty", "duplicate", "unknown", "missing"],
)
def test_request_rejects_invalid_ratios(ratios):
    body = {"event": EVENT}
    if ratios is not None:
        body["ratios"] = ratios
    with pytest.raises(ValidationError):
        GenerateImageRequest.model_validate(body)


def test_success_result_fills_contract_fields():
    result = ImageResult.success(
        ImageRatio.STORY_9_16, "aGVsbG8=", DEFAULT_BACKGROUND_MODEL, True
    )
    assert result.model_dump(mode="json") == {
        "ratio": "9:16",
        "status": "success",
        "mime_type": "image/png",
        "width": 1080,
        "height": 1920,
        "image_base64": "aGVsbG8=",
        "model_used": "default-background",
        "fallback_used": True,
        "error": None,
    }


def test_failed_result_nulls_image_fields():
    result = ImageResult.failed(ImageRatio.PORTRAIT_4_5, "all steps failed")
    assert result.model_dump(mode="json") == {
        "ratio": "4:5",
        "status": "failed",
        "mime_type": None,
        "width": None,
        "height": None,
        "image_base64": None,
        "model_used": None,
        "fallback_used": True,
        "error": {"code": "IMAGE_PIPELINE_FAILED", "message": "all steps failed"},
    }


def test_success_rejects_wrong_dimensions():
    with pytest.raises(ValidationError, match="4:5 must be"):
        ImageResult(
            ratio="4:5",
            status=ImageStatus.SUCCESS,
            mime_type="image/png",
            width=928,
            height=1152,
            image_base64="aGVsbG8=",
            model_used="gemini-3.1-flash-image",
            fallback_used=False,
            error=None,
        )


def test_failed_rejects_image_data():
    with pytest.raises(ValidationError):
        ImageResult(
            ratio="4:5",
            status=ImageStatus.FAILED,
            mime_type=None,
            width=None,
            height=None,
            image_base64="aGVsbG8=",
            model_used=None,
            fallback_used=True,
            error={"message": "x"},
        )


def test_response_defaults_disclaimer_and_needs_an_image():
    response = GenerateImageResponse(
        images=[ImageResult.failed(ImageRatio.PORTRAIT_4_5, "x")], latency_ms=10
    )
    assert response.disclaimer == "Draft AI — wajib ditinjau"
    with pytest.raises(ValidationError):
        GenerateImageResponse(images=[], latency_ms=10)
