import logging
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
from app.ml import (
    IntentModelLoadError,
    SentimentModelLoadError,
    load_intent_classifier,
    load_sentiment_classifier,
    resolve_intent_model_dir,
    resolve_sentiment_model_dir,
)
from app.providers import slm
from app.services.rag import load_index as load_rag_index

logger = logging.getLogger(__name__)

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
    settings = get_settings()
    try:
        intent_dir = resolve_intent_model_dir(settings)
        intent_classifier = load_intent_classifier(intent_dir)
        logger.info(
            "Loaded intent classifier",
            extra={
                "model_name": intent_classifier.model_name,
                "model_version": intent_classifier.model_version,
                "threshold": intent_classifier.threshold,
                # Bundles are trained outside this service; a different
                # Python than the runtime is not checked, only logged.
                "trained_python": intent_classifier.metadata.get("python_version"),
            },
        )
    except IntentModelLoadError as exc:
        logger.error("Failed to load intent classifier on startup: %s", exc)
        intent_classifier = None
    except Exception:
        # A malformed bundle can raise outside the loader's own checks (e.g.
        # TypeError, UnicodeDecodeError). Keep the service up: only the
        # intent-dependent routes answer 503 MODEL_NOT_READY.
        logger.exception("Unexpected error loading intent classifier on startup")
        intent_classifier = None

    app.state.intent_classifier = intent_classifier

    try:
        sentiment_dir = resolve_sentiment_model_dir(settings.sentiment_model_dir)
        sentiment_classifier = load_sentiment_classifier(sentiment_dir)
        logger.info(
            "Loaded sentiment classifier",
            extra={
                "model_name": sentiment_classifier.model_name,
                "model_version": sentiment_classifier.model_version,
                "trained_python": sentiment_classifier.metadata.get("python_version"),
            },
        )
    except SentimentModelLoadError as exc:
        logger.error("Failed to load sentiment classifier on startup: %s", exc)
        sentiment_classifier = None
    except Exception:
        # Same as intent: a malformed bundle must not take the service down.
        logger.exception("Unexpected error loading sentiment classifier on startup")
        sentiment_classifier = None

    app.state.sentiment_classifier = sentiment_classifier
    app.state.rag_index = load_rag_index(settings)  # None if missing
    slm.log_configuration()
    app.state.models_loaded = {
        "intent": intent_classifier is not None,
        "sentiment": sentiment_classifier is not None,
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
