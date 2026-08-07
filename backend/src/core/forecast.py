import pandas as pd
import numpy as np

def calculate_forecast(consumo_df):
    """
    Calcula una predicción de consumo usando media móvil ponderada.
    Weights: S6=0.3, S5=0.25, S4=0.2, S3=0.15, S2=0.05, S1=0.05
    """
    weights = np.array([0.05, 0.05, 0.15, 0.2, 0.25, 0.3])
    
    # Pivot: ingredientes x semanas
    pivot = consumo_df.pivot_table(
        index=["sucursal", "ingrediente_id"], 
        columns="semana", 
        values="consumo_unidad_base",
        aggfunc="sum"
    ).fillna(0)
    
    # Asegurar que tenemos todas las semanas S1-S6
    semanas = [f"S{i}" for i in range(1, 7)]
    for s in semanas:
        if s not in pivot.columns:
            pivot[s] = 0
            
    # Calcular forecast ponderado
    pivot["proyeccion_semana_7"] = pivot[semanas].dot(weights)
    
    return pivot.reset_index()
