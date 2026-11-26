from fastapi import APIRouter, HTTPException, status

from app.schemas.generate import (
    GenerateCaptionRequest,
    GenerateCaptionResponse,
    GenerateImageRequest,
    GenerateImageResponse,
    ImageStatus,
)
from app.services import caption, image

router = APIRouter(tags=["generate"])


@router.post(
    "/generate-caption",
    summary="Generate a promotional caption for an event",
    description=(
        "Draft Instagram caption in Indonesian. Chain: Gemini -> event-data template. "
        "Provider errors, quota, and timeouts fall back to the template with HTTP 200 "
        '(`fallback_used: true`, `model_used: "template"`). Event times are written '
        "in WIB."
    ),
    response_model=GenerateCaptionResponse,
)
async def generate_caption(request: GenerateCaptionRequest) -> GenerateCaptionResponse:
    return await caption.generate_caption(request)


@router.post(
    "/generate-image",
    summary="Generate promotional images (4:5 and 9:16)",
    description=(
        "Draft posters as base64 PNG, one per ratio, in `ratios` order. Chain per "
        "ratio: Gemini -> Gemini backup -> default background, then event text "
        "(WIB) is composited on top. HTTP 200 while at least one ratio succeeds "
        '(others `status: "failed"`); 500 if all fail.'
    ),
    response_model=GenerateImageResponse,
)
async def generate_image(request: GenerateImageRequest) -> GenerateImageResponse:
    response = await image.generate_images(request)
    if all(img.status is ImageStatus.FAILED for img in response.images):
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "Image generation failed for every requested ratio",
        )
    return response
