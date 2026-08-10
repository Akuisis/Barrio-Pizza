# 🍕 Barrio Pizza — Sistema Inteligente de Gestión de Compras

> Herramienta profesional para la Gerente de Compras de Barrio Pizza.  
> Analiza órdenes semanales, detecta riesgos, proyecta consumo y genera recomendaciones automáticas.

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

> Documentación interactiva de la API: **http://localhost:8000/docs**

---

## 📋 Descripción del proyecto

Barrio Pizza es una cadena de pizzerías en Panamá. Cada semana, cada sucursal arma su orden de compra de insumos. El problema: a veces piden de más (capital inmovilizado, riesgo de vencimiento) y a veces de menos (quiebre de stock en pleno servicio). Hoy ese proceso se revisa manualmente, lo que consume tiempo y genera errores.

Este sistema automatiza la revisión completa:

1. **Proyecta el consumo** de la próxima semana usando historial de 6 semanas.
2. **Calcula la necesidad real** = consumo proyectado − inventario actual.
3. **Compara con la orden** y genera alertas claras y accionables.
4. **Organiza los pedidos por proveedor** para enviarles directamente.
5. **Permite editar las órdenes** desde la misma interfaz.
6. **Responde preguntas en lenguaje natural** sobre el estado de las compras.

---

## 🏗️ Arquitectura

```
barrio-pizza/
├── backend/                    # API REST — FastAPI (Python)
│   ├── main.py                 # Punto de entrada, CORS, routers
│   ├── datos/                  # CSVs de datos operativos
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
│       │   ├── alertas.html    # Tarjetas de alertas con filtros y panel de detalle
│       │   ├── analisis.html   # Proyecciones, tendencias, comparativas y anomalías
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

## 🐳 Despliegue con Podman (recomendado)

La forma más rápida de levantar todo el sistema sin instalar Python ni Node.js en tu máquina.

### Requisitos

- [Podman](https://podman.io/getting-started/installation) 4.0+ (o Docker, los comandos son idénticos)
- [Podman Compose](https://github.com/containers/podman-compose) — `pip install podman-compose`

### Archivos de contenedor

Crea los siguientes archivos en la raíz del proyecto:

**`Containerfile.backend`**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**`Containerfile.frontend`**
```dockerfile
FROM node:18-alpine

WORKDIR /app

COPY frontend/package*.json ./
RUN npm install

COPY frontend/ .
RUN npx gulp build

FROM nginx:alpine
COPY --from=0 /app/build /usr/share/nginx/html
EXPOSE 80
```

**`podman-compose.yml`**
```yaml
version: "3.8"

services:
  backend:
    build:
      context: .
      dockerfile: Containerfile.backend
    container_name: barrio-pizza-backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend/datos:/app/datos
    restart: unless-stopped

  frontend:
    build:
      context: .
      dockerfile: Containerfile.frontend
    container_name: barrio-pizza-frontend
    ports:
      - "8080:80"
    depends_on:
      - backend
    restart: unless-stopped
```

### Levantar todo con un comando

```bash
# Desde la raíz del proyecto
podman-compose up --build
```

Abrir en el browser: **http://localhost:8080/inicio.html**

> `http://localhost:8080` redirige automáticamente a `/inicio.html` — ambas URLs funcionan.

### Comandos útiles

```bash
# Levantar en segundo plano
podman-compose up --build -d

# Ver logs en tiempo real
podman-compose logs -f

# Ver logs solo del backend
podman-compose logs -f backend

# Detener todo
podman-compose down

# Reconstruir solo el backend
podman-compose up --build backend

# Entrar al contenedor del backend (para debug)
podman exec -it barrio-pizza-backend bash
```

### Variables de entorno (IA opcional)

Crea un archivo `.env` en la raíz del proyecto:

```env
OPENAI_API_KEY=sk-...
# o
ANTHROPIC_API_KEY=sk-ant-...
```

Y agrega en `podman-compose.yml` bajo `backend`:
```yaml
    env_file:
      - .env
```

