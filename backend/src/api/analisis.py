"""
analisis.py
Endpoints de análisis: forecast, dashboard-stats y detección de anomalías.
"""
from fastapi import APIRouter
import pandas as pd

from src.core.data_loader import load_all_data
from src.core.projector import proyectar_consumo
from src.core.anomalias import detectar_anomalias

router = APIRouter()


@router.get("/forecast")
async def get_forecast(sucursal: str = None):
    """
    Proyección de consumo para la próxima semana usando promedio ponderado
    con detección de outliers (projector.py). Incluye pedido actual para comparar.
    """
    d = load_all_data()
    cons = d["consumo"]
    ord_c = d["orden"]
    ing = d["ingredientes"]

    # Proyección robusta desde projector.py
    forecast_df = proyectar_consumo(cons)

    # Convertir órdenes a unidad base para comparar
    ord_c = ord_c.merge(
        ing[["ingrediente_id", "unidad_base_por_formato"]],
        on="ingrediente_id",
        how="left",
    )
    ord_c["pedido_unidad_base"] = (
        ord_c["cantidad_formatos"] * ord_c["unidad_base_por_formato"].fillna(1.0)
    )

    # Agrupar pedidos por sucursal e ingrediente
    ord_grouped = (
        ord_c.groupby(["sucursal", "ingrediente_id"])["pedido_unidad_base"]
        .sum()
        .reset_index()
    )

    # Unir forecast con pedidos reales
    result = pd.merge(
        forecast_df,
        ord_grouped,
        on=["sucursal", "ingrediente_id"],
        how="outer",
    ).fillna(0)

    # Renombrar la columna de proyección para que el frontend la encuentre
    result = result.rename(columns={"consumo_proyectado": "proyeccion_semana_7"})

    if sucursal and sucursal != "Todas":
        result = result[result["sucursal"] == sucursal]

    return result.to_dict(orient="records")


@router.get("/dashboard-stats")
async def get_dashboard_stats():
    """
    KPIs y datos agregados para la vista principal de análisis (index.html).
    """
    d = load_all_data()
    ing = d["ingredientes"]
    cons = d["consumo"]
    inv = d["inventario"]
    ord_c = d["orden"]

    from src.core.alerts import generar_alertas  # import diferido para evitar ciclos
    alertas_df = generar_alertas(ing, cons, inv, ord_c)

    # KPIs
    total_prod = len(ing)
    num_alertas = len(alertas_df)
    quiebres = len(alertas_df[alertas_df["tipo_alerta"] == "QUIEBRE"])
    sobre_pedidos = len(alertas_df[alertas_df["tipo_alerta"] == "EXCESO"])

    # Tendencia de pedidos semanales (S1-S6): número de líneas de consumo activas por semana
    # Usar solo ingredientes no-conteo (excluir cajas_pizza que distorsiona la suma de UB)
    # Se muestra como índice de actividad relativa, no como suma de unidades
    ingredientes_sin_cajas = ing[ing["ingrediente_id"] != "cajas_pizza"]["ingrediente_id"].tolist()
    cons_sin_cajas = cons[cons["ingrediente_id"].isin(ingredientes_sin_cajas)]
    tendencia = (
        cons_sin_cajas.groupby("semana")["consumo_unidad_base"]
        .sum()
        .reindex([f"S{i}" for i in range(1, 7)], fill_value=0)
        .round(1)
        .to_dict()
    )

    # Ranking sucursales: por número de alertas críticas (QUIEBRE + NO_PEDIDO)
    # Es la métrica más accionable — cuántas incidencias tiene cada sucursal
    criticas = alertas_df[alertas_df["tipo_alerta"].isin(["QUIEBRE", "NO_PEDIDO"])]
    ranking_por_alertas = criticas["sucursal"].value_counts().to_dict()
    # Si no hay alertas críticas, usar todas las alertas
    if not ranking_por_alertas:
        ranking_por_alertas = alertas_df["sucursal"].value_counts().to_dict()
    # Si no hay alertas en absoluto, mostrar sucursales con consumo (orden alfabético)
    if not ranking_por_alertas:
        ranking_por_alertas = {s: 0 for s in sorted(cons["sucursal"].unique())}
    ranking_sucursales = dict(sorted(ranking_por_alertas.items(), key=lambda x: -x[1]))

    # Top 5 ingredientes por número de alertas (más problemáticos esta semana)
    alertas_por_ing = alertas_df["nombre"].value_counts().head(5).to_dict()
    # Si no hay alertas, usar los ingredientes con mayor consumo en kg (solo perecederos
    # o ingredientes con unidad_base kg para que sea comparable)
    if not alertas_por_ing:
        ing_kg = ing[ing["unidad_base"] == "kg"]["ingrediente_id"].tolist()
        cons_kg = cons[cons["ingrediente_id"].isin(ing_kg)]
        alertas_por_ing = (
            cons_kg.groupby("ingrediente_id")["consumo_unidad_base"]
            .sum()
            .sort_values(ascending=False)
            .head(5)
            .round(1)
            .to_dict()
        )
    top_ingredientes = alertas_por_ing

    # Tendencia real por ingrediente: comparar S5 vs S6
    # Positivo = aumento, negativo = descenso
    pivot = (
        cons[cons["semana"].isin(["S5", "S6"])]
        .groupby(["ingrediente_id", "semana"])["consumo_unidad_base"]
        .sum()
        .unstack(fill_value=0)
    )
    tendencias_reales: dict = {}
    for ing_id in pivot.index:
        s5 = float(pivot.loc[ing_id, "S5"]) if "S5" in pivot.columns else 0.0
        s6 = float(pivot.loc[ing_id, "S6"]) if "S6" in pivot.columns else 0.0
        delta = s6 - s5
        tendencias_reales[ing_id] = {
            "s5": round(s5, 2),
            "s6": round(s6, 2),
            "delta": round(delta, 2),
            "direccion": "alza" if delta > 0 else ("baja" if delta < 0 else "estable"),
        }

    # Recomendaciones generadas desde alertas reales
    recomendaciones = _generar_recomendaciones(alertas_df, ranking_sucursales)

    return {
        "kpis": {
            "total_productos": total_prod,
            "total_alertas": num_alertas,
            "riesgo_quiebre": quiebres,
            "sobre_pedidos": sobre_pedidos,
        },
        "tendencia": tendencia,
        "ranking_sucursales": ranking_sucursales,
        "top_ingredientes": top_ingredientes,
        "tendencias_reales": tendencias_reales,
        "recomendaciones": recomendaciones,
    }


