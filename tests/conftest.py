import os

os.environ["INTERNAL_API_KEY"] = "test-internal-key"  # pragma: allowlist secret
os.environ["GEMINI_API_KEY"] = "test-gemini-key"  # pragma: allowlist secret
os.environ["ENVIRONMENT"] = "local"
# Keep tests independent of a locally built index in rag/chroma.
os.environ["CHROMA_DIR"] = "/nonexistent/rag-index"

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


@pytest.fixture
def client():
    get_settings.cache_clear()
    # `with` run lifespan (startup/shutdown), mock real server
    with TestClient(create_app()) as c:
        yield c
    get_settings.cache_clear()
