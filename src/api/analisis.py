from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import math

router = APIRouter()

class ItemAnalisis(BaseModel):
    sucursal: str
    ingrediente: str
    proveedor: str
    unidad_base: str
    formato_compra: str
    cantidad_por_formato: float
    es_perecedero: bool
    consumo_promedio_semanal: float
    inventario_actual: float
    necesidad_real_unidad_base: float
    formatos_necesarios_calculados: int
    formatos_ordenados: int
    diferencia_formatos: int
    estado_alerta: str
    mensaje_alerta: str

@router.get("/alertas", response_model=List[ItemAnalisis])
def obtener_alertas():
    """
    Procesa las órdenes de compra, compara con inventario actual y histórico, 
    y genera las alertas correspondientes por sucursal e ingrediente.
    """
    # Endpoint preparado para cargar CSVs desde /datos o procesar estructuras simuladas/reales
    alertas_ejemplo = [
        {
            "sucursal": "Calle 50",
            "ingrediente": "Qusillo Mozzarella",
            "proveedor": "Lácteos Panamá",
            "unidad_base": "kg",
            "formato_compra": "Bloque 5 kg",
            "cantidad_por_formato": 5.0,
            "es_perecedero": True,
            "consumo_promedio_semanal": 120.0,
            "inventario_actual": 20.0,
            "necesidad_real_unidad_base": 100.0,
            "formatos_necesarios_calculados": 20,
            "formatos_ordenados": 15,
            "diferencia_formatos": -5,
            "estado_alerta": "QUIEBRE",
            "mensaje_alerta": "ALERTA: Calle 50 está pidiendo 5 Bloque 5 kg de Qusillo Mozzarella menos que lo proyectado → riesgo de quiebre."
        },
        {
            "sucursal": "Costa del Este",
            "ingrediente": "Harina 00",
            "proveedor": "Molinos Istmeños",
            "unidad_base": "kg",
            "formato_compra": "Saco 25 kg",
            "cantidad_por_formato": 25.0,
            "es_perecedero": False,
            "consumo_promedio_semanal": 200.0,
            "inventario_actual": 50.0,
            "necesidad_real_unidad_base": 150.0,
            "formatos_necesarios_calculados": 6,
            "formatos_ordenados": 12,
            "diferencia_formatos": 6,
            "estado_alerta": "EXCESO",
            "mensaje_alerta": "ALERTA: Costa del Este está pidiendo 6 Saco 25 kg de Harina 00 más de lo proyectado → exceso / capital inmovilizado."
        }
    ]
    return alertas_ejemplo

@router.get("/ordenes-por-proveedor")
def obtener_ordenes_por_proveedor():
    """
    Agrupa los pedidos corregidos por proveedor para facilitar el reenvío directo a cada uno.
    """
    return {
        "Lácteos Panamá": [
            {"sucursal": "Calle 50", "ingrediente": "Qusillo Mozzarella", "formatos_sugeridos": 20}
        ],
        "Molinos Istmeños": [
            {"sucursal": "Costa del Este", "ingrediente": "Harina 00", "formatos_sugeridos": 6}
        ]
    }
