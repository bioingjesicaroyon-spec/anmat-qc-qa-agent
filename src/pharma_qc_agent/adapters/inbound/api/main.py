"""Adaptador de entrada REST (FastAPI) para el agente QC/QA ANMAT."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from langgraph.checkpoint.sqlite import SqliteSaver
from pydantic import BaseModel, Field

from pharma_qc_agent.application.agent.graph import build_graph


def _checkpoint_path() -> str:
    return os.getenv("CHECKPOINT_DB", "data/checkpoints.sqlite")


def _sqlite_path() -> str:
    return os.getenv("SQLITE_PATH", "data/relevamiento.db")


def _index_dir() -> str:
    return os.getenv("RAG_INDEX_DIR", "data/indices")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicializamos el guardado persistente de estados (checkpoints)
    # a través de la interfaz de contexto de SqliteSaver
    with SqliteSaver.from_conn_string(_checkpoint_path()) as memory:
        app.state.graph = build_graph(
            db_path=_sqlite_path(),
            index_dir=_index_dir(),
            checkpointer=memory,
        )
        yield


app = FastAPI(
    title="Pharma QC/QA ANMAT Agent API",
    version="0.1.0",
    lifespan=lifespan,
)


class ChatRequest(BaseModel):
    pregunta: str = Field(..., min_length=1, max_length=2000)
    thread_id: str = Field(default="default-thread", min_length=1, max_length=120)
    aprobado_humano: bool = False


class ChatResponse(BaseModel):
    thread_id: str
    bloqueada: bool
    ruta: str
    citas: list[str]
    pendiente_aprobacion: dict | None
    respuesta: str


class HitlApprovalRequest(BaseModel):
    pregunta: str = Field(..., min_length=1, max_length=2000)
    thread_id: str = Field(..., min_length=1, max_length=120)
    aprobado_por: str = Field(default="qa_supervisor", min_length=2, max_length=80)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "anmat-qc-qa-agent"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    graph = getattr(app.state, "graph", None)
    if graph is None:
        # Respaldo en caso de que lifespan no se haya ejecutado (ej. pruebas unitarias aisladas)
        with SqliteSaver.from_conn_string(_checkpoint_path()) as memory:
            graph = build_graph(
                db_path=_sqlite_path(),
                index_dir=_index_dir(),
                checkpointer=memory,
            )
            app.state.graph = graph

    config = {"configurable": {"thread_id": req.thread_id}}
    try:
        state = graph.invoke(
            {
                "pregunta": req.pregunta,
                "pregunta_saneada": "",
                "bloqueada": False,
                "ruta": "",
                "citas": [],
                "pendiente_aprobacion": None,
                "aprobado_humano": req.aprobado_humano,
                "respuesta": "",
            },
            config=config,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error ejecutando grafo: {exc}") from exc

    return ChatResponse(
        thread_id=req.thread_id,
        bloqueada=bool(state.get("bloqueada", False)),
        ruta=str(state.get("ruta", "")),
        citas=list(state.get("citas") or []),
        pendiente_aprobacion=state.get("pendiente_aprobacion"),
        respuesta=str(state.get("respuesta", "")),
    )


@app.post("/hitl/aprobar", response_model=ChatResponse)
def aprobar_hitl(req: HitlApprovalRequest) -> ChatResponse:
    return chat(
        ChatRequest(
            pregunta=req.pregunta,
            thread_id=req.thread_id,
            aprobado_humano=True,
        )
    )
