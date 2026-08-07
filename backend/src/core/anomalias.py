"""
anomalias.py
Detección de órdenes raras comparando sucursales entre sí.

Método: Z-score inter-sucursal
-------------------------------
Para cada ingrediente, se calcula cuánto pide cada sucursal en unidad base.
Luego se computa el z-score de ese valor respecto a todas las sucursales.

    z = (x_suc - media_todas) / std_todas

Si |z| > umbral (default 2.0), la orden de esa sucursal para ese ingrediente
es estadísticamente inusual comparada con sus pares.

Tipos de anomalía
-----------------
ANOM_ALTO  : la sucursal pide significativamente MÁS que el resto (z > +umbral)
ANOM_BAJO  : la sucursal pide significativamente MENOS que el resto (z < -umbral)
"""
import math
import numpy as np
import pandas as pd


def detectar_anomalias(
    orden_df: pd.DataFrame,
    ingredientes_df: pd.DataFrame,
    umbral_z: float = 1.8,
    min_sucursales: int = 3,
) -> pd.DataFrame:
    """
    Detecta órdenes estadísticamente inusuales comparando sucursales entre sí.

    Parámetros
    ----------
    orden_df        : orden de compra (sucursal, ingrediente_id, cantidad_formatos)
    ingredientes_df : catálogo (ingrediente_id, nombre, proveedor,
                      unidad_base_por_formato, es_perecedero)
    umbral_z        : z-score a partir del cual se considera anomalía (default 1.8)
    min_sucursales  : mínimo de sucursales que deben pedir el ingrediente
                      para que el análisis tenga sentido (default 3)

    Retorna
    -------
    pd.DataFrame con columnas:
        sucursal, ingrediente_id, nombre, proveedor, tipo_anomalia,
        orden_formatos, orden_ub, media_ub, std_ub, z_score,
        pct_sobre_media, mensaje
    """
    # Unir orden con catálogo para obtener ubf y nombre
    df = orden_df.merge(
        ingredientes_df[["ingrediente_id", "nombre", "proveedor",
                          "unidad_base_por_formato", "es_perecedero"]],
        on="ingrediente_id",
        how="left",
    )

    # Convertir a unidad base para comparar manzanas con manzanas
    df["ubf"] = df["unidad_base_por_formato"].fillna(1.0)
    df["orden_ub"] = df["cantidad_formatos"] * df["ubf"]

    anomalias: list[dict] = []

    for ing_id, grupo in df.groupby("ingrediente_id"):
        # Solo analizar si hay suficientes sucursales pidiendo el ingrediente
        pidieron = grupo[grupo["orden_ub"] > 0]
        if len(pidieron) < min_sucursales:
            continue

        valores = grupo["orden_ub"].values
        media   = float(np.mean(valores))
        std     = float(np.std(valores, ddof=1))

        if std == 0:
            continue  # todas piden lo mismo → no hay anomalía

        for _, row in grupo.iterrows():
            z = (row["orden_ub"] - media) / std

            if abs(z) < umbral_z:
                continue

            tipo = "ANOM_ALTO" if z > 0 else "ANOM_BAJO"
            pct  = ((row["orden_ub"] - media) / media * 100) if media > 0 else 0
            nombre   = row["nombre"] if pd.notna(row["nombre"]) else ing_id
            proveedor= row["proveedor"] if pd.notna(row["proveedor"]) else "Desconocido"

            if tipo == "ANOM_ALTO":
                msg = (
                    f"{row['sucursal']} pide {row['cantidad_formatos']:.0f} fmt de {nombre}, "
                    f"un {abs(pct):.0f}% más que el promedio de las otras sucursales "
                    f"({media/row['ubf']:.1f} fmt). Puede ser un error o una necesidad especial."
                )
            else:
                msg = (
                    f"{row['sucursal']} pide {row['cantidad_formatos']:.0f} fmt de {nombre}, "
                    f"un {abs(pct):.0f}% menos que el promedio de las otras sucursales "
                    f"({media/row['ubf']:.1f} fmt). Verificar si el stock local justifica la diferencia."
                )

            anomalias.append({
                "sucursal":       row["sucursal"],
                "ingrediente_id": ing_id,
                "nombre":         nombre,
                "proveedor":      proveedor,
                "es_perecedero":  row.get("es_perecedero", "No"),
                "tipo_anomalia":  tipo,
                "orden_formatos": float(row["cantidad_formatos"]),
                "orden_ub":       round(float(row["orden_ub"]), 2),
                "media_ub":       round(media, 2),
                "std_ub":         round(std, 2),
                "z_score":        round(z, 2),
                "pct_sobre_media":round(pct, 1),
                "mensaje":        msg,
            })

    cols = ["sucursal","ingrediente_id","nombre","proveedor","es_perecedero",
            "tipo_anomalia","orden_formatos","orden_ub","media_ub","std_ub",
            "z_score","pct_sobre_media","mensaje"]

    if not anomalias:
        return pd.DataFrame(columns=cols)

    result = pd.DataFrame(anomalias, columns=cols)
    result = result.sort_values(["tipo_anomalia","z_score"], ascending=[True, False])
    return result.reset_index(drop=True)
