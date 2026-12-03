# Root-level Dockerfile — builds the backend (primary service).
# Worker and Frontend have separate Dockerfiles in docker/.
# See docker-compose.yml for the full multi-service stack.

# ---- Stage 1: Build dependencies ----
FROM python:3.12-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download spaCy model for Presidio (never at runtime)
RUN python -m spacy download en_core_web_sm

# Pre-download ONNX model (all-MiniLM-L6-v2, ~90MB)
RUN pip install --no-cache-dir huggingface_hub && \
    python -c "\
from huggingface_hub import hf_hub_download; \
import os, shutil; \
os.makedirs('/models/onnx', exist_ok=True); \
hf_hub_download('sentence-transformers/all-MiniLM-L6-v2', 'onnx/model.onnx', local_dir='/models/onnx_raw'); \
hf_hub_download('sentence-transformers/all-MiniLM-L6-v2', 'tokenizer.json', local_dir='/models/onnx_raw'); \
shutil.copy('/models/onnx_raw/onnx/model.onnx', '/models/onnx/model.onnx'); \
shutil.copy('/models/onnx_raw/tokenizer.json', '/models/onnx/tokenizer.json'); \
" && pip uninstall -y huggingface_hub

# ---- Stage 2: Runtime (slim — no build tools) ----
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY --from=builder /models/onnx /app/models/onnx

COPY backend/ .
COPY scripts/ ./scripts/

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
