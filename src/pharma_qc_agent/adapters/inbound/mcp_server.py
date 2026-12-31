import sqlite3

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("anmat-qc-qa-mcp")

@mcp.tool()
def consultar_droga_por_sa(sa: str, db_path: str = "data/relevamiento.db") -> list[dict]:
    """Consulta estado, stock y vencimientos de una droga por Solicitud de Analisis (SA)."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            'SELECT "CÓDIGOETIQUETA", "SA", "PRODUCTO", "LOTE", "ESTADO_NORM", "STOCK_ACTUAL", "FECHA VENCIMIENTO LOTE" '
            'FROM relevamiento_drogas WHERE "SA" = ? LIMIT 10',
            (sa,),
        ).fetchall()
    return [dict(r) for r in rows]

if __name__ == "__main__":
    mcp.run()
