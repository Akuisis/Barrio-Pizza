from fastapi import APIRouter
from src.models.schemas import DashboardData
from src.core.data_loader import load_all_data
from src.core.alerts import generar_alertas

router = APIRouter()

@router.get("/dashboard-data", response_model=DashboardData)
async def get_dashboard_data():
    d = load_all_data()
    ing = d["ingredientes"]
    cons = d["consumo"]
    inv = d["inventario"]
    ord_c = d["orden"]
    
    alertas_df = generar_alertas(ing, cons, inv, ord_c)
    
    total_consumo = cons["consumo_unidad_base"].sum()
    num_alertas = len(alertas_df)
    stock_bajo = len(inv[inv["stock_actual_unidad_base"] < inv.get("stock_minimo_unidad_base", 0)])

    hist_consumo = cons.groupby("semana")["consumo_unidad_base"].sum().reset_index()
    
    return {
        "kpis": {
            "consumo_total": float(total_consumo),
            "num_alertas": num_alertas,
            "stock_bajo": stock_bajo,
            "forecast_act": "N/A"
        },
        "historico": {
            "fechas": hist_consumo["semana"].astype(str).tolist(),
            "cantidades": hist_consumo["consumo_unidad_base"].tolist()
        },
        "alertas": alertas_df.to_dict(orient="records"),
        "sucursales": sorted(inv["sucursal"].unique().tolist())
    }
