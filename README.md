# 🍕 Barrio Pizza — Sistema Inteligente de Gestión de Compras

> Herramienta profesional para la Gerente de Compras de Barrio Pizza.  
> Analiza órdenes semanales, detecta riesgos, proyecta consumo y genera recomendaciones automáticas.

---

## 📋 Descripción

Barrio Pizza es una cadena de pizzerías en Panamá con múltiples sucursales. Cada semana, la gerente de compras debe revisar manualmente las órdenes de cada sucursal, cruzarlas con el inventario actual y el consumo histórico, detectar quiebres de stock o excesos, y coordinar con proveedores.

Este sistema automatiza ese proceso completo.

---

## 🚀 Demo rápido

```bash
# Terminal 1 — Backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev
```

Abrir en el browser: **http://localhost:8080/inicio.html**

---

## 🏗️ Arquitectura

```
barrio-pizza/
├── backend/                    # API REST — FastAPI (Python 3.14)
│   ├── main.py                 # Punto de entrada único
│   └── src/
│       ├── api/
│       │   ├── dashboard.py    # GET /api/dashboard-data
│       │   ├── analisis.py     # GET /api/analisis/forecast, /dashboard-stats, /anomalias
│       │   ├── gestion.py      # GET /api/gestion/proveedores, /ordenes, /ordenes-por-proveedor
│       │   └── ia.py           # POST /api/ia/chat
│       ├── core/
│       │   ├── data_loader.py  # Carga CSVs con caché TTL 30s
│       │   ├── projector.py    # Promedio ponderado + detección de outliers
│       │   ├── alerts.py       # Motor de alertas: QUIEBRE / EXCESO / NO_PEDIDO
│       │   ├── anomalias.py    # Z-score inter-sucursal
│       │   ├── forecast.py     # Proyección semana 7
│       │   └── ai_chat.py      # Motor IA: OpenAI → Anthropic → local
│       └── models/
│           └── schemas.py      # Modelos Pydantic
│
├── frontend/                   # Dashboard web — Tailwind CSS + Chart.js + Gulp
│   └── src/
│       ├── views/
│       │   ├── inicio.html     # Landing con KPIs en tiempo real
│       │   ├── dashboard.html  # Vista principal con gráficas
│       │   ├── alertas.html    # Tarjetas de alertas con filtros
│       │   ├── analisis.html   # Análisis y proyecciones
│       │   ├── proveedores.html# Órdenes agrupadas por proveedor
│       │   ├── ordenes.html    # Editor de órdenes + upload CSV
│       │   └── ia.html         # Chat con asistente IA
│       ├── js/libs/config.js   # URL del backend configurable
│       └── css/bp-theme.sass   # Design system corporativo
│
└── datos/                      # CSVs de datos operativos
    ├── ingredientes.csv
    ├── consumo_historico.csv
    ├── inventario_actual.csv
    └── orden_compra_semana.csv
```

---

## ⚙️ Tecnologías

### Backend
| Tecnología | Versión | Uso |
|---|---|---|
| Python | 3.14 | Lenguaje principal |
| FastAPI | 0.141+ | API REST |
| Uvicorn | 0.52+ | Servidor ASGI |
| Pandas | 3.0+ | Procesamiento de datos |
| NumPy | 2.5+ | Cálculos estadísticos |
| Pydantic | 2.x | Validación de schemas |

### Frontend
| Tecnología | Versión | Uso |
|---|---|---|
| Tailwind CSS | 3.x | Estilos utilitarios |
| Chart.js | 4.4 | Gráficas interactivas |
| Gulp | 4.x | Build system |
| Inter (Google Fonts) | — | Tipografía |

---

## 📊 Fuentes de datos

El sistema trabaja con 4 archivos CSV ubicados en `backend/datos/`:

| Archivo | Descripción | Columnas clave |
|---|---|---|
| `ingredientes.csv` | Catálogo de 22 ingredientes | `ingrediente_id`, `nombre`, `proveedor`, `unidad_base_por_formato`, `es_perecedero` |
| `consumo_historico.csv` | Consumo S1–S6 por sucursal | `sucursal`, `ingrediente_id`, `semana`, `consumo_unidad_base` |
| `inventario_actual.csv` | Stock actual por sucursal | `sucursal`, `ingrediente_id`, `stock_actual_unidad_base` |
| `orden_compra_semana.csv` | Orden de compra semanal | `sucursal`, `ingrediente_id`, `cantidad_formatos` |

---

## 🔬 Algoritmos principales

### 1. Proyección de consumo (`projector.py`)
Promedio ponderado con mayor peso en semanas recientes y detección automática de outliers (±2σ):

