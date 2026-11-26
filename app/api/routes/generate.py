from fastapi import APIRouter, HTTPException, status

from app.schemas.generate import GenerateCaptionRequest, GenerateCaptionResponse
from app.services import caption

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


@router.post("/generate-image", summary="Generate promotional images (4:5 and 9:16)")
async def generate_image():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet")
