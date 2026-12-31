"""Adaptador SQLite para RepositoryPort."""

import sqlite3
from pathlib import Path

from pharma_qc_agent.domain.models import (
    RegistroDroga,
    SolicitudAnalisisPropuesta,
    normalizar_estado,
)


class SQLiteRepositoryAdapter:
    def __init__(self, db_path: str = "data/relevamiento.db") -> None:
        self.db_path = Path(db_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _row_to_registro(self, row: sqlite3.Row) -> RegistroDroga:
        keys = set(row.keys())
        estado_raw = row["ESTADO_NORM"] if "ESTADO_NORM" in keys else ""
        stock_raw = row["STOCK_ACTUAL"] if "STOCK_ACTUAL" in keys else 0.0
        try:
            stock_val = float(stock_raw or 0.0)
        except (TypeError, ValueError):
            stock_val = 0.0

        return RegistroDroga(
            codigo_etiqueta=str(row["CÓDIGOETIQUETA"] if "CÓDIGOETIQUETA" in keys else ""),
            sa=str(row["SA"] if "SA" in keys else ""),
            producto=str(row["PRODUCTO"] if "PRODUCTO" in keys else ""),
            lote=str(row["LOTE"]) if "LOTE" in keys and row["LOTE"] is not None else None,
            estado=normalizar_estado(str(estado_raw)),
            stock_actual=stock_val,
            fecha_vencimiento_lote=(
                str(row["FECHA VENCIMIENTO LOTE"])
                if "FECHA VENCIMIENTO LOTE" in keys and row["FECHA VENCIMIENTO LOTE"] is not None
                else None
            ),
            fecha_vencimiento_sa=(
                str(row["FECHA VENCIMIENTO SA"])
                if "FECHA VENCIMIENTO SA" in keys and row["FECHA VENCIMIENTO SA"] is not None
                else None
            ),
            proveedor=str(row["PROVEEDOR"] if "PROVEEDOR" in keys and row["PROVEEDOR"] else ""),
        )

    def buscar_por_sa(self, sa: str, limit: int = 10) -> list[RegistroDroga]:
        if not self.db_path.exists():
            return []
        with self._connect() as conn:
            rows = conn.execute(
                (
                    'SELECT * FROM relevamiento_drogas '
                    'WHERE UPPER(TRIM(CAST("SA" AS TEXT))) = ? LIMIT ?'
                ),
                (sa.strip().upper(), limit),
            ).fetchall()
        return [self._row_to_registro(r) for r in rows]

    def buscar_droga(self, query: str, limit: int = 10) -> list[RegistroDroga]:
        if not self.db_path.exists():
            return []
        patron = f"%{query.strip()}%"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM relevamiento_drogas
                WHERE UPPER(CAST("PRODUCTO" AS TEXT)) LIKE UPPER(?)
                   OR UPPER(CAST("SA" AS TEXT)) LIKE UPPER(?)
                   OR UPPER(CAST("CÓDIGOETIQUETA" AS TEXT)) LIKE UPPER(?)
                LIMIT ?
                """,
                (patron, patron, patron, limit),
            ).fetchall()
        return [self._row_to_registro(r) for r in rows]

    def obtener_estado_sa(self, sa: str) -> RegistroDroga | None:
        matches = self.buscar_por_sa(sa, limit=1)
        return matches[0] if matches else None

    def registrar_solicitud_analisis(
        self,
        propuesta: SolicitudAnalisisPropuesta,
        aprobado_por: str,
    ) -> int:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS solicitudes_analisis_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo_etiqueta TEXT NOT NULL,
                    sa_nueva TEXT NOT NULL,
                    motivo TEXT NOT NULL,
                    aprobado_por TEXT NOT NULL,
                    creado_en TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cur = conn.execute(
                """
                INSERT INTO solicitudes_analisis_log
                    (codigo_etiqueta, sa_nueva, motivo, aprobado_por)
                VALUES (?, ?, ?, ?)
                """,
                (
                    propuesta.codigo_etiqueta,
                    propuesta.sa_nueva,
                    propuesta.motivo,
                    aprobado_por,
                ),
            )
            conn.commit()
            return int(cur.lastrowid)
