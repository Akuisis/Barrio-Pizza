"""
ai_chat.py
Asistente inteligente de compras para Barrio Pizza.

Prioridad:
    1. OpenAI  (si existe OPENAI_API_KEY en .env)
    2. Anthropic (si existe ANTHROPIC_API_KEY)
    3. Motor analítico local — lee DataFrames reales, no inventa datos.

El motor local actúa como un analista de compras: analiza ingredientes,
consumo histórico, inventario y órdenes antes de responder. Nunca inventa.
"""
import os
import re
import math
import pandas as pd
import numpy as np
from pathlib import Path

# ── Cargar .env ────────────────────────────────────────────────────────────
_env_path = Path(__file__).parent.parent.parent / ".env"
if _env_path.exists():
    with open(_env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                os.environ.setdefault(key.strip(), val.strip())

_OPENAI_KEY    = os.getenv("OPENAI_API_KEY", "")
_ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ── System prompt para APIs externas ──────────────────────────────────────
_SYSTEM_PROMPT = """Eres el Asistente Inteligente de Compras de Barrio Pizza, una cadena de
pizzerías en Panamá. Tu rol es ayudar a la Gerente de Compras a tomar decisiones
basadas en datos reales del sistema.

Tienes acceso a:
- Catálogo de ingredientes (22 ítems, 5 proveedores)
- Historial de consumo semanal S1-S6 por sucursal
- Inventario actual por sucursal
- Orden de compra de la semana próxima
- Alertas generadas: QUIEBRE, NO_PEDIDO, EXCESO, INGREDIENTE_DESCONOCIDO

Reglas:
- Responde siempre en español, de forma clara y accionable.
- Estructura tus respuestas: 1) Hallazgo, 2) Datos, 3) Impacto, 4) Recomendación.
- Nunca inventes datos. Si no tienes la información, dilo.
- Actúa como analista de compras, no como chatbot genérico.
- Usa emojis con moderación para facilitar la lectura.
"""


def _llamar_openai(pregunta: str, contexto: str, historial: list[dict]) -> str:
    from openai import OpenAI  # type: ignore
    client = OpenAI(api_key=_OPENAI_KEY)
    msgs = [{"role": "system", "content": _SYSTEM_PROMPT + f"\n\nDAtos del sistema:\n{contexto}"}]
    for m in historial[-8:]:
        msgs.append({"role": m["role"], "content": m["content"]})
    msgs.append({"role": "user", "content": pregunta})
    resp = client.chat.completions.create(
        model="gpt-4o-mini", messages=msgs, max_tokens=800, temperature=0.2
    )
    return resp.choices[0].message.content.strip()


def _llamar_anthropic(pregunta: str, contexto: str, historial: list[dict]) -> str:
    import anthropic  # type: ignore
    client = anthropic.Anthropic(api_key=_ANTHROPIC_KEY)
    msgs = []
    for m in historial[-8:]:
        msgs.append({"role": m["role"], "content": m["content"]})
    msgs.append({"role": "user", "content": pregunta})
    resp = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=800,
        system=_SYSTEM_PROMPT + f"\n\nDatos del sistema:\n{contexto}",
        messages=msgs,
    )
    return resp.content[0].text.strip()



# ══════════════════════════════════════════════════════════════════════════
# MOTOR ANALÍTICO LOCAL
# Analiza los DataFrames reales antes de responder. No inventa datos.
# ══════════════════════════════════════════════════════════════════════════

def _norm(texto: str) -> str:
    """Minúsculas sin tildes para comparación."""
    t = str.maketrans("áéíóúàèìòùäëïöüÁÉÍÓÚÀÈÌÒÙ", "aeiouaeiouaeiouAEIOUAEIOU")
    return texto.lower().translate(t)


# ── Clasificador de intención ──────────────────────────────────────────────

_INTENT_SALUDOS = [
    "hola", "buenos dias", "buenos tardes", "buenas noches", "buenas",
    "hey", "hi", "que tal", "buen dia", "saludos", "good morning",
]

_INTENT_AGRADECIMIENTOS = [
    "gracias", "muchas gracias", "te lo agradezco", "agradecido",
    "agradecida", "genial gracias", "ok gracias", "perfecto gracias",
    "thanks", "thank you", "chevere gracias", "excelente gracias",
]

