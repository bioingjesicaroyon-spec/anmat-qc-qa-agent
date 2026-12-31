# ANMAT QC/QA Agent (`anmat-qc-qa-agent`)

> **Enunciado:** Un asistente para Control de Calidad (QC) y Garantía de Calidad (QA) farmacéutica que responde consultas normativas sobre el **Anexo 1 de ANMAT** con citas verificables y consulta/gestiona el **relevamiento de drogas en SQLite** con aprobación humana obligatoria.

## 1. Problema y alcance
- **Usuarios objetivo:** Analistas de QC y supervisores de QA.
- **Casos de uso:** (1) Consulta normativa sobre Grado A/limpieza; (2) Consulta de stock/vencimiento por SA; (3) Registro de solicitud de análisis con HITL.
- **Límites:** No libera lotes automáticamente ni escribe en SQLite sin `aprobado_humano=True`.

## 2. Arquitectura hexagonal
```text
[FastAPI / FastMCP / pytest] --> [Application: LangGraph + Ports] --> [Adapters: SQLite / HybridRAG]
                                           |
                                           v
                                  [Domain: Python puro]
```
| Puerto (`application/ports/`) | Adaptador (`adapters/outbound/`) | Responsabilidad |
| :--- | :--- | :--- |
| `RepositoryPort` | `SQLiteRepositoryAdapter` (`sqlite_repository.py`) | Relevamiento/SA y log HITL |
| `RetrieverPort` | `HybridRAGAdapter` (`hybrid_rag_adapter.py`) | Recuperación BM25/RRF con citas |
| `LLMPort` | Configurable / offline | Contrato LLM si se activa modo generativo |
- **ADR:** `docs/decisiones/0001-rag-hibrido-y-hitl.md`.

## 3. RAG híbrido y citas
- **Corpus:** `anexo_6892007_1.pdf` (>30 páginas, fuera de Git).
- **Parámetros:** `chunk_size=900`, `overlap=150`, `rrf_k=60`, `k=3–4`.
- **Denso vs. híbrido:** Denso capta paráfrasis pero puede diluir códigos como `Grado A` o `ISO 8`; el híbrido combina léxico y semántico (en la corrida actual, el adaptador prioriza BM25/RRF si el índice denso no está cargado en memoria).
- **Cita de ejemplo:** `[anexo_6892007_1.pdf, p. 200]`.
- **Fuera de corpus:** Ante *"¿Cuál es el precio del dólar hoy en Córdoba?"*, el sistema no debe inventar cotización; hoy cae en `normativa` y conviene sumar una regla explícita de abstención.

## 4. Herramientas, grafo LangGraph y MCP
| Herramienta | Qué hace | Entrada | Salida | Guardrails / Errores |
| :--- | :--- | :--- | :--- | :--- |
| `consultar_droga_por_sa` | Consulta relevamiento por SA | `sa: str` | Registros SA/stock/vto. | Lista vacía si no existe |
| `buscar_normativa_anmat` | Busca Anexo 1 | `query: str`, `k: int` | Citas con página | Lista vacía sin índice |
| `registrar_solicitud_analisis` | Log HITL | `SolicitudAnalisisPropuesta` | `id` o pausa HITL | Bloqueada sin aprobación |
- **Grafo:** `guardrail` -> (`fin` | `router`) -> (`deposito` | `normativa` | `hitl`) -> `END`, con checkpointing SQLite.
- **Traza de ejemplo:** `guardrail` (ok) -> `router` (`hitl_escritura`) -> `hitl` (`ESPERANDO_CONFIRMACION` hasta aprobar).

## 5. Calidad, trazas y seguridad
- **Golden Set:** 10 casos (`10/10` en referencia; reportar recuperación/citas y ruteo por separado).
- **Seguridad:** *prompt injection* bloqueado (`bloqueada=True`) y PII enmascarado (`[EMAIL_MASKED]`, `[CUIT_MASKED]`).
- **Trazas, costos y mejoras:** ~65 ms offline, $0 sin LLM externo; mejoras: usar `dense_embeddings.npy` en `buscar_normativa`, abstención *out-of-scope* y limpiar archivos sucios antes de commit.

## 6. Ejecución y verificación
```bash
ruff check src tests scripts
PYTHONPATH=src pytest tests/ -v
PYTHONPATH=src python3 scripts/evaluar_golden_set.py --traces-out data/traces/eval_traces.jsonl
docker compose up --build -d && curl http://localhost:8000/health
```
