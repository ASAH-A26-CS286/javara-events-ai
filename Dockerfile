FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.8 /uv /usr/local/bin/uv

RUN useradd --create-home --uid 1000 app

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# App files belong to the runtime user: ChromaDB opens rag/chroma read-write.
COPY --chown=app:app . .
ENV PATH="/app/.venv/bin:$PATH"

USER app

CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}
