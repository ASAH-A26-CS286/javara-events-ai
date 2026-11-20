import os

from fastapi import APIRouter

from app.core.config import APP_VERSION

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    return {
        "status": "ok",
        "version": APP_VERSION,
        "revision": os.getenv("K_REVISION", "local"),
    }
