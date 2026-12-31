"""Servidor MCP (FastMCP) exponiendo herramientas de lectura QC/QA."""

from mcp.server.fastmcp import FastMCP

from pharma_qc_agent.adapters.outbound.hybrid_rag_adapter import HybridRAGAdapter
from pharma_qc_agent.adapters.outbound.sqlite_repository import SQLiteRepositoryAdapter

mcp = FastMCP("anmat-qc-qa-mcp")
_repo = SQLiteRepositoryAdapter()
_rag = HybridRAGAdapter()


@mcp.tool()
def consultar_droga_por_sa(sa: str) -> list[dict]:
    """Consulta estado, stock y vencimientos por Solicitud de Análisis (SA)."""
    rows = _repo.buscar_por_sa(sa=sa, limit=10)
    return [r.__dict__ for r in rows]


@mcp.tool()
def buscar_normativa_anmat(query: str, k: int = 4) -> list[dict]:
    """Recupera fragmentos del Anexo 1 con cita de documento y página."""
    citas = _rag.buscar_normativa(query=query, k=k)
    return [
        {
            "cita": c.formato_cita(),
            "chunk_id": c.chunk_id,
            "score": c.score,
            "excerpt": c.excerpt,
        }
        for c in citas
    ]


if __name__ == "__main__":
    mcp.run()
