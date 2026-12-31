from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph

from pharma_qc_agent.application.agent.security import (
    detectar_prompt_injection,
    enmascarar_pii,
)


class AgentState(TypedDict):
    pregunta: str
    pregunta_saneada: str
    bloqueada: bool
    ruta: str
    pendiente_aprobacion: dict | None
    aprobado_humano: bool
    respuesta: str

def guardrail_node(state: AgentState) -> AgentState:
    if detectar_prompt_injection(state["pregunta"]):
        return {**state, "bloqueada": True, "respuesta": "Consulta bloqueada por politica de seguridad (prompt injection)."}
    return {**state, "bloqueada": False, "pregunta_saneada": enmascarar_pii(state["pregunta"])}

def router_node(state: AgentState) -> AgentState:
    q = state["pregunta_saneada"].lower()
    if any(k in q for k in ["registrar sa", "actualizar sa", "solicitud de analisis"]):
        ruta = "hitl_escritura"
    elif any(k in q for k in ["stock", "lote", "vencimiento", "cuarentena", "sa "]):
        ruta = "deposito"
    else:
        ruta = "normativa"
    return {**state, "ruta": ruta}

def hitl_node(state: AgentState) -> AgentState:
    if not state.get("aprobado_humano"):
        return {
            **state,
            "pendiente_aprobacion": {"accion": "registrar_solicitud_analisis", "estado": "ESPERANDO_CONFIRMACION"},
            "respuesta": "Accion de escritura pausada: se requiere aprobacion humana explicita para ejecutar.",
        }
    return {**state, "pendiente_aprobacion": None, "respuesta": "Solicitud de analisis aprobada y registrada."}

def respuesta_node(state: AgentState) -> AgentState:
    return {**state, "respuesta": f"[{state['ruta']}] Procesado: {state['pregunta_saneada']}"}

def decidir_tras_guardrail(state: AgentState) -> str:
    return "fin" if state.get("bloqueada") else "router"

def decidir_ruta(state: AgentState) -> str:
    return "hitl" if state.get("ruta") == "hitl_escritura" else "responder"

def build_graph(checkpoint_db: str = "data/checkpoints.sqlite"):
    builder = StateGraph(AgentState)
    builder.add_node("guardrail", guardrail_node)
    builder.add_node("router", router_node)
    builder.add_node("hitl", hitl_node)
    builder.add_node("responder", respuesta_node)

    builder.set_entry_point("guardrail")
    builder.add_conditional_edges("guardrail", decidir_tras_guardrail, {"fin": END, "router": "router"})
    builder.add_conditional_edges("router", decidir_ruta, {"hitl": "hitl", "responder": "responder"})
    builder.add_edge("hitl", END)
    builder.add_edge("responder", END)

    memory = SqliteSaver.from_conn_string(checkpoint_db)
    return builder.compile(checkpointer=memory)
