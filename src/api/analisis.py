from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import os
import math
import pandas as pd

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

def obtener_ruta_datos():
    # Busca la carpeta datos en la raíz del proyecto
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    datos_dir = os.path.join(base_dir, "datos")
    if not os.path.exists(datos_dir):
        # Intenta en el directorio actual
        datos_dir = os.path.abspath("datos")
    return datos_dir

def calcular_analisis_completo():
    datos_dir = obtener_ruta_datos()
    path_ing = os.path.join(datos_dir, "ingredientes.csv")
    path_cons = os.path.join(datos_dir, "consumo_historico.csv")
    path_inv = os.path.join(datos_dir, "inventario_actual.csv")
    path_ord = os.path.join(datos_dir, "orden_compra_semana.csv")

    if not (os.path.exists(path_ing) and os.path.exists(path_cons) and os.path.exists(path_inv) and os.path.exists(path_ord)):
        return None

    df_ing = pd.read_csv(path_ing)
    df_cons = pd.read_csv(path_cons)
    df_inv = pd.read_csv(path_inv)
    df_ord = pd.read_csv(path_ord)

    # Limpieza básica de columnas
    df_ing.columns = [c.strip().lower() for c in df_ing.columns]
    df_cons.columns = [c.strip().lower() for c in df_cons.columns]
    df_inv.columns = [c.strip().lower() for c in df_inv.columns]
    df_ord.columns = [c.strip().lower() for c in df_ord.columns]

    # Promedio de consumo por sucursal e ingrediente
    columnas_semanas = [c for c in df_cons.columns if 'semana' in c or c.startswith('w')]
    if columnas_semanas:
        df_cons['consumo_promedio'] = df_cons[columnas_semanas].mean(axis=1)
    else:
        df_cons['consumo_promedio'] = 0.0

    # Unir datos
    merged = pd.merge(df_ord, df_ing, on='ingrediente', how='left')
    merged = pd.merge(merged, df_inv[['sucursal', 'ingrediente', 'cantidad']], on=['sucursal', 'ingrediente'], how='left')
    merged.rename(columns={'cantidad': 'inventario_actual', 'cantidad_ordenada': 'formatos_ordenados'}, inplace=True)
    merged = pd.merge(merged, df_cons[['sucursal', 'ingrediente', 'consumo_promedio']], on=['sucursal', 'ingrediente'], how='left')

    merged['inventario_actual'] = merged['inventario_actual'].fillna(0.0)
    merged['consumo_promedio'] = merged['consumo_promedio'].fillna(0.0)

    resultados = []
    for _, row in merged.iterrows():
        sucursal = str(row['sucursal'])
        ingrediente = str(row['ingrediente'])
        proveedor = str(row.get('proveedor', 'Desconocido'))
        unidad_base = str(row.get('unidad_base', 'unidad'))
        formato_compra = str(row.get('formato_compra', 'Formato Estándar'))
        cantidad_por_formato = float(row.get('cantidad_por_formato', 1.0))
        if cantidad_por_formato <= 0:
            cantidad_por_formato = 1.0

        es_perecedero = bool(row.get('es_perecedero', False))
        consumo_promedio = float(row['consumo_promedio'])
        inventario_actual = float(row['inventario_actual'])
        formatos_ordenados = int(row.get('formatos_ordenados', 0))

        # Necesidad real en unidades base
        necesidad_real = max(0.0, consumo_promedio - inventario_actual)

        # Formatos necesarios (redondeando hacia arriba por empaque completo)
        formatos_necesarios = math.ceil(necesidad_real / cantidad_por_formato) if necesidad_real > 0 else 0
        diferencia = formatos_ordenados - formatos_necesarios

        if diferencia < 0:
            estado_alerta = "QUIEBRE"
            mensaje = f"ALERTA: {sucursal} está pidiendo {abs(diferencia)} {formato_compra} de {ingrediente} menos que lo proyectado → riesgo de quiebre."
        elif diferencia > 0:
            estado_alerta = "EXCESO"
            mensaje = f"ALERTA: {sucursal} está pidiendo {diferencia} {formato_compra} de {ingrediente} más de lo proyectado → exceso / capital inmovilizado."
        else:
            estado_alerta = "OK"
            mensaje = f"OK: {sucursal} ordenó la cantidad exacta proyectada para {ingrediente}."

        resultados.append({
            "sucursal": sucursal,
            "ingrediente": ingrediente,
            "proveedor": proveedor,
            "unidad_base": unidad_base,
            "formato_compra": formato_compra,
            "cantidad_por_formato": cantidad_por_formato,
            "es_perecedero": es_perecedero,
            "consumo_promedio_semanal": round(consumo_promedio, 2),
            "inventario_actual": round(inventario_actual, 2),
            "necesidad_real_unidad_base": round(necesidad_real, 2),
            "formatos_necesarios_calculados": formatos_necesarios,
            "formatos_ordenados": formatos_ordenados,
            "diferencia_formatos": diferencia,
            "estado_alerta": estado_alerta,
            "mensaje_alerta": mensaje
        })

    return resultados

@router.get("/alertas", response_model=List[ItemAnalisis])
def obtener_alertas():
    """
    Procesa las órdenes de compra reales desde los CSV en /datos, compara con inventario actual 
    e histórico, y genera las alertas correspondientes por sucursal e ingrediente.
    """
    analisis = calcular_analisis_completo()
    if analisis is not None:
        return analisis

    # Datos fallback en caso de no encontrar los archivos CSV en el entorno
    return [
        {
            "sucursal": "Calle 50",
            "ingrediente": "Queso Mozzarella",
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
            "mensaje_alerta": "ALERTA: Calle 50 está pidiendo 5 Bloque 5 kg de Queso Mozzarella menos que lo proyectado → riesgo de quiebre."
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

@router.get("/ordenes-por-proveedor")
def obtener_ordenes_por_proveedor():
    """
    Agrupa los pedidos sugeridos/corregidos por proveedor para facilitar el reenvío directo a cada uno.
    """
    analisis = calcular_analisis_completo()
    agrupado = {}

    if analisis:
        for item in analisis:
            prov = item["proveedor"]
            if prov not in agrupado:
                agrupado[prov] = []
            agrupado[prov].append({
                "sucursal": item["sucursal"],
                "ingrediente": item["ingrediente"],
                "formato_compra": item["formato_compra"],
                "formatos_sugeridos": item["formatos_necesarios_calculados"],
                "formatos_ordenados": item["formatos_ordenados"],
                "estado_alerta": item["estado_alerta"]
            })
        return agrupado

    return {
        "Lácteos Panamá": [
            {"sucursal": "Calle 50", "ingrediente": "Queso Mozzarella", "formato_compra": "Bloque 5 kg", "formatos_sugeridos": 20, "formatos_ordenados": 15, "estado_alerta": "QUIEBRE"}
        ],
        "Molinos Istmeños": [
            {"sucursal": "Costa del Este", "ingrediente": "Harina 00", "formato_compra": "Saco 25 kg", "formatos_sugeridos": 6, "formatos_ordenados": 12, "estado_alerta": "EXCESO"}
        ]
    }
