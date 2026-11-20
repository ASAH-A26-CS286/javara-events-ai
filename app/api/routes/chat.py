from fastapi import APIRouter, HTTPException, status

router = APIRouter(tags=["chat"])


@router.post("/chat", summary="")
async def generate_caption():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Not implemented yet")