_INTENT_VALIDAS = [
    # Alertas y riesgos
    "quiebre", "quiebres", "exceso", "excesos", "alerta", "alertas",
    "riesgo", "riesgos", "critico", "critica", "urgente",
    "quedar sin", "quedarse sin", "sin stock", "sin inventario",
    "falta stock", "stock bajo", "acabar", "agotar", "insuficiente",
    # Ingredientes y productos
    "ingrediente", "ingredientes", "producto", "productos",
    "insumo", "insumos", "reponer", "reposicion",
    "mozzarella", "harina", "tomate", "queso", "carne", "pollo",
    # Inventario
    "inventario", "stock", "existencia", "existencias",
    # Órdenes y pedidos
    "orden", "ordenes", "pedido", "pedidos", "compra", "compras",
    "pedir", "comprar", "solicitar", "sobre pedido", "sobrepedido",
    "piden mucho", "piden de mas", "pedido excesivo",
    # Sucursales
    "sucursal", "sucursales", "local", "locales", "sede", "sedes",
    # Proveedores
    "proveedor", "proveedores", "suministra", "suministro",
    "molinos", "bella italia", "distribuidora", "importadora",
    # Análisis y resumen
    "resumen", "ejecutivo", "estado", "analisis", "panorama",
    "situacion", "como estamos", "como estan", "como van",
    "que pasa", "que hay", "que paso",
    # Consumo y proyección
    "consumo", "consumos", "proyeccion", "proyecciones",
    "semana", "proxima semana", "siguiente semana",
    "pronostico", "prediccion", "estimacion",
    # Tendencias
    "tendencia", "tendencias", "aumentando", "creciendo", "subiendo",
    "bajando", "disminuyendo", "alza", "baja", "variacion",
    "que esta aumentando", "que esta bajando",
    # Recomendaciones
    "recomendacion", "recomendaciones", "recomiendan", "recomienda",
    "sugiere", "sugerencia", "que me recomienda", "que recomiendas",
    "que deberia", "que debo", "deberia comprar", "debo comprar",
    "que necesito", "que necesitan", "necesito pedir",
    # Desperdicios
    "desperdicio", "desperdicios", "perecedero", "perecederos",
    "vencer", "vencimiento", "caducar", "perdida", "perdidas",
    "reducir desperdicio",
    # Diferencias y comparativas
    "diferencia", "diferencias", "necesidad", "comparar",
    "pedido vs", "vs recomendado", "recomendado",
    # Preguntas directas
    "que comprar", "que pedir", "que reponer",
    "que sucursal", "que ingredientes", "que productos",
    "cual sucursal", "cuales sucursales",
    "que alertas", "alertas importantes", "alertas criticas",
    "mayor consumo", "mas consumo", "mas riesgo",
    # Ayuda explícita
    "ayuda", "ayudame", "analiza", "analizar", "explica", "explicame",
    "tengo una consulta", "necesito ayuda", "me puedes ayudar",
    "puedes ayudarme", "quiero saber", "quiero consultar",
    "como esta", "dime", "muestra", "ver",
]

# Mensajes de consulta explícita de ayuda (no son saludos puros ni fuera de alcance)
_INTENT_AYUDA = [
    "tengo una consulta", "necesito ayuda", "me puedes ayudar",
    "puedes ayudarme", "quiero saber", "quiero consultar",
]


def classify_intent(pregunta: str) -> str:
    """
    Clasifica la intención del usuario en cuatro categorías:
      SALUDO        → saludo conversacional sin contenido analítico
      AGRADECIMIENTO → expresión de gratitud
      VALIDA        → pregunta con contenido analítico relacionado al sistema
      FUERA_ALCANCE → pregunta que no corresponde al dominio del sistema

    Retorna: 'SALUDO' | 'AGRADECIMIENTO' | 'VALIDA' | 'FUERA_ALCANCE'
    """
    q = _norm(pregunta.strip())

    # 1. Agradecimiento — verificar antes que saludo para evitar falsos positivos
    if any(ag in q for ag in _INTENT_AGRADECIMIENTOS):
        return "AGRADECIMIENTO"

    # 2. Saludo puro: coincide con saludo Y no contiene palabras analíticas
    es_saludo = any(s in q for s in _INTENT_SALUDOS)
    tiene_contenido = any(v in q for v in _INTENT_VALIDAS)
    if es_saludo and not tiene_contenido:
        return "SALUDO"

    # 3. Pregunta válida: tiene palabras clave del dominio
    if tiene_contenido or any(a in q for a in _INTENT_AYUDA):
        return "VALIDA"

    # 4. Todo lo demás es fuera del alcance
    return "FUERA_ALCANCE"


