from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.router import protected_router, public_router
from app.core.config import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_VERSION,
    get_settings,
)
from app.core.errors import (
    http_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.logging import setup_logging
from app.core.middleware import add_request_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Mock mode (6.1.1): no real model is loaded yet. 6.4.1 loads the
    # intent/sentiment models and flips these flags; 8.3.1 the RAG index.
    app.state.models_loaded = {"intent": False, "sentiment": False, "rag_index": False}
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

    # Standard error envelope (API contract §1.3 / §5.2).
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    add_request_logging(app)
    app.include_router(public_router)
    app.include_router(protected_router)

    return app


app = create_app()
