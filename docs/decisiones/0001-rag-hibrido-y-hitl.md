# ADR 0001: RAG híbrido (BM25 + Denso) con RRF y HITL obligatorio para escrituras

## Estado
Aceptado

## Contexto
El personal de Control de Calidad (QC) y Garantía de Calidad (QA) farmacéutica consulta normativa técnica (ANMAT Anexo 1) con códigos exactos (ej. "Grado A", "ISO 8", "Anexo 12") y a la vez realiza acciones críticas sobre solicitudes de análisis (SA) en SQLite.

## Decisión
1. **RAG híbrido (BM25 + embeddings densos con fusión RRF, `chunk_size=900`, `overlap=150`, `rrf_k=60`)** devolviendo citas verificables `[documento, p. N]`.
2. **Human-in-the-Loop (HITL) obligatorio** en LangGraph antes de ejecutar cualquier escritura en `solicitudes_analisis_log`.

## Alternativas descartadas
- **Solo búsqueda densa:** pierde precisión en siglas, números de anexo y términos normativos exactos.
- **Escritura directa sin confirmación humana:** inaceptable en entornos GxP/ANMAT por riesgo de integridad de datos.
