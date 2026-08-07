from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api import dashboard, analisis
import sys
import os

# Add backend to sys.path so we can import from src/ directly
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

app = FastAPI(title="Barrio Pizza API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router, prefix="/api")
app.include_router(analisis.router, prefix="/api/analisis")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
