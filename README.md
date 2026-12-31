# ANMAT QC/QA Agent (`anmat-qc-qa-agent`)

Asistente para personal de Control de Calidad (QC) y Garantía de Calidad (QA) farmacéutica basado en **arquitectura hexagonal**, **RAG híbrido con citas** (ANMAT Anexo 1), consulta de relevamiento de drogas en **SQLite**, **LangGraph** con guardrails y **HITL**, servidor **MCP (`FastMCP`)** y API **FastAPI**.

## Arquitectura hexagonal

- `src/pharma_qc_agent/domain/`: entidades, estados y excepciones en Python puro (sin dependencias de frameworks).
- `src/pharma_qc_agent/application/ports/`: contratos (`RepositoryPort`, `RetrieverPort`).
- `src/pharma_qc_agent/application/agent/`: guardrails (anti-*prompt injection* + enmascarado PII), grafo LangGraph con checkpointing SQLite y pausa HITL antes de escrituras.
- `src/pharma_qc_agent/adapters/outbound/`: repositorios SQLite y RAG híbrido (BM25 + fusión RRF con metadatos de página).
- `src/pharma_qc_agent/adapters/inbound/`: API REST (`FastAPI`) y servidor `FastMCP`.

## Preparación de datos (fuera de Git)

Los archivos sensibles, bases `.db` e índices generados se excluyen vía `.gitignore`:

1. Copiar `RELEVAMIENTO DROGAS.xlsx` a `data/RELEVAMIENTO DROGAS.xlsx` y ejecutar `python scripts/ingestar_sqlite.py`.
2. Copiar el PDF normativo a `data/documentos/anexo_6892007_1.pdf` y ejecutar `python scripts/indexar_rag.py`.
3. Copiar `.env.example` a `.env` si se desea configurar variables de entorno.

## Ejecución y verificación

```bash
# Lint
ruff check src tests scripts

# Tests unitarios, integración y evaluación de Golden Set
PYTHONPATH=src pytest tests/ -v

# Evaluación con trazas JSONL
PYTHONPATH=src python3 scripts/evaluar_golden_set.py --traces-out data/traces/eval_traces.jsonl
