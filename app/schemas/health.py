from pydantic import BaseModel, ConfigDict, Field


class ModelsLoaded(BaseModel):
    """Which models finished loading at startup."""

    intent: bool = Field(
        ..., description="Trained intent model; false if it failed to load."
    )
    sentiment: bool = Field(
        ..., description="Trained sentiment model; false if it failed to load."
    )
    rag_index: bool = Field(..., description="ChromaDB index for info_javara answers.")


class HealthResponse(BaseModel):
    status: str = Field(..., description="'ok' while the service is up.")
    service: str = Field(..., description="Always 'javara-events-ai'.")
    models_loaded: ModelsLoaded = Field(
        ..., description="Which models finished loading at startup."
    )
    timestamp: str = Field(..., description="Server time, ISO 8601 UTC.")
    version: str = Field(..., description="Service version.")
    revision: str = Field(
        ..., description="Cloud Run revision serving the request; 'local' elsewhere."
    )
    commit: str = Field(
        ...,
        description=(
            "Short git commit of the deployed code, set by deploy.sh (GIT_SHA); "
            "'local' when not deployed with it."
        ),
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "ok",
                    "service": "javara-events-ai",
                    "models_loaded": {
                        "intent": False,
                        "sentiment": False,
                        "rag_index": True,
                    },
                    "timestamp": "2026-12-01T03:00:00Z",
                    "version": "0.1.0",
                    "revision": "javara-events-ai-00012-abc",
                    "commit": "8c81580",
                }
            ]
        }
    )