def _fmt_lista(items: list[str], max_items: int = 8) -> str:
    """Formatea una lista con bullets. Trunca si es muy larga."""
    visible = items[:max_items]
    resto   = len(items) - max_items
    out = "\n".join(f"• {i}" for i in visible)
    if resto > 0:
        out += f"\n• … y {resto} más."
    return out


# ── Helpers de análisis ────────────────────────────────────────────────────

def _analizar_quiebres(alertas_df: pd.DataFrame) -> dict:
    q = alertas_df[alertas_df["tipo_alerta"] == "QUIEBRE"]
    if q.empty:
        return {"total": 0, "items": [], "suc_max": None}
    suc_counts = q["sucursal"].value_counts()
    items = [
        f"{r['nombre']} en {r['sucursal']} — faltan {abs(int(r['diferencia']))} formato(s)"
        for _, r in q.iterrows()
    ]
    return {"total": len(q), "items": items, "suc_max": suc_counts.idxmax(),
            "suc_counts": suc_counts.to_dict()}


def _analizar_excesos(alertas_df: pd.DataFrame) -> dict:
    e = alertas_df[alertas_df["tipo_alerta"] == "EXCESO"]
    if e.empty:
        return {"total": 0, "items": []}
    items = [
        f"{r['nombre']} en {r['sucursal']} — {int(r['diferencia'])} formato(s) extra"
        for _, r in e.iterrows()
    ]
    return {"total": len(e), "items": items}


def _analizar_no_pedidos(alertas_df: pd.DataFrame) -> dict:
    n = alertas_df[alertas_df["tipo_alerta"] == "NO_PEDIDO"]
    if n.empty:
        return {"total": 0, "items": []}
    items = [
        f"{r['nombre']} en {r['sucursal']} — necesita {r['necesidad_formatos']} formato(s)"
        for _, r in n.iterrows()
    ]
    return {"total": len(n), "items": items}


def _analizar_perecederos(alertas_df: pd.DataFrame, ingredientes_df: pd.DataFrame) -> dict:
    perecederos = set(
        ingredientes_df[ingredientes_df["es_perecedero"].str.lower() == "si"]["ingrediente_id"]
    )
    en_riesgo = alertas_df[
        (alertas_df["ingrediente_id"].isin(perecederos)) &
        (alertas_df["tipo_alerta"].isin(["EXCESO"]))
    ]
    items = [
        f"{r['nombre']} en {r['sucursal']} — exceso de {int(r['diferencia'])} formato(s), riesgo de vencimiento"
        for _, r in en_riesgo.iterrows()
    ]
    return {"total": len(en_riesgo), "items": items}


def _analizar_sucursales(alertas_df: pd.DataFrame, consumo_df: pd.DataFrame) -> dict:
    """Ranking de sucursales por alertas críticas y consumo."""
    criticas = alertas_df[alertas_df["tipo_alerta"].isin(["QUIEBRE", "NO_PEDIDO"])]
    ranking_alertas = criticas["sucursal"].value_counts().to_dict()
    ranking_consumo = (
        consumo_df.groupby("sucursal")["consumo_unidad_base"].sum()
        .sort_values(ascending=False).to_dict()
    )
    return {"ranking_alertas": ranking_alertas, "ranking_consumo": ranking_consumo}


def _analizar_proveedores(alertas_df: pd.DataFrame) -> dict:
    """Proveedores más afectados por alertas."""
    criticas = alertas_df[alertas_df["tipo_alerta"].isin(["QUIEBRE", "NO_PEDIDO"])]
    if criticas.empty:
        return {"total": 0, "items": []}
    ranking = criticas.groupby("proveedor").size().sort_values(ascending=False)
    items = [f"{prov} — {cnt} ingrediente(s) en alerta" for prov, cnt in ranking.items()]
    return {"total": len(ranking), "items": items, "prov_max": ranking.idxmax()}


