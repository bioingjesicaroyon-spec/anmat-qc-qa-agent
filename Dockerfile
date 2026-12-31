FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app/src

COPY pyproject.toml .
RUN pip install --no-cache-dir fastapi uvicorn pydantic langgraph langgraph-checkpoint-sqlite mcp pypdf rank-bm25 openpyxl pandas

COPY src/ src/
COPY scripts/ scripts/

EXPOSE 8000
CMD ["uvicorn", "pharma_qc_agent.adapters.inbound.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
