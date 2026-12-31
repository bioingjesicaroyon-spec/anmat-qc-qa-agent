from fastapi import FastAPI
from pydantic import BaseModel, Field

from pharma_qc_agent.application.agent.graph import build_graph

app = FastAPI(title="Pharma QC/QA ANMAT Agent API")
_graph = None

def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph

class ChatRequest(BaseModel):
    pregunta: str = Field(..., min_length=1, max_length=2000)
    thread_id: str = Field(default="default-thread", min_length=1)
    aprobado_humano: bool = False

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chat")
def chat(req: ChatRequest):
    graph = get_graph()
    config = {"configurable": {"thread_id": req.thread_id}}
    state = graph.invoke(
        {
            "pregunta": req.pregunta,
            "pregunta_saneada": "",
            "bloqueada": False,
            "ruta": "",
            "pendiente_aprobacion": None,
            "aprobado_humano": req.aprobado_humano,
            "respuesta": "",
        },
        config=config,
    )
    return {
        "thread_id": req.thread_id,
        "bloqueada": state["bloqueada"],
        "ruta": state["ruta"],
        "pendiente_aprobacion": state["pendiente_aprobacion"],
        "respuesta": state["respuesta"],
    }
