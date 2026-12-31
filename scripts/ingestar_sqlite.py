import sqlite3
from pathlib import Path

import pandas as pd

MAPA_ESTADO = {
    "C": "CUARENTENA",
    "CUARENTENA MUEST.": "CUARENTENA MUESTREADO",
}

def main(xlsx_path: str = "data/RELEVAMIENTO DROGAS.xlsx", db_path: str = "data/relevamiento.db"):
    df = pd.read_excel(xlsx_path, sheet_name="Hoja1")
    df.columns = [str(c).strip() for c in df.columns]
    df["ESTADO_NORM"] = (
        df["ESTADO_SOLICITUD_ANALISIS"]
        .astype(str).str.strip().str.upper().replace(MAPA_ESTADO)
    )
    for col in ["FECHA VENCIMIENTO SA", "FECHA VENCIMIENTO LOTE"]:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.strftime("%Y-%m-%d")

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        df.to_sql("relevamiento_drogas", conn, if_exists="replace", index=False)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS solicitudes_analisis_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_etiqueta TEXT NOT NULL,
                sa_nueva TEXT NOT NULL,
                motivo TEXT NOT NULL,
                aprobado_por TEXT NOT NULL,
                creado_en TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
    print(f"OK: {len(df)} filas cargadas en {db_path}")

if __name__ == "__main__":
    main()
