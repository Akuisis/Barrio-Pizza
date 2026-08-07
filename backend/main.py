"""
main.py — Punto de entrada único del backend de Barrio Pizza.

Ejecutar desde la carpeta backend/:
    uvicorn main:app --reload --port 8000
"""
import sys
import os

# Asegurar que 'backend/' esté en sys.path para que los imports
# de la forma 'from src.xxx import ...' funcionen correctamente.
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api import dashboard, analisis, gestion, ia

app = FastAPI(
    title="Barrio Pizza API",
    description="API de gestión de compras e inventarios para la cadena Barrio Pizza.",
    version="1.0.0",
)

# ── CORS ───────────────────────────────────────────────────────────────────
# Solo orígenes locales en desarrollo. Ajustar antes de pasar a producción.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",   # Frontend Gulp dev server
        "http://127.0.0.1:8080",
        "http://localhost:5500",   # Live Server de VS Code
        "http://127.0.0.1:5500",
        "null",                    # file:// abierto directamente en el browser
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────────────────────
app.include_router(dashboard.router, prefix="/api")
app.include_router(analisis.router,  prefix="/api/analisis")
app.include_router(gestion.router,   prefix="/api/gestion")
app.include_router(ia.router,        prefix="/api/ia")


@app.get("/")
def root():
    return {"status": "ok", "mensaje": "Barrio Pizza API corriendo."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
