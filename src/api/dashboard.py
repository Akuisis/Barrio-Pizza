from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

@router.get("/summary")
def get_summary():
    return {
        "status": "ok",
        "message": "Sistema de gestión de órdenes e inventarios de Barrio Pizza operando correctamente.",
        "sucursales_activas": 4
    }
