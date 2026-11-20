from fastapi import APIRouter

from app.api.routes import chat, generate, health, intent, sentiment

public_router = APIRouter()
public_router.include_router(health.router)

# TODO: change to APIRouter(dependencies=[Depends(verify_api_key)])
protected_router = APIRouter()
protected_router.include_router(intent.router)
protected_router.include_router(sentiment.router)
protected_router.include_router(generate.router)
protected_router.include_router(chat.router)
