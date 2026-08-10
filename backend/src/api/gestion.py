"""
gestion.py
Endpoints de gestión: listado de proveedores y órdenes de compra.
"""
from fastapi import APIRouter
from typing import List

from src.core.data_loader import load_all_data
from src.models.schemas import Proveedor, Orden

router = APIRouter()


@router.get("/proveedores", response_model=List[Proveedor])
async def get_proveedores():
    """Devuelve la lista de proveedores únicos del catálogo de ingredientes."""
    d = load_all_data()
    proveedores = d["ingredientes"]["proveedor"].unique()
    return [{"nombre": p} for p in sorted(proveedores)]


@router.get("/ordenes", response_model=List[Orden])
async def get_ordenes():
    """Devuelve las órdenes de compra de la semana vigente."""
    d = load_all_data()
    return d["orden"].to_dict(orient="records")


@router.get("/ordenes-por-proveedor")
async def get_ordenes_por_proveedor():
    """
    Agrupa los pedidos por proveedor con detalle de cada ítem:
    sucursal, ingrediente, formato y cantidades ordenadas.
    Útil para la vista de Proveedores en el frontend.
    """
    d = load_all_data()
    ing = d["ingredientes"]
    ord_c = d["orden"]

    # Enriquecer la orden con datos del catálogo
    detalle = ord_c.merge(
        ing[["ingrediente_id", "nombre", "proveedor", "formato_compra",
             "unidad_base_por_formato"]],
        on="ingrediente_id",
        how="left",
    )

    agrupado: dict = {}
    for _, row in detalle.iterrows():
        prov = row["proveedor"] if str(row["proveedor"]) != "nan" else "Desconocido"
        if prov not in agrupado:
            agrupado[prov] = []
        agrupado[prov].append({
            "sucursal":               row["sucursal"],
            "ingrediente_id":         row["ingrediente_id"],
            "nombre":                 row["nombre"] if str(row["nombre"]) != "nan" else row["ingrediente_id"],
            "formato_compra":         row["formato_compra"] if str(row["formato_compra"]) != "nan" else "",
            "cantidad_formatos":      float(row["cantidad_formatos"]),
            "unidad_base_por_formato": float(row["unidad_base_por_formato"]) if str(row["unidad_base_por_formato"]) != "nan" else 1.0,
            "en_catalogo":            row["ingrediente_id"] in ing["ingrediente_id"].values,
        })

    # Ordenar proveedores alfabéticamente
    return dict(sorted(agrupado.items()))
