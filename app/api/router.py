from fastapi import APIRouter, Depends

from app.api.routes import chat, generate, health, intent, sentiment
from app.core.security import verify_api_key
from app.schemas.common import error_responses

public_router = APIRouter()
public_router.include_router(health.router)

protected_router = APIRouter(
    dependencies=[Depends(verify_api_key)],
    responses=error_responses(401, 422, 500),
)
protected_router.include_router(intent.router)
protected_router.include_router(sentiment.router)
protected_router.include_router(generate.router)
protected_router.include_router(chat.router)