> **Nota:** Sin API key el sistema funciona completamente con el motor analítico local. Las variables de entorno son opcionales.

---

## 🛠️ Instalación

### Requisitos

- Python 3.11+
- Node.js 18+
- npm

### Backend

```bash
cd backend

# Opción A — con uv (recomendado, más rápido)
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
npm run dev        # Desarrollo con live reload → http://localhost:8080
npm run build      # Build optimizado para producción en /build
```

### IA con API key (opcional)

Crear archivo `backend/.env`:

```env
OPENAI_API_KEY=sk-...
# o
ANTHROPIC_API_KEY=sk-ant-...
```

Sin API key el sistema funciona completamente con el motor analítico local incorporado. No es necesario ningún servicio externo para que todo funcione.

---

## 📊 Fuentes de datos

El sistema trabaja con 4 archivos CSV ubicados en `backend/datos/`:

| Archivo | Descripción | Columnas clave |
|---|---|---|
| `ingredientes.csv` | Catálogo de 22 ingredientes | `ingrediente_id`, `nombre`, `proveedor`, `unidad_base_por_formato`, `es_perecedero` |
| `consumo_historico.csv` | Consumo S1–S6 por sucursal | `sucursal`, `ingrediente_id`, `semana`, `consumo_unidad_base` |
| `inventario_actual.csv` | Stock actual por sucursal | `sucursal`, `ingrediente_id`, `stock_actual_unidad_base` |
| `orden_compra_semana.csv` | Orden de compra semanal | `sucursal`, `ingrediente_id`, `cantidad_formatos` |

> **Nota sobre unidades:** el consumo y el inventario están en unidad base (kg, L, unidades). Las órdenes están en formatos de compra (ej. "sacos de 25 kg"). La conversión se hace automáticamente usando `unidad_base_por_formato`.

> **Nota sobre ubicación:** los CSVs operativos están en `backend/datos/`. La carpeta `datos/` en la raíz del proyecto existe por referencia pero no contiene los datos reales.

---

## 🔬 Algoritmos principales

### 1. Proyección de consumo — `projector.py`

Promedio ponderado con mayor peso en semanas recientes. Las semanas atípicas (consumo fuera de ±2σ) se excluyen automáticamente antes de calcular:

```
Pesos: S1→1, S2→2, S3→3, S4→4, S5→5, S6→6

Forecast = Σ(consumo_i × peso_i) / Σ(peso_i)
```

Esto captura tendencias de crecimiento y no se distorsiona por semanas atípicas (eventos especiales, fallas de reporte, etc.).

### 2. Motor de alertas — `alerts.py`

Compara la orden de compra contra la necesidad proyectada. Los insumos solo se compran en formatos completos, por lo que un excedente menor a 1 formato es redondeo normal, no una alerta:

```
necesidad_real     = max(0, consumo_proyectado − stock_actual)
necesidad_formatos = ceil(necesidad_real / unidad_base_por_formato)
diferencia         = orden_formatos − necesidad_formatos

QUIEBRE    → diferencia < 0          (pide menos de lo necesario)
NO_PEDIDO  → necesidad > 0 y no está en la orden
EXCESO     → diferencia > 1 formato  (pide más de lo necesario)
```

### 3. Detección de anomalías — `anomalias.py`

Z-score inter-sucursal: compara el pedido de cada sucursal contra el promedio de todas las sucursales para el mismo ingrediente. Detecta cuando una sucursal pide significativamente más o menos que sus pares:

```
z = (x_sucursal − media_todas) / std_todas
|z| > 1.8 → anomalía (ANOM_ALTO o ANOM_BAJO)
```

### 4. Motor de IA local — `ai_chat.py`

Sin API key: analiza los DataFrames reales (alertas, consumo, inventario, órdenes) y responde directamente desde los datos. Nunca inventa información.

Con API key: usa GPT-4o-mini (OpenAI) o Claude Haiku (Anthropic) con el contexto real del sistema inyectado en el prompt.

---

## 🖥️ Páginas del sistema

