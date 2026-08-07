"""
ia.py
Endpoint del asistente IA de Barrio Pizza.
Pasa los DataFrames reales al motor analítico de ai_chat.py.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

from src.core.ai_chat import responder_pregunta
from src.core.alerts import generar_alertas
from src.core.data_loader import load_all_data

router = APIRouter()


class Mensaje(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    pregunta: str
    historial: List[Mensaje] = []


def _construir_contexto_texto(alertas_df) -> str:
    """Contexto en texto para las APIs externas (OpenAI/Anthropic)."""
    if alertas_df.empty:
        return "TOTAL: 0 alertas. No se detectaron incidencias."

    total = len(alertas_df)
    tipos = alertas_df["tipo_alerta"].value_counts().to_dict()
    lineas = [
        f"TOTAL: {total} alertas. "
        + " | ".join(f"{t}: {c}" for t, c in tipos.items())
    ]
    for tipo in ["QUIEBRE", "NO_PEDIDO", "EXCESO", "INGREDIENTE_DESCONOCIDO"]:
        subset = alertas_df[alertas_df["tipo_alerta"] == tipo]
        if subset.empty:
            continue
        lineas.append(f"\n{tipo} ({len(subset)}):")
        for _, row in subset.iterrows():
            lineas.append(f"  - {row['sucursal']} | {row['nombre']} | {row['mensaje']}")
    return "\n".join(lineas)


@router.post("/chat")
async def chat(req: ChatRequest):
    """
    Recibe una pregunta y devuelve la respuesta del asistente IA.
    Pasa los DataFrames reales al motor analítico local.
    """
    d = load_all_data()

    alertas_df = generar_alertas(
        d["ingredientes"], d["consumo"], d["inventario"], d["orden"]
    )

    contexto  = _construir_contexto_texto(alertas_df)
    historial = [{"role": m.role, "content": m.content} for m in req.historial]

    respuesta = responder_pregunta(
        pregunta=req.pregunta,
        contexto=contexto,
        historial=historial,
        alertas_df=alertas_df,
        ingredientes_df=d["ingredientes"],
        consumo_df=d["consumo"],
        inventario_df=d["inventario"],
        orden_df=d["orden"],
    )

    return {"respuesta": respuesta}
