from fastapi import APIRouter, HTTPException, status

router = APIRouter(tags=["generate"])


@router.post("/generate-caption", summary="Generate a promotional caption for an event")
async def generate_caption():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet")


@router.post("/generate-image", summary="Generate promotional images (4:5 and 9:16)")
async def generate_image():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet")
