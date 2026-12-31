FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    SQLITE_PATH=/app/data/relevamiento.db \
    CHECKPOINT_DB=/app/data/checkpoints.sqlite \
    RAG_INDEX_DIR=/app/data/indices

COPY pyproject.toml .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir fastapi uvicorn pydantic langgraph langgraph-checkpoint-sqlite mcp numpy rank-bm25 pypdf

COPY src/ src/
COPY scripts/ scripts/

RUN mkdir -p /app/data/documentos /app/data/indices

EXPOSE 8000

CMD ["uvicorn", "pharma_qc_agent.adapters.inbound.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
