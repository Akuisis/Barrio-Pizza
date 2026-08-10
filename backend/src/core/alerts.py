"""
alerts.py
Genera el DataFrame de alertas comparando la orden de compra con las
necesidades proyectadas de cada sucursal.

Tipos de alerta
---------------
QUIEBRE            : la orden pide MENOS formatos de los necesarios.
EXCESO             : la orden pide MÁS de 1 formato extra sobre lo necesario.
NO_PEDIDO          : el ingrediente tiene necesidad > 0 formatos pero NO
                     aparece en la orden de compra.
INGREDIENTE_DESCONOCIDO : el ingrediente está en la orden pero NO existe en
                           el catálogo de ingredientes.csv.

Regla de redondeo (excedente < 1 formato)
------------------------------------------
Si la diferencia entre lo ordenado y lo necesario es positiva pero menor que
1 formato, se trata como redondeo normal y NO genera alerta de EXCESO.

Fórmulas
--------
necesidad_real     = max(0, consumo_proyectado - stock_actual)
necesidad_formatos = ceil(necesidad_real / unidad_base_por_formato)
diferencia         = orden_formatos - necesidad_formatos   (puede ser neg.)
"""
import math
import pandas as pd

from .projector import proyectar_consumo


def generar_alertas(
    ingredientes_df: pd.DataFrame,
    consumo_df: pd.DataFrame,
    inventario_df: pd.DataFrame,
    orden_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Construye el DataFrame completo de alertas.

    Parámetros
    ----------
    ingredientes_df : catálogo con columnas ingrediente_id, nombre, proveedor,
                      unidad_base_por_formato, …
    consumo_df      : historial con columnas sucursal, ingrediente_id, semana,
                      consumo_unidad_base
    inventario_df   : stock con columnas sucursal, ingrediente_id,
                      stock_actual_unidad_base
    orden_df        : orden con columnas sucursal, ingrediente_id,
                      cantidad_formatos

    Retorna
    -------
    pd.DataFrame con columnas:
        sucursal, ingrediente_id, nombre, proveedor, tipo_alerta,
        stock_actual, consumo_proyectado, necesidad_formatos,
        orden_formatos, diferencia, mensaje
    """
    alertas: list[dict] = []

    # ------------------------------------------------------------------ #
    # 1. Proyectar consumo (excluye outliers automáticamente)             #
    # ------------------------------------------------------------------ #
    proyeccion = proyectar_consumo(consumo_df)

    # ------------------------------------------------------------------ #
    # 2. Tabla base: todas las combinaciones (sucursal, ingrediente_id)   #
    #    que existen en el historial de consumo                           #
    # ------------------------------------------------------------------ #
    base = proyeccion.merge(
        inventario_df[["sucursal", "ingrediente_id", "stock_actual_unidad_base"]],
        on=["sucursal", "ingrediente_id"],
        how="left",
    ).merge(
        ingredientes_df[
            ["ingrediente_id", "nombre", "proveedor", "unidad_base", "unidad_base_por_formato"]
        ],
        on="ingrediente_id",
        how="left",
    )

    # Stock puede ser nulo si un ingrediente del historial no está en inventario
    base["stock_actual_unidad_base"] = base["stock_actual_unidad_base"].fillna(0.0)

    # ------------------------------------------------------------------ #
    # 3. Calcular necesidades                                             #
    # ------------------------------------------------------------------ #
    base["necesidad_real"] = (
        base["consumo_proyectado"] - base["stock_actual_unidad_base"]
    ).clip(lower=0.0)

    def _ceil_necesidad(row: pd.Series) -> int:
        ubf = row["unidad_base_por_formato"]
        if pd.isna(ubf) or ubf <= 0:
            return 0
        return math.ceil(row["necesidad_real"] / ubf)

    base["necesidad_formatos"] = base.apply(_ceil_necesidad, axis=1)

    # ------------------------------------------------------------------ #
    # 4. Unir con la orden (solo ingredientes CONOCIDOS)                  #
    # ------------------------------------------------------------------ #
    # Filtrar la orden para excluir ingredientes desconocidos en este merge
    ids_conocidos = set(ingredientes_df["ingrediente_id"].unique())
    orden_conocidos = orden_df[orden_df["ingrediente_id"].isin(ids_conocidos)].copy()

    base = base.merge(
        orden_conocidos[["sucursal", "ingrediente_id", "cantidad_formatos"]],
        on=["sucursal", "ingrediente_id"],
        how="left",
    )
    base["cantidad_formatos"] = base["cantidad_formatos"].fillna(0.0)
    base["diferencia"] = base["cantidad_formatos"] - base["necesidad_formatos"]

    # ------------------------------------------------------------------ #
    # 5. Generar alertas sobre ingredientes conocidos                     #
    # ------------------------------------------------------------------ #
    for _, row in base.iterrows():
        suc = row["sucursal"]
        ing_id = row["ingrediente_id"]
        nombre = row["nombre"] if pd.notna(row["nombre"]) else ing_id
        proveedor = row["proveedor"] if pd.notna(row["proveedor"]) else "Desconocido"
        unidad_base = str(row["unidad_base"]) if pd.notna(row.get("unidad_base")) else "uds."
        stock = float(row["stock_actual_unidad_base"])
        proyectado = round(float(row["consumo_proyectado"]), 2)
        nec_fmt = int(row["necesidad_formatos"])
        orden_fmt = float(row["cantidad_formatos"])
        diferencia = float(row["diferencia"])
        ubf = float(row["unidad_base_por_formato"]) if pd.notna(row["unidad_base_por_formato"]) else 1.0

        # --- NO_PEDIDO: necesita pero no está en la orden ---
        if nec_fmt > 0 and orden_fmt == 0:
            alertas.append({
                "sucursal": suc,
                "ingrediente_id": ing_id,
                "nombre": nombre,
                "proveedor": proveedor,
                "tipo_alerta": "NO_PEDIDO",
                "stock_actual": stock,
                "consumo_proyectado": proyectado,
                "necesidad_formatos": nec_fmt,
                "orden_formatos": 0,
                "diferencia": -nec_fmt,
                "unidad_base": unidad_base,
                "mensaje": (
                    f"Se necesitan {nec_fmt} formato(s) de {nombre} "
                    f"pero no aparece en la orden."
                ),
            })
            continue

        # --- QUIEBRE: pide menos de lo necesario ---
        if orden_fmt < nec_fmt:
            faltantes = nec_fmt - int(orden_fmt)
            alertas.append({
                "sucursal": suc,
                "ingrediente_id": ing_id,
                "nombre": nombre,
                "proveedor": proveedor,
                "tipo_alerta": "QUIEBRE",
                "stock_actual": stock,
                "consumo_proyectado": proyectado,
                "necesidad_formatos": nec_fmt,
                "orden_formatos": int(orden_fmt),
                "diferencia": int(orden_fmt) - nec_fmt,
                "unidad_base": unidad_base,
                "mensaje": (
                    f"Riesgo de quiebre: se piden {int(orden_fmt)} formato(s) "
                    f"pero se necesitan {nec_fmt} ({faltantes} menos)."
                ),
            })
            continue

        # --- EXCESO: pide más de 1 formato extra sobre lo necesario ---
        if diferencia > 1.0:
            alertas.append({
                "sucursal": suc,
                "ingrediente_id": ing_id,
                "nombre": nombre,
                "proveedor": proveedor,
                "tipo_alerta": "EXCESO",
                "stock_actual": stock,
                "consumo_proyectado": proyectado,
                "necesidad_formatos": nec_fmt,
                "orden_formatos": int(orden_fmt),
                "diferencia": int(diferencia),
                "unidad_base": unidad_base,
                "mensaje": (
                    f"Posible exceso: se piden {int(orden_fmt)} formato(s) "
                    f"pero solo se necesitan {nec_fmt} "
                    f"({int(diferencia)} formato(s) extra)."
                ),
            })

    # ------------------------------------------------------------------ #
    # 6. INGREDIENTE_DESCONOCIDO: en la orden pero no en el catálogo      #
    # ------------------------------------------------------------------ #
    orden_desconocidos = orden_df[~orden_df["ingrediente_id"].isin(ids_conocidos)].copy()
    for _, row in orden_desconocidos.iterrows():
        alertas.append({
            "sucursal": row["sucursal"],
            "ingrediente_id": row["ingrediente_id"],
            "nombre": row["ingrediente_id"],
            "proveedor": "Desconocido",
            "tipo_alerta": "INGREDIENTE_DESCONOCIDO",
            "stock_actual": 0.0,
            "consumo_proyectado": 0.0,
            "necesidad_formatos": 0,
            "orden_formatos": int(row["cantidad_formatos"]),
            "diferencia": 0,
            "unidad_base": "uds.",
            "mensaje": (
                f"El ingrediente '{row['ingrediente_id']}' no existe en el "
                f"catálogo. Verificar si es un error de escritura."
            ),
        })

    # ------------------------------------------------------------------ #
    # 7. Construir DataFrame final                                        #
    # ------------------------------------------------------------------ #
    columnas = [
        "sucursal",
        "ingrediente_id",
        "nombre",
        "proveedor",
        "tipo_alerta",
        "stock_actual",
        "consumo_proyectado",
        "necesidad_formatos",
        "orden_formatos",
        "diferencia",
        "unidad_base",
        "mensaje",
    ]

    if not alertas:
        return pd.DataFrame(columns=columnas)

    alertas_df = pd.DataFrame(alertas, columns=columnas)

    # Orden de presentación: primero los más críticos
    orden_tipos = {"NO_PEDIDO": 0, "QUIEBRE": 1, "EXCESO": 2, "INGREDIENTE_DESCONOCIDO": 3}
    alertas_df["_orden"] = alertas_df["tipo_alerta"].map(orden_tipos).fillna(99)
    alertas_df = (
        alertas_df.sort_values(["_orden", "sucursal", "nombre"])
        .drop(columns=["_orden"])
        .reset_index(drop=True)
    )

    return alertas_df
