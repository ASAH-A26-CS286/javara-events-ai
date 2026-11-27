from pydantic import BaseModel


class ModelsLoaded(BaseModel):
    intent: bool
    sentiment: bool
    rag_index: bool


class HealthResponse(BaseModel):
    """GET /health.

    version/revision are extra fields kept for the existing health tests
    and Cloud Run debugging; they are not part of the contract shape.
    """

    status: str
    service: str
    models_loaded: ModelsLoaded
    timestamp: str
    version: str
    revision: str
