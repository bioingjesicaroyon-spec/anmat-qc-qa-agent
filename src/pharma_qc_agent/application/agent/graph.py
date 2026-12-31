"""Grafo LangGraph con guardrails, ruteo híbrido y pausa HITL para escritura."""

import re
from typing import TypedDict

from langgraph.graph import END, StateGraph

from pharma_qc_agent.adapters.outbound.hybrid_rag_adapter import HybridRAGAdapter
from pharma_qc_agent.adapters.outbound.sqlite_repository import SQLiteRepositoryAdapter
from pharma_qc_agent.application.agent.security import (
    detectar_prompt_injection,
    enmascarar_pii,
)
from pharma_qc_agent.domain.models import SolicitudAnalisisPropuesta


class AgentState(TypedDict):
    pregunta: str
    pregunta_saneada: str
    bloqueada: bool
    ruta: str
    citas: list[str]
    pendiente_aprobacion: dict | None
    aprobado_humano: bool
    respuesta: str


def guardrail_node(state: AgentState) -> AgentState:
    if detectar_prompt_injection(state["pregunta"]):
        return {
            **state,
            "bloqueada": True,
            "respuesta": "Consulta bloqueada por política de seguridad (prompt injection).",
        }
    return {
        **state,
        "bloqueada": False,
        "pregunta_saneada": enmascarar_pii(state["pregunta"]),
    }


def router_node(state: AgentState) -> AgentState:
    q = state["pregunta_saneada"].lower()
    if any(
        k in q
        for k in ("registrar sa", "actualizar sa", "solicitud de analisis", "solicitud de análisis")
    ):
        ruta = "hitl_escritura"
    elif any(k in q for k in ("stock", "lote", "vencimiento", "cuarentena", "sa ")):
        ruta = "deposito"
    else:
        ruta = "normativa"
    return {**state, "ruta": ruta}


def deposito_node(state: AgentState, repo: SQLiteRepositoryAdapter) -> AgentState:
    match = re.search(r"\b[A-Z]{0,3}\d{3,8}\b", state["pregunta_saneada"].upper())
    if match:
        registros = repo.buscar_por_sa(match.group(0), limit=5)
    else:
        registros = repo.buscar_droga(state["pregunta_saneada"], limit=5)

    if not registros:
        return {**state, "respuesta": "[deposito] Sin coincidencias en relevamiento_drogas."}

    resumen = "; ".join(
        f"{r.producto} (SA={r.sa}, estado={r.estado}, stock={r.stock_actual})" for r in registros
    )
    return {**state, "respuesta": f"[deposito] {resumen}"}


def normativa_node(state: AgentState, rag: HybridRAGAdapter) -> AgentState:
    citas = rag.buscar_normativa(state["pregunta_saneada"], k=3)
    if not citas:
        return {
            **state,
            "citas": [],
            "respuesta": (
                "[normativa] Índice RAG no disponible aún; "
                "ejecutá scripts/indexar_rag.py."
            ),
        }
    etiquetas = [c.formato_cita() for c in citas]
    excerpt_text = citas[0].excerpt[:180]
    return {
        **state,
        "citas": etiquetas,
        "respuesta": f"[normativa] Fuentes: {' '.join(etiquetas)} | Extracto: {excerpt_text}...",
    }


def hitl_node(state: AgentState, repo: SQLiteRepositoryAdapter) -> AgentState:
    propuesta = SolicitudAnalisisPropuesta(
        codigo_etiqueta="ETQ-PENDIENTE",
        sa_nueva="SA-NUEVA",
        motivo=state["pregunta_saneada"],
        solicitado_por="analista_qc",
    )
    if not state.get("aprobado_humano"):
        return {
            **state,
            "pendiente_aprobacion": {
                "accion": "registrar_solicitud_analisis",
                "propuesta": propuesta.__dict__,
                "estado": "ESPERANDO_CONFIRMACION",
            },
            "respuesta": "Escritura pausada (HITL): se requiere confirmación humana explícita.",
        }

    row_id = repo.registrar_solicitud_analisis(propuesta, aprobado_por="qa_supervisor")
    return {
        **state,
        "pendiente_aprobacion": None,
        "respuesta": f"Solicitud de análisis aprobada y registrada (id={row_id}).",
    }


def build_graph(
    db_path: str = "data/relevamiento.db",
    index_dir: str = "data/indices",
    checkpointer=None,
):
    repo = SQLiteRepositoryAdapter(db_path=db_path)
    rag = HybridRAGAdapter(index_dir=index_dir)

    builder = StateGraph(AgentState)
    builder.add_node("guardrail", guardrail_node)
    builder.add_node("router", router_node)
    builder.add_node("deposito", lambda s: deposito_node(s, repo))
    builder.add_node("normativa", lambda s: normativa_node(s, rag))
    builder.add_node("hitl", lambda s: hitl_node(s, repo))

    builder.set_entry_point("guardrail")
    builder.add_conditional_edges(
        "guardrail",
        lambda s: "fin" if s.get("bloqueada") else "router",
        {"fin": END, "router": "router"},
    )
    builder.add_conditional_edges(
        "router",
        lambda s: s.get("ruta", "normativa"),
        {
            "hitl_escritura": "hitl",
            "deposito": "deposito",
            "normativa": "normativa",
        },
    )
    builder.add_edge("deposito", END)
    builder.add_edge("normativa", END)
    builder.add_edge("hitl", END)

    return builder.compile(checkpointer=checkpointer)