| Página | URL | Función |
|---|---|---|
| Inicio | `/inicio.html` | Resumen ejecutivo: KPIs, estado general y accesos rápidos |
| Alertas | `/alertas.html` | Tarjetas de alertas con nivel de riesgo, acción sugerida y filtros |
| Análisis | `/analisis.html` | Proyecciones S7, tendencias, comparativa pedido vs recomendado, anomalías |
| Proveedores | `/proveedores.html` | Órdenes agrupadas por proveedor listas para enviar |
| Órdenes | `/ordenes.html` | Editor inline de cantidades, upload CSV y exportar orden corregida |
| Chat IA | `/ia.html` | Asistente en lenguaje natural conectado a los datos reales |
| Configuración | `/configuracion.html` | Preferencias del asistente IA y filtros de alertas |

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

---

## ⚙️ Tecnologías

### Backend
| Tecnología | Uso |
|---|---|
| Python 3.11+ | Lenguaje principal |
| FastAPI | API REST |
| Uvicorn | Servidor ASGI |
| Pandas | Procesamiento de datos |
| NumPy | Cálculos estadísticos |
| Pydantic v2 | Validación de schemas |

### Frontend
| Tecnología | Uso |
|---|---|
| Tailwind CSS 3 | Estilos utilitarios |
| Chart.js 3 | Gráficas interactivas |
| Gulp 4 | Build system |
| marked.js | Renderizado de Markdown en el chat IA |

---

## 📌 Supuestos del diseño

1. **Unidad de pedido mínima es el formato completo.** No existe medio saco ni media caja. Un excedente de menos de 1 formato es redondeo normal y no genera alerta de EXCESO.

2. **El historial de 6 semanas es suficiente** para proyectar la semana 7. Con más semanas, el algoritmo de promedio ponderado mejoraría naturalmente.

3. **El inventario actual ya descuenta lo consumido hasta hoy.** El sistema no gestiona consumo intrasemanal; asume que el stock reportado en `inventario_actual.csv` es el stock disponible al inicio de la semana próxima.

4. **Las órdenes están en formatos, no en unidad base.** El sistema convierte internamente para los cálculos usando `unidad_base_por_formato` del catálogo.

5. **Las sucursales son independientes.** El análisis de alertas se hace por sucursal. Las anomalías inter-sucursal son informativas, no generan alertas de acción inmediata.

6. **El asistente IA local no inventa datos.** Si no encuentra información para responder una pregunta, lo indica explícitamente y ofrece opciones disponibles.

---

## 🤖 Cómo usé IA para resolver este reto

Usé **Kiro (Claude)** como agente de desarrollo a lo largo de todo el proyecto. El proceso fue iterativo y colaborativo:

- **Arquitectura inicial:** le di los CSVs y el enunciado del reto. El agente propuso la estructura de carpetas, los módulos del backend y el flujo de datos antes de escribir una sola línea de código.

- **Algoritmos:** el promedio ponderado con detección de outliers, la lógica de alertas y el z-score inter-sucursal los discutí con el agente antes de implementarlos. Ajusté los umbrales (±2σ para outliers, >1 formato para EXCESO, z>1.8 para anomalías) basándome en el razonamiento que generó.

- **Frontend:** generé las vistas completas describiendo qué quería mostrar en cada página. El agente escribió el HTML/CSS/JS y yo revisé la lógica de negocio.

- **Motor de IA local:** le pedí que construyera un sistema que analizara los DataFrames reales sin inventar nada. El clasificador de intenciones, los bloques de keywords y las funciones de análisis los generó el agente y los ajusté iterativamente para cubrir más variantes de lenguaje natural.

- **Iteración de UX:** reorganicé la navegación (eliminar Dashboard redundante, separar alertas de análisis, rediseñar el Inicio) en conversación directa con el agente, quien ejecutó los cambios sin romper la funcionalidad existente.

- **Debugging:** cuando algo no funcionaba correctamente, pegaba el error o describía el comportamiento inesperado y el agente diagnosticaba y corregía.