```
S1→peso 1, S2→peso 2, S3→peso 3, S4→peso 4, S5→peso 5, S6→peso 6
Forecast = Σ(consumo_i × peso_i) / Σ(peso_i)
```

### 2. Motor de alertas (`alerts.py`)
Compara la orden de compra contra la necesidad proyectada:

```
necesidad_real     = max(0, consumo_proyectado - stock_actual)
necesidad_formatos = ceil(necesidad_real / unidad_base_por_formato)
diferencia         = orden_formatos - necesidad_formatos

QUIEBRE    → diferencia < 0
NO_PEDIDO  → necesidad > 0 pero no aparece en la orden
EXCESO     → diferencia > 1 formato
```

### 3. Detección de anomalías (`anomalias.py`)
Z-score inter-sucursal por ingrediente:

```
z = (x_sucursal - media_todas) / std_todas
|z| > 1.8 → anomalía (ANOM_ALTO o ANOM_BAJO)
```

### 4. Motor de IA local (`ai_chat.py`)
Sin API key: analiza DataFrames reales y responde con estructura:
`Hallazgo → Datos → Impacto → Recomendación`

Con API key: usa GPT-4o-mini (OpenAI) o Claude Haiku (Anthropic).

---

## 🖥️ Páginas del dashboard

| Página | URL | Descripción |
|---|---|---|
| Inicio | `/inicio.html` | Landing con KPIs, estado del sistema y accesos rápidos |
| Dashboard | `/dashboard.html` | Resumen ejecutivo, gráficas y alertas críticas |
| Alertas | `/alertas.html` | Tarjetas explicativas con filtros y panel de detalle |
| Análisis | `/analisis.html` | Proyecciones, tendencias, anomalías y comparativas |
| Proveedores | `/proveedores.html` | Órdenes agrupadas por proveedor con diferencia vs recomendado |
| Órdenes | `/ordenes.html` | Editor inline, upload CSV, guardar y exportar |
| Chat IA | `/ia.html` | Asistente de compras en lenguaje natural |

---

## 🔌 API Endpoints

```
GET  /                                    → Health check
GET  /api/dashboard-data                  → KPIs + alertas + sucursales
GET  /api/analisis/dashboard-stats        → Estadísticas + tendencias + recomendaciones
GET  /api/analisis/forecast               → Proyección semana 7 por sucursal/ingrediente
GET  /api/analisis/anomalias              → Pedidos anómalos (z-score)
GET  /api/gestion/proveedores             → Lista de proveedores
GET  /api/gestion/ordenes                 → Orden de compra actual
GET  /api/gestion/ordenes-por-proveedor   → Orden agrupada por proveedor
POST /api/ia/chat                         → Chat con asistente IA
```

Documentación interactiva disponible en: **http://localhost:8000/docs**

---

## 🛠️ Instalación

### Requisitos
- Python 3.14+
- Node.js 18+
- npm

### Backend

```bash
cd backend

# Opción A — con uv (recomendado)
uv sync

# Opción B — con pip
pip install -r requirements.txt

# Iniciar servidor
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev        # Desarrollo con live reload en localhost:8080
npm run build      # Build optimizado para producción en /build
```

### IA con API key (opcional)

Crear archivo `backend/.env`:

```env
OPENAI_API_KEY=sk-...
# o
ANTHROPIC_API_KEY=sk-ant-...
```

Sin API key el sistema funciona completamente con el motor analítico local.

---

## 🎨 Design System

Paleta corporativa definida en `frontend/src/css/bp-theme.sass`:

| Token | Valor | Uso |
|---|---|---|
| `--bp-red` | `#C8102E` | Color corporativo principal |
| `--bp-green` | `#16A34A` | Estado OK / positivo |
| `--bp-yellow` | `#D97706` | Advertencia / exceso |
| `--bp-orange` | `#EA580C` | No pedido |
| `--bp-red-alert` | `#DC2626` | Quiebre / crítico |
| `--bp-sidebar-bg` | `#111827` | Sidebar oscuro |
| `--bp-bg` | `#F8F9FB` | Fondo general |

---

## 📁 Estructura de CSVs

### ingredientes.csv
```csv
ingrediente_id,nombre,proveedor,unidad_base,formato_compra,unidad_base_por_formato,es_perecedero
harina,Harina 00,Molinos Central,kg,Saco 25 kg,25,No
mozzarella,Mozzarella,Distrib. Bella Italia,kg,Caja 10 kg,10,Si
```