def _analizar_tendencias(consumo_df: pd.DataFrame) -> dict:
    """Ingredientes en alza y baja (S5 → S6)."""
    pivot = (
        consumo_df[consumo_df["semana"].isin(["S5", "S6"])]
        .groupby(["ingrediente_id", "semana"])["consumo_unidad_base"]
        .sum().unstack(fill_value=0)
    )
    resultados = []
    for ing in pivot.index:
        s5 = float(pivot.loc[ing, "S5"]) if "S5" in pivot.columns else 0
        s6 = float(pivot.loc[ing, "S6"]) if "S6" in pivot.columns else 0
        delta = s6 - s5
        pct   = (delta / s5 * 100) if s5 > 0 else 0
        resultados.append({"id": ing, "delta": delta, "pct": pct})

    alza  = sorted([r for r in resultados if r["delta"] > 0], key=lambda x: -x["delta"])[:5]
    baja  = sorted([r for r in resultados if r["delta"] < 0], key=lambda x: x["delta"])[:5]
    return {
        "alza": [f"{r['id']} (+{r['delta']:.1f} uds, +{r['pct']:.0f}%)" for r in alza],
        "baja": [f"{r['id']} ({r['delta']:.1f} uds, {r['pct']:.0f}%)" for r in baja],
    }


def _analizar_aumentar(alertas_df: pd.DataFrame) -> list[str]:
    """Ingredientes que claramente deben aumentarse (QUIEBRE + NO_PEDIDO)."""
    criticos = alertas_df[alertas_df["tipo_alerta"].isin(["QUIEBRE", "NO_PEDIDO"])]
    return [
        f"{r['nombre']} en {r['sucursal']} "
        f"(necesita {r['necesidad_formatos']} fmt, pidió {r['orden_formatos']} fmt)"
        for _, r in criticos.iterrows()
    ]


def _analizar_reducir_desperdicios(
    alertas_df: pd.DataFrame, ingredientes_df: pd.DataFrame
) -> list[str]:
    """Recomendaciones para reducir desperdicios: excesos en perecederos."""
    perecederos = set(
        ingredientes_df[ingredientes_df["es_perecedero"].str.lower() == "si"]["ingrediente_id"]
    )
    excesos = alertas_df[
        (alertas_df["tipo_alerta"] == "EXCESO") &
        (alertas_df["ingrediente_id"].isin(perecederos))
    ]
    recs = []
    for _, r in excesos.iterrows():
        recs.append(
            f"Reducir {r['nombre']} en {r['sucursal']}: "
            f"se piden {r['orden_formatos']} fmt pero solo se necesitan {r['necesidad_formatos']} fmt "
            f"— {int(r['diferencia'])} formato(s) en riesgo de vencerse."
        )
    # Agregar excesos de no perecederos
    excesos_np = alertas_df[
        (alertas_df["tipo_alerta"] == "EXCESO") &
        (~alertas_df["ingrediente_id"].isin(perecederos))
    ]
    for _, r in excesos_np.iterrows():
        recs.append(
            f"Optimizar pedido de {r['nombre']} en {r['sucursal']}: "
            f"{int(r['diferencia'])} formato(s) extra — capital inmovilizado innecesario."
        )
    return recs



# ══════════════════════════════════════════════════════════════════════════
# MOTOR LOCAL PRINCIPAL — despacha por intención
# ══════════════════════════════════════════════════════════════════════════