La IA aceleró el desarrollo de forma significativa, especialmente en las partes repetitivas (generar tarjetas, endpoints similares, funciones de renderizado). Las decisiones de negocio (qué alertar, qué umbral usar, qué mostrar primero) las tomé yo.

---

## 🔒 Seguridad

- CORS restringido a `localhost:8080` y `localhost:5500` en desarrollo.
- Ajustar `allow_origins` en `backend/main.py` antes de desplegar a producción.
- Las API keys nunca se incluyen en el repositorio (usar `.env`, que está en `.gitignore`).

---

## 🤝 Cómo conectar esto a Odoo en producción

### ¿Por qué Odoo?

Odoo tiene módulos nativos de **Inventory**, **Purchase** y **Manufacturing** que manejan exactamente los datos que este sistema analiza: stock, órdenes de compra, proveedores y productos. La conexión natural es usar Odoo como fuente de verdad y este sistema como capa de análisis e inteligencia encima.

### Estrategia de integración

**Opción 1 — API de Odoo (recomendada para producción)**

Odoo expone una API XML-RPC. Se reemplaza la lectura de CSVs en `data_loader.py` por llamadas directas:

```python
import xmlrpc.client

url    = "https://mi-odoo.barrio-pizza.com"
db     = "barrio_pizza_prod"
uid    = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common").authenticate(db, user, password, {})
models = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/object")

# Stock actual → reemplaza inventario_actual.csv
stock = models.execute_kw(db, uid, password,
    "stock.quant", "search_read",
    [[["location_id.usage", "=", "internal"]]],
    {"fields": ["product_id", "quantity", "location_id"]}
)

# Órdenes de compra → reemplaza orden_compra_semana.csv
ordenes = models.execute_kw(db, uid, password,
    "purchase.order.line", "search_read",
    [[["order_id.state", "in", ["draft", "sent"]]]],
    {"fields": ["product_id", "product_qty", "partner_id"]}
)
```

`data_loader.py` se convierte en un adaptador que normaliza los datos de Odoo al mismo esquema de DataFrames. **El resto del backend no cambia.**

**Opción 2 — Exportación programada**

Odoo exporta automáticamente los 4 CSVs a una carpeta compartida (S3, servidor) en un horario definido. Este sistema los lee desde ahí. Menor acoplamiento, más simple de mantener.

**Opción 3 — Webhooks**

Odoo lanza un webhook cuando se crea o actualiza una orden de compra o cuando cambia el stock. El backend invalida el caché y recalcula alertas en tiempo real.

### Lo que cambiaría

| Componente | Cambio |
|---|---|
| `data_loader.py` | Reemplazar lectura CSV por llamadas a API de Odoo |
| `main.py` | Agregar credenciales Odoo como variables de entorno |
| `ordenes.html` | El botón "Exportar CSV" se convierte en "Confirmar en Odoo" |
| Base de datos | Agregar PostgreSQL para historial de cambios y auditoría |
| Autenticación | Integrar con el sistema de usuarios de Odoo (OAuth2) |

### Lo que NO cambiaría

Todo el motor de análisis (`projector.py`, `alerts.py`, `anomalias.py`, `ai_chat.py`) y todo el frontend funcionarían exactamente igual. La arquitectura está diseñada para que la fuente de datos sea intercambiable sin tocar la lógica de negocio.

### Infraestructura sugerida

```
Odoo (ERP)
    ↓ API / Webhooks
Backend FastAPI  →  PostgreSQL (historial + auditoría)
    ↓
Frontend (CDN)   →  Usuarios autenticados via Odoo OAuth
```

- **Backend:** contenedor Docker en Railway, Render o AWS ECS
- **Frontend:** Netlify o Vercel (archivos estáticos con `npm run build`)
- **Odoo:** Odoo.sh o self-hosted en VPS

---

## 👤 Autor

Desarrollado para el reto técnico de Barrio Pizza.  
Sistema diseñado para ser mantenible, escalable y extensible sin reescribir la lógica central.

---

*Barrio Pizza · Sistema Inteligente de Gestión de Compras · Panamá*
