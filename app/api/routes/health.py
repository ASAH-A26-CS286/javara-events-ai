import os

from fastapi import APIRouter, Request

from app.core.config import APP_VERSION
from app.core.dates import utc_now_iso
from app.schemas.health import HealthResponse, ModelsLoaded

router = APIRouter(tags=["health"])

_NOT_LOADED = {"intent": False, "sentiment": False, "rag_index": False}


@router.get(
    "/health",
    summary="Liveness check and loaded models",
    description=(
        "No API key needed. `status` is `ok` while the process is up; "
        "`models_loaded` shows which models finished loading at startup; "
        "`commit` shows which git commit is deployed."
    ),
    response_model=HealthResponse,
    response_description="Service is up; `models_loaded` shows which models are ready.",
)
def health(request: Request):
    loaded = getattr(request.app.state, "models_loaded", _NOT_LOADED)
    return HealthResponse(
        status="ok",
        service="javara-events-ai",
        models_loaded=ModelsLoaded(**loaded),
        timestamp=utc_now_iso(),
        version=APP_VERSION,
        revision=os.getenv("K_REVISION", "local"),
        commit=os.getenv("GIT_SHA", "local"),
    )