@router.get("/anomalias")
async def get_anomalias(umbral_z: float = 1.8):
    """
    Detecta pedidos estadísticamente inusuales comparando sucursales entre sí.
    Usa z-score inter-sucursal. umbral_z default = 1.8.
    """
    d = load_all_data()
    anomalias_df = detectar_anomalias(
        orden_df=d["orden"],
        ingredientes_df=d["ingredientes"],
        umbral_z=umbral_z,
    )
    return anomalias_df.to_dict(orient="records")


# ── Helpers ────────────────────────────────────────────────────────────────

def _generar_recomendaciones(alertas_df: pd.DataFrame, ranking_sucursales: dict) -> list[str]:
    """
    Genera entre 3 y 6 recomendaciones accionables desde los datos reales de alertas.
    """
    recomendaciones = []

    if alertas_df.empty:
        recomendaciones.append("✅ No se detectaron incidencias. Las órdenes están alineadas con el consumo proyectado.")
        return recomendaciones

    quiebres = alertas_df[alertas_df["tipo_alerta"] == "QUIEBRE"]
    excesos = alertas_df[alertas_df["tipo_alerta"] == "EXCESO"]
    no_pedidos = alertas_df[alertas_df["tipo_alerta"] == "NO_PEDIDO"]

    # Quiebres más críticos
    if not quiebres.empty:
        top = quiebres.iloc[0]
        recomendaciones.append(
            f"🔴 Aumentar pedido de {top['nombre']} en {top['sucursal']} "
            f"({abs(int(top['diferencia']))} formato(s) menos de lo necesario)."
        )

    # No pedidos
    if not no_pedidos.empty:
        faltantes = no_pedidos["nombre"].unique()[:3]
        lista = ", ".join(faltantes)
        recomendaciones.append(
            f"🟠 Agregar a la orden: {lista} — no fueron incluidos pero son necesarios."
        )

    # Excesos en perecederos (mayor riesgo)
    if not excesos.empty:
        top_exc = excesos.iloc[0]
        recomendaciones.append(
            f"🟡 Revisar exceso en {top_exc['nombre']} ({top_exc['sucursal']}): "
            f"{int(top_exc['diferencia'])} formato(s) extra sobre lo proyectado."
        )

    # Sucursal con más alertas
    if len(alertas_df) > 0:
        suc_max = alertas_df["sucursal"].value_counts().idxmax()
        count_max = alertas_df["sucursal"].value_counts().max()
        recomendaciones.append(
            f"🏪 Priorizar revisión de {suc_max}: concentra {count_max} alerta(s) esta semana."
        )

    # Sucursal top por consumo
    if ranking_sucursales:
        suc_top = list(ranking_sucursales.keys())[0]
        recomendaciones.append(
            f"📈 {suc_top} es la sucursal con mayor demanda histórica — verificar stock de seguridad."
        )

    return recomendaciones
