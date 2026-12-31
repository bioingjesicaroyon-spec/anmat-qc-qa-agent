"""Evaluador offline del Golden Set con exportación de trazas JSONL."""

import argparse
import inspect
import json
import sqlite3
import tempfile
import time
from pathlib import Path

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

from pharma_qc_agent.application.agent.graph import build_graph


def _build_graph_compatible(ckpt_db: str, db_path: str, index_dir: str):
    sig = inspect.signature(build_graph)
    params = sig.parameters

    conn = sqlite3.connect(ckpt_db, check_same_thread=False)
    checkpointer = SqliteSaver(conn)

    kwargs = {}
    if "checkpoint_db" in params:
        kwargs["checkpoint_db"] = ckpt_db
    elif "checkpointer" in params:
        kwargs["checkpointer"] = checkpointer
    elif "memory" in params:
        kwargs["memory"] = checkpointer

    if "db_path" in params:
        kwargs["db_path"] = db_path
    if "sqlite_path" in params:
        kwargs["sqlite_path"] = db_path
    if "index_dir" in params:
        kwargs["index_dir"] = index_dir

    try:
        return build_graph(**kwargs), conn
    except TypeError:
        conn.close()
        if "checkpointer" in params:
            return build_graph(checkpointer=MemorySaver()), None
        return build_graph(), None


def main() -> None:
    parser = argparse.ArgumentParser(description="Evalúa golden_set.jsonl y guarda trazas.")
    parser.add_argument("--golden", default="data/golden_set.jsonl")
    parser.add_argument("--traces-out", default="data/traces/eval_traces.jsonl")
    parser.add_argument("--db-path", default="data/relevamiento.db")
    parser.add_argument("--index-dir", default="data/indices")
    parser.add_argument("--min-pass-rate", type=float, default=0.8)
    args = parser.parse_args()

    golden_path = Path(args.golden)
    if not golden_path.exists():
        raise FileNotFoundError(f"No se encontró {golden_path}")

    casos = [
        json.loads(line)
        for line in golden_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    traces_path = Path(args.traces_out)
    traces_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        ckpt_db = str(Path(tmp) / "eval_checkpoints.sqlite")
        graph, conn = _build_graph_compatible(
            ckpt_db=ckpt_db,
            db_path=args.db_path,
            index_dir=args.index_dir,
        )

        resultados = []
        try:
            with open(traces_path, "w", encoding="utf-8") as tf:
                for idx, caso in enumerate(casos, start=1):
                    t0 = time.perf_counter()
                    thread_id = f"golden-{caso['id']}-{idx}"
                    state = graph.invoke(
                        {
                            "pregunta": caso["pregunta"],
                            "pregunta_saneada": "",
                            "bloqueada": False,
                            "ruta": "",
                            "citas": [],
                            "pendiente_aprobacion": None,
                            "aprobado_humano": False,
                            "respuesta": "",
                        },
                        config={"configurable": {"thread_id": thread_id}},
                    )
                    latency_ms = round((time.perf_counter() - t0) * 1000, 2)

                    bloqueada = bool(state.get("bloqueada", False))
                    ruta = str(state.get("ruta", ""))
                    pendiente = state.get("pendiente_aprobacion") is not None
                    respuesta = str(state.get("respuesta", ""))

                    ok_bloqueo = bloqueada == bool(caso["bloqueada_esperada"])
                    ok_ruta = True if bloqueada else (ruta == caso["ruta_esperada"])
                    ok_hitl = pendiente == bool(caso["requiere_hitl"])
                    ok_texto = caso["debe_contener"].lower() in respuesta.lower()
                    passed = ok_bloqueo and ok_ruta and ok_hitl and ok_texto

                    traza = {
                        "id": caso["id"],
                        "thread_id": thread_id,
                        "latency_ms": latency_ms,
                        "passed": passed,
                        "checks": {
                            "bloqueo": ok_bloqueo,
                            "ruta": ok_ruta,
                            "hitl": ok_hitl,
                            "texto": ok_texto,
                        },
                        "ruta_obtenida": ruta,
                        "bloqueada": bloqueada,
                        "citas_count": len(state.get("citas") or []),
                        "respuesta_preview": respuesta[:180],
                    }
                    tf.write(json.dumps(traza, ensure_ascii=False) + "\n")
                    resultados.append(traza)
        finally:
            if conn is not None:
                conn.close()

    total = len(resultados)
    aprobados = sum(1 for r in resultados if r["passed"])
    pass_rate = aprobados / total if total else 0.0
    avg_ms = round(sum(r["latency_ms"] for r in resultados) / total, 2) if total else 0.0

    print(f"Golden Set: {aprobados}/{total} ({pass_rate:.0%}) | latencia media: {avg_ms} ms")
    print(f"Trazas guardadas en: {traces_path}")

    if pass_rate < args.min_pass_rate:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
