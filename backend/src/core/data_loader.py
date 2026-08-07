"""
data_loader.py
Carga los cuatro archivos CSV del proyecto Barrio Pizza.

Incluye caché en memoria con TTL de 30 segundos para evitar
lecturas repetidas en cada request bajo carga concurrente.
"""
import time
from pathlib import Path
import pandas as pd

# Ruta base apuntando a la carpeta datos/ desde la raíz del proyecto
_DATOS_DIR = Path(__file__).parent.parent.parent / "datos"

# ── Caché simple con TTL ───────────────────────────────────────────────────
_TTL_SEGUNDOS = 30
_cache_data: dict | None = None
_cache_timestamp: float = 0.0


def _leer_csvs() -> dict[str, pd.DataFrame]:
    """Lee y limpia los cuatro CSVs desde disco."""
    ingredientes = pd.read_csv(
        _DATOS_DIR / "ingredientes.csv",
        encoding="utf-8-sig",
        dtype={
            "ingrediente_id": str,
            "nombre": str,
            "proveedor": str,
            "unidad_base": str,
            "formato_compra": str,
            "unidad_base_por_formato": float,
            "es_perecedero": str,
        },
    )

    consumo = pd.read_csv(
        _DATOS_DIR / "consumo_historico.csv",
        encoding="utf-8-sig",
        dtype={
            "sucursal": str,
            "ingrediente_id": str,
            "semana": str,
            "consumo_unidad_base": float,
        },
    )

    inventario = pd.read_csv(
        _DATOS_DIR / "inventario_actual.csv",
        encoding="utf-8-sig",
        dtype={
            "sucursal": str,
            "ingrediente_id": str,
            "stock_actual_unidad_base": float,
        },
    )

    orden = pd.read_csv(
        _DATOS_DIR / "orden_compra_semana.csv",
        encoding="utf-8-sig",
        dtype={
            "sucursal": str,
            "ingrediente_id": str,
            "cantidad_formatos": float,
        },
    )

    # Limpieza defensiva: strip de espacios en columnas de texto
    for df in (ingredientes, consumo, inventario, orden):
        for col in df.select_dtypes(include="object").columns:
            df[col] = df[col].str.strip()

    return {
        "ingredientes": ingredientes,
        "consumo": consumo,
        "inventario": inventario,
        "orden": orden,
    }


def load_all_data() -> dict[str, pd.DataFrame]:
    """
    Devuelve los cuatro DataFrames (ingredientes, consumo, inventario, orden).

    Los datos se cachean en memoria durante 30 segundos. Pasado ese tiempo,
    se releen desde disco automáticamente. Esto evita I/O innecesario bajo
    carga concurrente sin necesidad de un servidor de caché externo.
    """
    global _cache_data, _cache_timestamp

    ahora = time.monotonic()
    if _cache_data is None or (ahora - _cache_timestamp) > _TTL_SEGUNDOS:
        _cache_data = _leer_csvs()
        _cache_timestamp = ahora

    return _cache_data


def invalidar_cache() -> None:
    """Fuerza la recarga de los CSVs en el próximo llamado a load_all_data()."""
    global _cache_data, _cache_timestamp
    _cache_data = None
    _cache_timestamp = 0.0
