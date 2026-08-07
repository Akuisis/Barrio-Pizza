"""
ESTE ARCHIVO ESTÁ DEPRECADO.

Era un prototipo desconectado de la API. No está registrado en ningún servidor
y tiene lógica incompatible con el esquema actual de datos.

La API activa está en:
    backend/src/api/analisis.py   (endpoints /api/analisis/*)

Para iniciar el backend correcto:
    cd backend
    uvicorn main:app --reload --port 8000
"""
raise ImportError(
    "src/api/analisis.py está deprecado. Usa backend/src/api/analisis.py"
)