def _motor_local(
    pregunta: str,
    alertas_df: pd.DataFrame,
    ingredientes_df: pd.DataFrame,
    consumo_df: pd.DataFrame,
    inventario_df: pd.DataFrame,
    orden_df: pd.DataFrame,
) -> str:
    q = _norm(pregunta)

    # ── Clasificar intención antes de cualquier análisis ─────────────────
    intencion = classify_intent(pregunta)

    if intencion == "SALUDO":
        return "Hola, ¿cómo puedo ayudarte con el análisis de Barrio Pizza?"

    if intencion == "AGRADECIMIENTO":
        return "Con gusto, estoy aquí para ayudarte."

    if intencion == "FUERA_ALCANCE":
        return "__OPCIONES__"

    # intencion == "VALIDA" → continúa con el análisis real
    total_alertas = len(alertas_df)
    quiebres_data  = _analizar_quiebres(alertas_df)
    excesos_data   = _analizar_excesos(alertas_df)
    nopedidos_data = _analizar_no_pedidos(alertas_df)

    # ── Resumen ejecutivo / estado general ──────────────────────────────
    RESUMEN_KW = [
        "resumen", "ejecutivo", "estado general", "como estamos", "como estan",
        "panorama", "situacion", "que pasa", "compras esta semana",
        "estado de las compras", "como van", "que hay",
        "dame un resumen", "cuéntame", "cuentame", "que esta pasando",
        "estado actual", "vista general", "como esta todo",
    ]
    if any(p in q for p in RESUMEN_KW):
        suc_data   = _analizar_sucursales(alertas_df, consumo_df)
        tend_data  = _analizar_tendencias(consumo_df)
        prov_data  = _analizar_proveedores(alertas_df)
        sucursales = list(suc_data["ranking_consumo"].keys())
        suc_top    = sucursales[0] if sucursales else "N/D"

        partes = [f"## 📊 Resumen Ejecutivo — Semana Actual\n"]
        partes.append(
            f"**Total alertas:** {total_alertas} "
            f"({quiebres_data['total']} quiebres, {nopedidos_data['total']} no pedidos, "
            f"{excesos_data['total']} excesos)\n"
        )

        if quiebres_data["total"] > 0:
            partes.append(
                f"### 🔴 Quiebres de Stock ({quiebres_data['total']})\n"
                + _fmt_lista(quiebres_data["items"])
                + f"\n\n**Sucursal más crítica:** {quiebres_data['suc_max']}"
            )
        if nopedidos_data["total"] > 0:
            partes.append(
                f"### 🟠 No Pedidos ({nopedidos_data['total']})\n"
                + _fmt_lista(nopedidos_data["items"])
            )
        if excesos_data["total"] > 0:
            partes.append(
                f"### 🟡 Excesos ({excesos_data['total']})\n"
                + _fmt_lista(excesos_data["items"])
            )
        if prov_data["total"] > 0:
            partes.append(
                f"### 🚛 Proveedor más afectado\n{prov_data['prov_max']} "
                f"con {prov_data['total']} ingrediente(s) en alerta."
            )

        partes.append(
            f"### 📈 Sucursal de mayor demanda\n{suc_top} lidera el consumo histórico."
        )

        if total_alertas == 0:
            partes.append("### ✅ Sin incidencias\nTodas las órdenes están alineadas con el consumo proyectado.")
        else:
            criticos = quiebres_data["total"] + nopedidos_data["total"]
            partes.append(
                f"\n⚡ **Acción inmediata:** corregir {criticos} incidencia(s) crítica(s) "
                f"antes de confirmar las órdenes."
            )

        return "\n\n".join(partes)

    # ── Quiebres / riesgo de inventario ─────────────────────────────────
    QUIEBRE_KW = [
        "quiebre", "riesgo", "sin inventario", "quedarse sin", "quedar sin",
        "falta stock", "stock bajo", "acabar", "agotar", "insuficiente",
        "menos de lo necesario", "mayor riesgo", "sin stock",
        "que sucursal necesita", "donde hay riesgo", "donde tengo riesgo",
        "ingredientes en riesgo", "que esta en riesgo",
        "cuales estan en riesgo", "que productos estan en riesgo",
    ]
    if any(p in q for p in QUIEBRE_KW):
        if quiebres_data["total"] == 0:
            return "✅ **Sin quiebres detectados.** Las órdenes actuales cubren la necesidad proyectada para todas las sucursales."
        suc_max = quiebres_data.get("suc_max", "N/D")
        suc_cnt = quiebres_data.get("suc_counts", {}).get(suc_max, 0)
        return (
            f"## 🔴 Riesgo de Quiebre de Stock\n\n"
            f"**{quiebres_data['total']} ingrediente(s)** con pedido insuficiente:\n\n"
            + _fmt_lista(quiebres_data["items"]) +
            f"\n\n**🏪 Mayor riesgo:** {suc_max} con {suc_cnt} quiebre(s).\n\n"
            f"**💥 Impacto:** Quedarse sin estos ingredientes paraliza la producción de pizzas.\n\n"
            f"**⚡ Recomendación:** Aumentar los pedidos indicados antes de confirmar la orden. "
            f"Contactar a los proveedores correspondientes hoy mismo."
        )

    # ── Sobre pedidos / excesos ──────────────────────────────────────────
    EXCESO_KW = [
        "sobre pedido", "sobrepedido", "exceso", "demasiado", "piden mucho",
        "mas de lo necesario", "excesivo", "reducir pedido", "piden de mas",
        "hay sobrepedido", "hay exceso", "pedido excesivo",
        "estan pidiendo mucho", "piden mas de lo que necesitan",
    ]
    if any(p in q for p in EXCESO_KW):
        if excesos_data["total"] == 0:
            return "✅ **Sin excesos detectados.** Las cantidades pedidas están alineadas con la proyección."
        return (
            f"## 🟡 Sobre Pedidos / Excesos\n\n"
            f"**{excesos_data['total']} ingrediente(s)** con cantidades por encima de lo necesario:\n\n"
            + _fmt_lista(excesos_data["items"]) +
            f"\n\n**💸 Impacto:** Capital inmovilizado innecesario y riesgo de vencimiento en perecederos.\n\n"
            f"**⚡ Recomendación:** Reducir las cantidades indicadas. "
            f"Priorizar la reducción en ingredientes perecederos para evitar pérdidas."
        )

    # ── No pedidos ───────────────────────────────────────────────────────
    NO_PEDIDO_KW = [
        "olvid", "no pidi", "no se pidio", "faltante", "ingredientes olvidados",
        "no aparece en la orden", "que falta pedir", "no incluyeron",
        "que se olvido", "que olvidaron", "no esta en la orden",
        "que falta en la orden", "ingredientes faltantes",
    ]
    if any(p in q for p in NO_PEDIDO_KW):
        if nopedidos_data["total"] == 0:
            return "✅ Todas las sucursales incluyeron los ingredientes necesarios en su orden."
        return (
            f"## 🟠 Ingredientes No Pedidos\n\n"
            f"**{nopedidos_data['total']} ingrediente(s)** necesarios que no aparecen en la orden:\n\n"
            + _fmt_lista(nopedidos_data["items"]) +
            f"\n\n**💥 Impacto:** Si no se agregan, estas sucursales no tendrán stock suficiente.\n\n"
            f"**⚡ Recomendación:** Agregar estos ingredientes a la orden inmediatamente."
        )

    # ── Qué ingredientes aumentar / comprar ─────────────────────────────
    AUMENTAR_KW = [
        "aumentar", "incrementar", "comprar mas", "deberia comprar",
        "que ingredientes comprar", "que pedir", "que debo comprar",
        "que deberia pedir", "que necesito comprar", "que necesito pedir",
        "que deberia comprar", "que me recomienda comprar",
        "que productos debo", "que productos reponer", "que reponer",
        "que comprar esta semana", "que pido esta semana",
        "recomendacion de compra", "que recomiendan comprar",
    ]
    if any(p in q for p in AUMENTAR_KW):
        items = _analizar_aumentar(alertas_df)
        if not items:
            return "✅ No hay ingredientes que requieran aumento urgente. Los pedidos están cubiertos."
        return (
            f"## 🛒 Ingredientes a Aumentar\n\n"
            f"Basado en la proyección de consumo vs. stock actual, estos ingredientes necesitan más:\n\n"
            + _fmt_lista(items) +
            f"\n\n**⚡ Recomendación:** Ajusta las cantidades en la página de Órdenes de Compra "
            f"y exporta el CSV corregido para enviarlo a los proveedores."
        )

    # ── Proveedores ──────────────────────────────────────────────────────
    PROVEEDOR_KW = [
        "proveedor", "proveedores", "quien suministra", "que proveedor",
        "proveedor afectado", "proveedor con problemas", "atencion proveedor",
        "que proveedor necesita", "proveedores en alerta",
        "contactar proveedor", "llamar proveedor",
    ]
    if any(p in q for p in PROVEEDOR_KW):
        prov_data = _analizar_proveedores(alertas_df)
        if prov_data["total"] == 0:
            return "✅ Ningún proveedor tiene ingredientes en estado crítico esta semana."

        # También mostrar lista de proveedores únicos
        todos_provs = sorted(ingredientes_df["proveedor"].unique().tolist())
        return (
            f"## 🚛 Análisis de Proveedores\n\n"
            f"**Proveedores con ingredientes en alerta:**\n\n"
            + _fmt_lista(prov_data["items"]) +
            f"\n\n**⚠️ Mayor atención:** {prov_data['prov_max']}\n\n"
            f"**Proveedores activos en el sistema:** {', '.join(todos_provs)}\n\n"
            f"**⚡ Recomendación:** Contactar primero a {prov_data['prov_max']} para "
            f"confirmar disponibilidad y ajustar cantidades antes de cerrar la orden."
        )

    # ── Sucursal específica ──────────────────────────────────────────────
    sucursales_conocidas = consumo_df["sucursal"].unique().tolist()
    for suc in sucursales_conocidas:
        if _norm(suc) in q or any(p in q for p in _norm(suc).split()):
            alertas_suc = alertas_df[alertas_df["sucursal"] == suc]
            consumo_suc = consumo_df[consumo_df["sucursal"] == suc]
            total_consumo = consumo_suc["consumo_unidad_base"].sum()

            if alertas_suc.empty:
                return (
                    f"## 🏪 {suc}\n\n"
                    f"✅ **Sin alertas activas.** La orden cubre correctamente las necesidades proyectadas.\n\n"
                    f"**Consumo histórico total (S1-S6):** {total_consumo:.0f} unidades base."
                )

            q_suc = len(alertas_suc[alertas_suc["tipo_alerta"] == "QUIEBRE"])
            e_suc = len(alertas_suc[alertas_suc["tipo_alerta"] == "EXCESO"])
            n_suc = len(alertas_suc[alertas_suc["tipo_alerta"] == "NO_PEDIDO"])
            items_suc = [
                f"[{r['tipo_alerta']}] {r['nombre']} — {r['mensaje']}"
                for _, r in alertas_suc.iterrows()
            ]
            return (
                f"## 🏪 {suc}\n\n"
                f"**{len(alertas_suc)} alerta(s):** {q_suc} quiebre(s), {n_suc} no pedido(s), {e_suc} exceso(s)\n\n"
                + _fmt_lista(items_suc) +
                f"\n\n**Consumo histórico total:** {total_consumo:.0f} unidades base.\n\n"
                f"**⚡ Recomendación:** {'Priorizar corrección de quiebres y no pedidos antes de confirmar.' if (q_suc+n_suc)>0 else 'Revisar excesos para liberar capital.'}"
            )

    # ── Ingrediente específico ───────────────────────────────────────────
    for _, row in ingredientes_df.iterrows():
        ing_id   = str(row["ingrediente_id"])
        ing_nom  = str(row["nombre"])
        if _norm(ing_id) in q or _norm(ing_nom) in q:
            alertas_ing = alertas_df[alertas_df["ingrediente_id"] == ing_id]
            consumo_ing = consumo_df[consumo_df["ingrediente_id"] == ing_id]
            consumo_total = consumo_ing["consumo_unidad_base"].sum()
            promedio_sem  = consumo_total / 6 if consumo_total > 0 else 0

            if alertas_ing.empty:
                return (
                    f"## 🧀 {ing_nom}\n\n"
                    f"✅ Sin alertas activas.\n\n"
                    f"**Proveedor:** {row['proveedor']}\n"
                    f"**Formato:** {row['formato_compra']} ({row['unidad_base_por_formato']} {row['unidad_base']})\n"
                    f"**Perecedero:** {row['es_perecedero']}\n"
                    f"**Consumo promedio semanal:** {promedio_sem:.1f} {row['unidad_base']}"
                )

            items_ing = [
                f"[{r['tipo_alerta']}] {r['sucursal']} — {r['mensaje']}"
                for _, r in alertas_ing.iterrows()
            ]
            return (
                f"## 🧀 {ing_nom}\n\n"
                f"**{len(alertas_ing)} alerta(s) activa(s):**\n\n"
                + _fmt_lista(items_ing) +
                f"\n\n**Proveedor:** {row['proveedor']} · "
                f"**Perecedero:** {row['es_perecedero']} · "
                f"**Consumo promedio:** {promedio_sem:.1f} {row['unidad_base']}/semana"
            )

    # ── Perecederos en riesgo ────────────────────────────────────────────
    PERECEDERO_KW = ["perecedero", "vencer", "vencimiento", "caducar", "desperdicio",
                     "desperdicios", "reducir desperdicio", "evitar perdidas"]
    if any(p in q for p in PERECEDERO_KW):
        pec_data = _analizar_perecederos(alertas_df, ingredientes_df)
        recs     = _analizar_reducir_desperdicios(alertas_df, ingredientes_df)
        if not recs:
            return "✅ Sin riesgo de desperdicios. No hay excesos en ingredientes perecederos."
        return (
            f"## ♻️ Riesgo de Desperdicios y Vencimientos\n\n"
            f"**{pec_data['total']} perecedero(s) con exceso de pedido:**\n\n"
            + _fmt_lista(pec_data["items"]) +
            f"\n\n**Recomendaciones para reducir desperdicios:**\n\n"
            + _fmt_lista(recs) +
            f"\n\n**⚡ Impacto:** Reducir estos excesos evita pérdidas directas y mejora la rotación de inventario."
        )

    # ── Tendencias ───────────────────────────────────────────────────────
    TENDENCIA_KW = [
        "tendencia", "tendencias", "creciendo", "aumentando", "bajando",
        "disminuyendo", "alza", "baja", "variacion",
        "que esta aumentando", "que esta bajando", "que sube", "que baja",
        "que crece", "que disminuye", "como viene el consumo",
        "consumo proxima semana", "como viene la proxima semana",
        "proyeccion de consumo", "como se proyecta",
    ]
    if any(p in q for p in TENDENCIA_KW):
        tend = _analizar_tendencias(consumo_df)
        return (
            f"## 📈 Tendencias de Consumo (S5 → S6)\n\n"
            f"**En alza:**\n" + _fmt_lista(tend["alza"] or ["Ninguno"]) +
            f"\n\n**En baja:**\n" + _fmt_lista(tend["baja"] or ["Ninguno"]) +
            f"\n\n**⚡ Recomendación:** Ajustar pedidos de ingredientes en alza para evitar quiebres "
            f"en las próximas semanas. Revisar excesos en los que van a la baja."
        )

    # ── Fallback: pregunta válida pero sin coincidencia específica ────────
    return "__OPCIONES__"


