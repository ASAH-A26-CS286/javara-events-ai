from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import protected_router, public_router
from app.core.config import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_VERSION,
    get_settings,
)
from app.core.logging import setup_logging
from app.core.middleware import add_request_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    # TODO: load model .joblib & Chroma index here, save to app.state
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description=APP_DESCRIPTION,
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
    )

    add_request_logging(app)
    app.include_router(public_router)
    app.include_router(protected_router)

    return app


app = create_app()