### consumo_historico.csv
```csv
sucursal,ingrediente_id,semana,consumo_unidad_base
Brisas del Golf,harina,S1,294
Brisas del Golf,harina,S2,297
```

### inventario_actual.csv
```csv
sucursal,ingrediente_id,stock_actual_unidad_base
Brisas del Golf,harina,150
```

### orden_compra_semana.csv
```csv
sucursal,ingrediente_id,cantidad_formatos
Brisas del Golf,harina,12
```

---

## 🔒 Consideraciones de seguridad

- CORS restringido a `localhost:8080` y `localhost:5500` en desarrollo
- Ajustar `allow_origins` en `backend/main.py` antes de desplegar a producción
- Las API keys nunca se incluyen en el repositorio (usar `.env` en `.gitignore`)

---

## 🤝 Cómo conectar esto a Odoo en producción

Esta es la pregunta clave si el sistema necesita escalar a una operación real con ERP.

### ¿Por qué Odoo?

Odoo tiene módulos nativos de **Inventory**, **Purchase** y **Manufacturing** que manejan exactamente los datos que este sistema analiza: stock, órdenes de compra, proveedores y productos. La conexión natural sería usar Odoo como fuente de verdad y este sistema como capa de análisis e inteligencia encima.

### Estrategia de integración

**Opción 1 — Integración vía API REST de Odoo (recomendada)**

Odoo expone una API JSON-RPC y XML-RPC. Se reemplazaría la lectura de CSVs por llamadas directas a Odoo:

```python
# Reemplazar data_loader.py para leer desde Odoo
import xmlrpc.client

url    = "https://mi-odoo.barrio-pizza.com"
db     = "barrio_pizza_prod"
uid    = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, user, password, {})
models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

# Leer stock actual (reemplaza inventario_actual.csv)
stock = models.execute_kw(db, uid, password,
    "stock.quant", "search_read",
    [[["location_id.usage", "=", "internal"]]],
    {"fields": ["product_id", "quantity", "location_id"]}
)

# Leer órdenes de compra (reemplaza orden_compra_semana.csv)
ordenes = models.execute_kw(db, uid, password,
    "purchase.order.line", "search_read",
    [[["order_id.state", "in", ["draft", "sent"]]]],
    {"fields": ["product_id", "product_qty", "partner_id"]}
)
```

El `data_loader.py` se convertiría en un adaptador que normaliza los datos de Odoo al mismo esquema de DataFrames que ya usa el sistema. **El resto del backend no cambiaría.**

**Opción 2 — Exportación programada desde Odoo**

Si no se quiere una integración en tiempo real, Odoo puede programar exportaciones automáticas de los 4 CSVs a una carpeta compartida (S3, servidor, etc.) que este sistema lee. Menos acoplamiento, más simple de mantener.

**Opción 3 — Webhooks de Odoo**

Odoo soporta webhooks en eventos clave (nueva orden de compra, actualización de stock). Se configuraría un webhook que llama a un endpoint del backend para invalidar el caché y recalcular las alertas en tiempo real cuando hay cambios.

### Lo que habría que modificar

| Componente | Cambio necesario |
|---|---|
| `data_loader.py` | Reemplazar lectura CSV por llamadas a API de Odoo |
| `main.py` | Agregar credenciales Odoo como variables de entorno |
| `ordenes.html` | El botón "Exportar CSV" se convertiría en "Confirmar en Odoo" via API |
| Base de datos | Agregar PostgreSQL para historial de cambios y auditoría |
| Autenticación | Integrar con el sistema de usuarios de Odoo (OAuth2) |

### Lo que NO cambiaría

Todo el motor de análisis (`projector.py`, `alerts.py`, `anomalias.py`, `ai_chat.py`) y todo el frontend funcionarían exactamente igual. La arquitectura está diseñada para que la fuente de datos sea intercambiable sin tocar la lógica de negocio.

### Infraestructura sugerida para producción

```
Odoo (ERP)
    ↓ API / Webhooks
Backend FastAPI  →  PostgreSQL (historial + auditoría)
    ↓
Frontend (CDN)   →  Usuarios autenticados via Odoo OAuth
```

- **Backend:** contenedor Docker en Railway, Render o AWS ECS
- **Frontend:** Netlify o Vercel (archivos estáticos compilados con `npm run build`)
- **Odoo:** instancia cloud en Odoo.sh o self-hosted en VPS

---

## 👤 Autor

Desarrollado para el reto técnico de Barrio Pizza.  
Sistema diseñado para ser mantenible, escalable y extensible sin reescribir la lógica central.

---

*Barrio Pizza · Sistema Inteligente de Gestión de Compras*