# ══════════════════════════════════════════════════════════════════════════
# PUNTO DE ENTRADA PÚBLICO
# ══════════════════════════════════════════════════════════════════════════

def responder_pregunta(
    pregunta: str,
    contexto: str,
    historial: list[dict],
    alertas_df: pd.DataFrame | None = None,
    ingredientes_df: pd.DataFrame | None = None,
    consumo_df: pd.DataFrame | None = None,
    inventario_df: pd.DataFrame | None = None,
    orden_df: pd.DataFrame | None = None,
) -> str:
    """
    Punto de entrada principal.
    Intenta OpenAI → Anthropic → motor analítico local.

    Si se pasan los DataFrames, el motor local usa datos reales.
    Si no se pasan, usa el contexto de texto (compatibilidad hacia atrás).
    """
    if _OPENAI_KEY:
        try:
            return _llamar_openai(pregunta, contexto, historial)
        except Exception as e:
            pass  # cae al motor local

    if _ANTHROPIC_KEY:
        try:
            return _llamar_anthropic(pregunta, contexto, historial)
        except Exception as e:
            pass  # cae al motor local

    # Motor analítico local con DataFrames reales
    if alertas_df is not None and ingredientes_df is not None:
        return _motor_local(
            pregunta, alertas_df, ingredientes_df,
            consumo_df if consumo_df is not None else pd.DataFrame(),
            inventario_df if inventario_df is not None else pd.DataFrame(),
            orden_df if orden_df is not None else pd.DataFrame(),
        )

    # Fallback mínimo si no hay DataFrames
    return (
        "⚠️ No pude acceder a los datos del sistema para analizar tu pregunta. "
        "Verifica que el backend esté corriendo correctamente."
    )
