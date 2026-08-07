"""
projector.py
Proyecta el consumo semanal de cada (sucursal, ingrediente) a partir del
historial de 6 semanas usando promedio ponderado con detección de outliers.

Método: Promedio Ponderado
---------------------------
Las semanas más recientes reciben mayor peso. Con 6 semanas:
    S1 → peso 1 (más antigua)
    S2 → peso 2
    S3 → peso 3
    S4 → peso 4
    S5 → peso 5
    S6 → peso 6 (más reciente)

Forecast = Σ(consumo_i × peso_i) / Σ(peso_i)

Regla de outliers:
  - Se calcula la media y la desviación estándar del grupo.
  - Se excluyen los valores que se desvíen más de 2 std de la media.
  - Si tras la exclusión quedan menos de 2 semanas válidas, se usa el
    conjunto completo (sin excluir nada) para evitar proyecciones vacías.
  - Los pesos se recalculan sobre las semanas válidas restantes para
    mantener la ponderación por recencia.
"""
import pandas as pd
import numpy as np


# Orden canónico de semanas → determina qué tan reciente es cada una
_ORDEN_SEMANAS = {"S1": 1, "S2": 2, "S3": 3, "S4": 4, "S5": 5, "S6": 6}


def _proyectar_grupo(grupo: pd.DataFrame) -> float:
    """
    Calcula el forecast ponderado por recencia para un grupo (sucursal, ingrediente).

    Parámetros
    ----------
    grupo : pd.DataFrame
        Filas del historial de un mismo (sucursal, ingrediente_id).
        Debe tener columnas 'semana' y 'consumo_unidad_base'.

    Retorna
    -------
    float
        Consumo proyectado para la próxima semana.
    """
    # Ordenar por semana (S1 → S6) para garantizar pesos correctos
    grupo = grupo.copy()
    grupo["_peso_base"] = grupo["semana"].map(_ORDEN_SEMANAS).fillna(1)
    grupo = grupo.sort_values("_peso_base")

    valores = grupo["consumo_unidad_base"].values
    pesos_base = grupo["_peso_base"].values

    if len(valores) == 0:
        return 0.0

    if len(valores) == 1:
        return float(valores[0])

    # --- Detección de outliers sobre los valores (sin pesos aún) ---
    media = np.mean(valores)
    std = np.std(valores, ddof=1)

    if std > 0:
        mascara_valida = np.abs(valores - media) <= 2 * std
        if mascara_valida.sum() >= 2:
            valores = valores[mascara_valida]
            pesos_base = pesos_base[mascara_valida]
        # Si quedan menos de 2 semanas válidas → usar todas (ya están asignadas)

    # --- Promedio ponderado: semanas más recientes tienen mayor peso ---
    # Re-normalizar pesos sobre las semanas válidas para que el más reciente
    # conserve su posición relativa
    pesos = pesos_base / pesos_base.sum()
    forecast = float(np.dot(valores, pesos))

    return forecast


def proyectar_consumo(consumo_df: pd.DataFrame) -> pd.DataFrame:
    """
    Proyecta el consumo semanal por (sucursal, ingrediente_id) usando
    promedio ponderado con mayor peso en semanas recientes.

    Parámetros
    ----------
    consumo_df : pd.DataFrame
        DataFrame con columnas: sucursal, ingrediente_id, semana,
        consumo_unidad_base.

    Retorna
    -------
    pd.DataFrame
        DataFrame con columnas:
            - sucursal          : nombre de la sucursal
            - ingrediente_id    : identificador del ingrediente
            - consumo_proyectado: estimación ponderada para la próxima semana
    """
    proyecciones = (
        consumo_df.groupby(["sucursal", "ingrediente_id"])
        .apply(_proyectar_grupo, include_groups=False)
        .reset_index()
        .rename(columns={0: "consumo_proyectado"})
    )
    return proyecciones
