# Secure Knowledge Assistant — Phase 6 (assessment deliverable: docker compose up)
FROM python:3.11-slim-bookworm

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    SKA_USE_FAKE_LLM=true \
    SKA_CORPUS_DIR=/app/data/corpus \
    SKA_INDEX_DIR=/app/data/index \
    SKA_AUDIT_LOG_PATH=/app/data/logs/audit.jsonl

COPY pyproject.toml README.md ./
COPY src ./src
COPY data/corpus ./data/corpus

RUN pip install --no-cache-dir . \
    && ska-index --fake-embeddings \
    && mkdir -p data/logs

EXPOSE 6565

CMD ["ska-api", "--host", "0.0.0.0", "--port", "6565"]