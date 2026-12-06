# javara-events-slm: Ollama serving one small instruct model on Cloud Run (CPU).
# The model is pulled at build time and baked into the image, so a cold start
# never downloads it. Build context is this folder only:
#   docker build -t javara-events-slm slm
ARG OLLAMA_VERSION=0.32.5
FROM ollama/ollama:${OLLAMA_VERSION}

# Must match SLM_MODEL in the javara-events-ai service.
ARG SLM_MODEL=gemma4:e2b

# - Port 8080: where Cloud Run sends traffic.
# - KEEP_ALIVE -1: keep the model in memory for the life of the instance;
#   loading it is the slow part of a cold start.
# - One model, one generation at a time: on CPU, parallel requests only slow
#   each other down. Extra requests wait in Ollama's queue; /chat falls back
#   to Gemini if the wait exceeds its SLM timeout.
ENV SLM_MODEL=${SLM_MODEL} \
    OLLAMA_HOST=0.0.0.0:8080 \
    OLLAMA_MODELS=/models \
    OLLAMA_KEEP_ALIVE=-1 \
    OLLAMA_MAX_LOADED_MODELS=1 \
    OLLAMA_NUM_PARALLEL=1

RUN ollama serve >/dev/null 2>&1 & \
    until ollama list >/dev/null 2>&1; do sleep 1; done && \
    ollama pull "${SLM_MODEL}" && \
    ollama list

ENTRYPOINT ["ollama", "serve"]
