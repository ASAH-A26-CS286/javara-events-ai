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
from app.providers import slm
from app.services.rag import load_index as load_rag_index

OPENAPI_TAGS = [
    {"name": "health", "description": "Liveness and which models are loaded."},
    {
        "name": "intent",
        "description": "Intent classification of participant messages (5 classes).",
    },
    {
        "name": "sentiment",
        "description": "Sentiment classification of participant feedback.",
    },
    {
        "name": "generate",
        "description": (
            "Promotional content drafts (caption and posters). Every result is an "
            "AI draft that an admin must review before publishing."
        ),
    },
    {
        "name": "chat",
        "description": "Participant chat ('Tanya Javara'), routed by intent.",
    },
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Intent/sentiment still run on mock classifiers, so their flags stay False.
    # TODO: load the trained .joblib models here, save them to app.state,
    # and set their flags to True.
    app.state.rag_index = load_rag_index(get_settings())  # None if missing
    slm.log_configuration()
    app.state.models_loaded = {
        "intent": False,
        "sentiment": False,
        "rag_index": app.state.rag_index is not None,
    }
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(
        title=APP_NAME,
        version=APP_VERSION,
        description=APP_DESCRIPTION,
        lifespan=lifespan,
        openapi_tags=OPENAPI_TAGS,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    # Standard error envelope from the API contract.
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)

    add_request_logging(app)
    app.include_router(public_router)
    app.include_router(protected_router)

    return app


app = create_app()
