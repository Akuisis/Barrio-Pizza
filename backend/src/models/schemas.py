from pydantic import BaseModel
from typing import List, Optional

class Alerta(BaseModel):
    sucursal: str
    ingrediente_id: str
    nombre: str
    proveedor: str
    tipo_alerta: str
    stock_actual: float
    consumo_proyectado: float
    necesidad_formatos: float
    orden_formatos: float
    diferencia: float
    unidad_base: str
    mensaje: str

class Proveedor(BaseModel):
    nombre: str

class Orden(BaseModel):
    sucursal: str
    ingrediente_id: str
    cantidad_formatos: float

class KPI(BaseModel):
    consumo_total: float
    num_alertas: int
    stock_bajo: int
    forecast_act: str

class HistoricoData(BaseModel):
    fechas: List[str]
    cantidades: List[float]

class DashboardData(BaseModel):
    kpis: KPI
    historico: HistoricoData
    alertas: List[Alerta]
    sucursales: List[str]
