"""
app.py — Barrio Pizza · Dashboard de Revisión de Órdenes
streamlit run src/app.py
"""
import sys, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.data_loader import load_all_data
from utils.alerts      import generar_alertas

# ── Configuración ──────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Barrio Pizza · Órdenes",
    page_icon="🍕",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Design system (CSS) ────────────────────────────────────────────────────
# ── Design system (CSS) ────────────────────────────────────────────────────
st.markdown("""
<style>
/* ═══════════════════════════════════════
   FUENTE — Inter
═══════════════════════════════════════ */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, system-ui, sans-serif !important;
}

/* ═══════════════════════════════════════
   VARIABLES — paleta Cleopatra
═══════════════════════════════════════ */
:root {
    --bg-base:      #F3F4F6;
    --bg-surface:   #FFFFFF;
    --bg-elevated:  #F9FAFB;
    --border:       #E5E7EB;
    --accent:       #0D9488;
    --accent-dark:  #0F766E;
    --c-critico:    #EF4444;
    --c-critico-bg: #FEF2F2;
    --c-critico-bdr:#FECACA;
    --c-warn:       #F59E0B;
    --c-warn-bg:    #FFFBEB;
    --c-warn-bdr:   #FDE68A;
    --c-ok:         #10B981;
    --c-ok-bg:      #ECFDF5;
    --c-ok-bdr:     #A7F3D0;
    --c-info:       #6366F1;
    --c-info-bg:    #EEF2FF;
    --c-info-bdr:   #C7D2FE;
    --text-primary:   #111827;
    --text-secondary: #475569;
    --text-muted:     #94A3B8;
    --radius-sm: 4px;
    --radius-md: 8px;
    --radius-lg: 12px;
    --radius-xl: 16px;
    --shadow-sm: 0 1px 3px rgba(0,0,0,.08);
    --shadow-md: 0 4px 6px rgba(0,0,0,.06);
}

/* FONDO & LAYOUT */
.stApp { background: var(--bg-base) !important; }
.stApp > header {
    background: rgba(255,255,255,.95) !important;
    backdrop-filter: blur(8px) !important;
    border-bottom: 1px solid var(--border) !important;
}

/* SIDEBAR */
section[data-testid="stSidebar"] {
    background: var(--bg-surface) !important;
    border-right: 1px solid var(--border) !important;
}
section[data-testid="stSidebar"] .stMarkdown h2 {
    font-size: .95rem !important; font-weight: 700 !important;
    color: var(--text-primary) !important;
}
section[data-testid="stSidebar"] label {
    font-size: .7rem !important; font-weight: 600 !important;
    color: var(--text-muted) !important;
    text-transform: uppercase !important; letter-spacing: .08em !important;
}
</style>
""", unsafe_allow_html=True)



st.markdown("""
<style>

/* TABS — teal activo estilo Cleopatra */
.stTabs [data-baseweb="tab-list"] {
    background: var(--bg-surface) !important;
    border-radius: var(--radius-xl) !important;
    padding: 3px !important; gap: 2px !important;
    border: 1px solid var(--border) !important;
    box-shadow: var(--shadow-xs) !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: var(--radius-lg) !important;
    padding: 6px 14px !important;
    font-size: .78rem !important; font-weight: 600 !important;
    color: var(--text-muted) !important;
    transition: all .15s ease !important;
    border: none !important; background: transparent !important;
}
.stTabs [data-baseweb="tab"]:hover {
    color: var(--text-primary) !important;
    background: var(--bg-elevated) !important;
}
.stTabs [aria-selected="true"] {
    background: var(--accent) !important;
    color: #FFFFFF !important;
    box-shadow: 0 1px 4px rgba(13,148,136,.3) !important;
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] { display: none !important; }

/* ═══════════════════════════════════════
   KPI METRICS
═══════════════════════════════════════ */
[data-testid="stMetric"] {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-lg) !important;
    padding: 20px 24px !important;
    transition: box-shadow .15s, transform .15s !important;
    box-shadow: var(--shadow-xs) !important;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-2px) !important;
    box-shadow: var(--shadow-md) !important;
    border-color: var(--border-mid) !important;
}
[data-testid="stMetricLabel"] {
    font-size: .72rem !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
    text-transform: uppercase !important;
    letter-spacing: .07em !important;
}
[data-testid="stMetricValue"] {
    font-size: 2.2rem !important;
    font-weight: 800 !important;
    line-height: 1.1 !important;
    color: var(--text-primary) !important;
    letter-spacing: -.04em !important;
}
[data-testid="stMetricDelta"] { font-size: .75rem !important; font-weight: 500 !important; }

/* ═══════════════════════════════════════
   BOTONES
═══════════════════════════════════════ */
.stButton > button {
    background: var(--bg-surface) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-mid) !important;
    border-radius: var(--radius-md) !important;
    font-size: .84rem !important;
    font-weight: 600 !important;
    padding: 8px 18px !important;
    transition: all .14s ease !important;
    box-shadow: var(--shadow-xs) !important;
    letter-spacing: -.01em !important;
}
.stButton > button:hover {
    background: var(--bg-elevated) !important;
    border-color: var(--accent) !important;
    color: var(--accent-dark) !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 12px rgba(14,165,233,.18) !important;
}
.stDownloadButton > button {
    background: var(--accent) !important;
    color: #FFFFFF !important; border: none !important;
    border-radius: var(--radius-md) !important;
    font-size: .84rem !important; font-weight: 600 !important;
    padding: 8px 18px !important;
    box-shadow: 0 1px 3px rgba(13,148,136,.3) !important;
    transition: all .14s ease !important;
}
.stDownloadButton > button:hover {
    background: var(--accent-dark) !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 12px rgba(13,148,136,.4) !important;
}

/* ═══════════════════════════════════════
   EXPANDERS
═══════════════════════════════════════ */
details[data-testid="stExpander"] {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-md) !important;
    margin-bottom: 8px !important;
    overflow: hidden !important;
    box-shadow: var(--shadow-xs) !important;
}
details[data-testid="stExpander"] summary {
    padding: 12px 16px !important;
    font-weight: 600 !important;
    font-size: .88rem !important;
    color: var(--text-primary) !important;
    cursor: pointer !important;
    letter-spacing: -.01em !important;
}
details[data-testid="stExpander"] summary:hover {
    background: var(--bg-elevated) !important;
}
details[data-testid="stExpander"] > div {
    padding: 0 16px 14px !important;
    border-top: 1px solid var(--border) !important;
}

/* ═══════════════════════════════════════
   TABLAS
═══════════════════════════════════════ */
[data-testid="stDataFrame"] {
    border-radius: var(--radius-md) !important;
    overflow: hidden !important;
    border: 1px solid var(--border) !important;
    box-shadow: var(--shadow-xs) !important;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>

/* ═══════════════════════════════════════
   INPUTS / SELECT
═══════════════════════════════════════ */
[data-baseweb="select"] > div,
[data-baseweb="input"] > div {
    background: var(--bg-surface) !important;
    border-color: var(--border-mid) !important;
    border-radius: var(--radius-md) !important;
    color: var(--text-primary) !important;
    box-shadow: var(--shadow-xs) !important;
}
[data-baseweb="select"] > div:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(13,148,136,.15) !important;
}

/* ═══════════════════════════════════════
   CHAT
═══════════════════════════════════════ */
[data-testid="stChatInput"] {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-mid) !important;
    border-radius: var(--radius-xl) !important;
    box-shadow: var(--shadow-sm) !important;
}
[data-testid="stChatInput"]:focus-within {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 3px rgba(13,148,136,.15) !important;
}
[data-testid="stChatMessage"] {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-lg) !important;
    padding: 14px 18px !important;
    margin-bottom: 8px !important;
    box-shadow: var(--shadow-xs) !important;
}

/* ═══════════════════════════════════════
   ALERTAS NATIVAS
═══════════════════════════════════════ */
[data-testid="stNotification"] {
    border-radius: var(--radius-md) !important;
    border-width: 0 0 0 3px !important;
    font-size: .875rem !important;
    box-shadow: var(--shadow-xs) !important;
}

/* ═══════════════════════════════════════
   PROGRESS BAR
═══════════════════════════════════════ */
[data-testid="stProgressBar"] > div {
    background: var(--border) !important;
    border-radius: 99px !important;
    height: 5px !important;
}
[data-testid="stProgressBar"] > div > div {
    border-radius: 99px !important;
    background: linear-gradient(90deg, var(--accent), var(--indigo)) !important;
}

/* ═══════════════════════════════════════
   DIVISORES Y TIPOGRAFÍA
═══════════════════════════════════════ */
hr { border-color: var(--border) !important; margin: 28px 0 !important; }

h1 {
    font-size: 1.7rem !important; font-weight: 800 !important;
    letter-spacing: -.04em !important; color: var(--text-primary) !important;
}
h2 { font-size: 1.25rem !important; font-weight: 700 !important; letter-spacing: -.03em !important; color: var(--text-primary) !important; }
h3 { font-size: 1rem   !important; font-weight: 700 !important; letter-spacing: -.02em !important; color: var(--text-primary) !important; }
p, li { color: var(--text-secondary) !important; line-height: 1.6 !important; }

[data-testid="stCaptionContainer"] {
    color: var(--text-muted) !important;
    font-size: .78rem !important;
}

/* ═══════════════════════════════════════
   HERO BANNERS
═══════════════════════════════════════ */
.hero {
    border-radius: var(--radius-lg);
    padding: 22px 28px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 18px;
    border: 1px solid transparent;
}
.hero.ok     {
    background: var(--c-ok-bg);
    border-color: var(--c-ok-bdr);
    border-left: 4px solid var(--c-ok);
}
.hero.warn   {
    background: var(--c-warn-bg);
    border-color: var(--c-warn-bdr);
    border-left: 4px solid var(--c-warn);
}
.hero.danger {
    background: var(--c-critico-bg);
    border-color: var(--c-critico-bdr);
    border-left: 4px solid var(--c-critico);
}
.hero .hero-icon  { font-size: 2.2rem; line-height: 1; flex-shrink: 0; }
.hero .hero-title { font-size: 1.2rem; font-weight: 700; color: var(--text-primary); letter-spacing: -.02em; }
.hero .hero-sub   { font-size: .84rem; color: var(--text-secondary); margin-top: 4px; line-height: 1.5; }

/* ═══════════════════════════════════════
   SECTION TITLES
═══════════════════════════════════════ */
.sec {
    font-size: .68rem;
    font-weight: 700;
    color: var(--text-muted) !important;
    text-transform: uppercase;
    letter-spacing: .12em;
    border-bottom: 1px solid var(--border);
    padding-bottom: 8px;
    margin: 28px 0 16px;
}

/* ═══════════════════════════════════════
   SCROLLBAR
═══════════════════════════════════════ */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-mid); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--border-dark); }

/* ═══════════════════════════════════════
   BADGES
═══════════════════════════════════════ */
.badge {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 2px 9px; border-radius: 99px;
    font-size: .68rem; font-weight: 700; letter-spacing: .04em; white-space: nowrap;
}
.b-quiebre  { background: #FEE2E2; color: #991B1B; border: 1px solid #FECACA; }
.b-nopedido { background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
.b-exceso   { background: #FEF9C3; color: #854D0E; border: 1px solid #FEF08A; }
.b-unknown  { background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; }
.b-pereced  { background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; }
.b-ok       { background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; }

/* SLIDER */
[data-testid="stSlider"] > div > div > div {
    background: var(--accent) !important;
}

/* ═══════════════════════════════════════
   ANIMACIONES
═══════════════════════════════════════ */
@keyframes fadeUp {
    from { opacity: 0; transform: translateY(10px); }
    to   { opacity: 1; transform: translateY(0); }
}
@keyframes slideIn {
    from { opacity: 0; transform: translateX(-8px); }
    to   { opacity: 1; transform: translateX(0); }
}
.stApp > section > div > div {
    animation: fadeUp .2s ease both;
}
section[data-testid="stSidebar"] > div {
    animation: slideIn .2s ease both;
}
</style>
""", unsafe_allow_html=True)


# ── Carga de datos ─────────────────────────────────────────────────────────
@st.cache_data


# ── Carga de datos ─────────────────────────────────────────────────────────
@st.cache_data
def cargar_datos():
    with st.spinner("Analizando órdenes de compra..."):
        d = load_all_data()
        a = generar_alertas(d["ingredientes"], d["consumo"], d["inventario"], d["orden"])
    return d, a

datos, alertas_df = cargar_datos()
ing_df  = datos["ingredientes"]
inv_df  = datos["inventario"]
ord_df  = datos["orden"]

# Mapa de perecederos
pereced_ids = set(ing_df[ing_df["es_perecedero"] == "Si"]["ingrediente_id"])
# Mapa unidad_base_por_formato
ubf_map = ing_df.set_index("ingrediente_id")["unidad_base_por_formato"].to_dict()
# Mapa unidad_base
ub_map  = ing_df.set_index("ingrediente_id")["unidad_base"].to_dict()


# ── Sidebar ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🍕 Barrio Pizza")
    st.markdown("**Revisión de Órdenes de Compra**")
    st.markdown("---")

    # Toggle vista
    vista = st.radio(
        "👁️ Modo de vista",
        options=["🎯 Ejecutiva", "🔍 Detallada"],
        horizontal=True,
    )

    st.markdown("---")

    todas_suc = sorted(
        set(inv_df["sucursal"].unique()) |
        set(alertas_df["sucursal"].unique() if not alertas_df.empty else [])
    )
    suc_sel = st.selectbox("🏪 Sucursal", ["Todas"] + todas_suc)

    prov_sel = st.multiselect(
        "🏭 Proveedor",
        sorted(ing_df["proveedor"].dropna().unique()),
        placeholder="Todos",
    )

    pereced_sel = st.radio(
        "🌿 Ingrediente",
        ["Todos", "Solo perecederos", "Solo no perecederos"],
    )

    tipos_disp = ["QUIEBRE", "NO_PEDIDO", "EXCESO", "INGREDIENTE_DESCONOCIDO"]
    tipos_sel = st.multiselect("⚠️ Tipo de alerta", tipos_disp, placeholder="Todos")

    st.markdown("---")
    st.markdown("##### Leyenda")
    for txt in [
        "🔴 **QUIEBRE** — piden menos de lo necesario",
        "🟠 **NO PEDIDO** — olvidaron pedir",
        "🟡 **EXCESO** — piden demasiado",
        "⚫ **DESCONOCIDO** — ID no en catálogo",
    ]:
        st.markdown(txt)


# ── Aplicar filtros ────────────────────────────────────────────────────────
af = alertas_df.copy()
if suc_sel != "Todas":
    af = af[af["sucursal"] == suc_sel]
if prov_sel:
    af = af[af["proveedor"].isin(prov_sel)]
if pereced_sel != "Todos":
    val = "Si" if "perecedero" in pereced_sel else "No"
    af  = af[af["ingrediente_id"].isin(ing_df[ing_df["es_perecedero"] == val]["ingrediente_id"])]
if tipos_sel:
    af = af[af["tipo_alerta"].isin(tipos_sel)]
af = af.reset_index(drop=True)

# Conteos
total      = len(af)
n_qbr      = len(af[af["tipo_alerta"] == "QUIEBRE"])
n_nop      = len(af[af["tipo_alerta"] == "NO_PEDIDO"])
n_exc      = len(af[af["tipo_alerta"] == "EXCESO"])
n_dsc      = len(af[af["tipo_alerta"] == "INGREDIENTE_DESCONOCIDO"])
n_crit     = n_qbr + n_nop



# ══════════════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════════════
st.markdown("# 🍕 Barrio Pizza")
subtitulo = f"Sucursal: **{suc_sel}**" if suc_sel != "Todas" else "Vista consolidada · Todas las sucursales"
st.markdown(f"<span style='color:#9CA3AF;font-size:.95rem;'>Revisión de Órdenes de Compra · {subtitulo}</span>",
            unsafe_allow_html=True)

# ── Hero banner ────────────────────────────────────────────────────────────
if total == 0:
    st.markdown("""
    <div class="hero ok">
        <div class="hero-icon">✅</div>
        <div>
            <div class="hero-title">Todo en orden</div>
            <div class="hero-sub">Las órdenes están alineadas con el consumo proyectado. No se requiere acción.</div>
        </div>
    </div>""", unsafe_allow_html=True)
    st.stop()

elif n_crit > 0:
    n_suc_crit = af[af["tipo_alerta"].isin(["QUIEBRE","NO_PEDIDO"])]["sucursal"].nunique()
    st.markdown(f"""
    <div class="hero danger">
        <div class="hero-icon">🚨</div>
        <div>
            <div class="hero-title">{n_crit} problema(s) crítico(s) requieren acción hoy</div>
            <div class="hero-sub">
                {n_suc_crit} sucursal(es) con riesgo de quiebre o ingredientes no pedidos.
                Sin corrección, el servicio puede verse afectado esta semana.
            </div>
        </div>
    </div>""", unsafe_allow_html=True)
else:
    st.markdown(f"""
    <div class="hero warn">
        <div class="hero-icon">⚠️</div>
        <div>
            <div class="hero-title">{n_exc} exceso(s) detectado(s)</div>
            <div class="hero-sub">
                No hay riesgo de quiebre, pero hay compras innecesarias que inmovilizan capital
                y pueden generar vencimientos en perecederos.
            </div>
        </div>
    </div>""", unsafe_allow_html=True)

# ── KPI Cards — componentes nativos de Streamlit ─────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)

k1.metric(
    label="🔴 Quiebres de stock",
    value=n_qbr,
    delta="Piden menos de lo necesario" if n_qbr > 0 else "Sin quiebres",
    delta_color="inverse" if n_qbr > 0 else "normal",
)
k2.metric(
    label="🟠 Ingredientes olvidados",
    value=n_nop,
    delta="No aparecen en la orden" if n_nop > 0 else "Ninguno olvidado",
    delta_color="inverse" if n_nop > 0 else "normal",
)
k3.metric(
    label="🟡 Excesos de compra",
    value=n_exc,
    delta="Piden más de lo necesario" if n_exc > 0 else "Sin excesos",
    delta_color="inverse" if n_exc > 0 else "normal",
)
k4.metric(
    label="⚫ IDs desconocidos",
    value=n_dsc,
    delta="Verificar en catálogo" if n_dsc > 0 else "Todos reconocidos",
    delta_color="inverse" if n_dsc > 0 else "normal",
)
k5.metric(
    label="📋 Total alertas",
    value=total,
    delta=f"{af['sucursal'].nunique()} sucursal(es) afectada(s)",
    delta_color="inverse" if n_crit > 0 else "off",
)

st.markdown("---")

# ── Scorecard de sucursales ────────────────────────────────────────────────
st.markdown('<div class="sec">🏪 Estado por sucursal</div>', unsafe_allow_html=True)

total_items_suc = ord_df.groupby("sucursal").size().to_dict()

for suc in sorted(af["sucursal"].unique()):
    af_s      = af[af["sucursal"] == suc]
    n_crit_s  = len(af_s[af_s["tipo_alerta"].isin(["QUIEBRE","NO_PEDIDO"])])
    n_exc_s   = len(af_s[af_s["tipo_alerta"] == "EXCESO"])
    n_tot_s   = total_items_suc.get(suc, 1)
    pct_crit  = round(n_crit_s / n_tot_s * 100)

    dot_color = "#DC2626" if n_crit_s > 0 else ("#D97706" if n_exc_s > 0 else "#059669")
    bar_color = dot_color
    bar_pct   = min(pct_crit, 100)

    icono_s  = "🔴" if n_crit_s > 0 else ("🟡" if n_exc_s > 0 else "🟢")
    estado_s = []
    if n_crit_s > 0: estado_s.append(f"{n_crit_s} crítica(s)")
    if n_exc_s  > 0: estado_s.append(f"{n_exc_s} exceso(s)")
    if not estado_s:  estado_s.append("Sin problemas")

    ca, cb, cc_s = st.columns([3, 2, 2])
    ca.markdown(f"**{icono_s} {suc}**")
    cb.progress(min(bar_pct, 100) / 100)
    cc_s.caption(" · ".join(estado_s))

st.markdown("---")


# ══════════════════════════════════════════════════════════════════════════
# NAVEGACIÓN PRINCIPAL POR TABS
# ══════════════════════════════════════════════════════════════════════════
tab_alertas, tab_analisis, tab_proveedores, tab_anomalias, tab_editor, tab_salud, tab_chat = st.tabs([
    "🚨 Alertas",
    "📊 Análisis",
    "📦 Proveedores",
    "🔍 Anomalías",
    "✏️ Editor de Órdenes",
    "💚 Salud Semanal",
    "🤖 Asistente IA",
])

# ────────────────────────────────────────────────────────────────────────
# TAB 1 — ALERTAS
# ────────────────────────────────────────────────────────────────────────
with tab_alertas:

    # Reglas de negocio (colapsado por defecto)
    with st.expander("ℹ️ ¿Cómo se calculan las alertas? — Reglas de negocio"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("""
**🔴 QUIEBRE**
```
Necesidad = Consumo proyectado − Stock actual
Necesidad_fmt = ceil(Necesidad / tamaño_formato)
Si orden < Necesidad_fmt → QUIEBRE
```
> El consumo proyectado usa **promedio ponderado** de 6 semanas
> (semanas recientes pesan más). Si la orden no cubre la necesidad,
> habrá faltante antes de que llegue el próximo pedido.

**🟠 NO PEDIDO**
```
Si Necesidad_fmt > 0 AND orden = 0 → NO_PEDIDO
```
> Ingrediente con consumo histórico e inventario insuficiente
> pero ausente en la orden. Quiebre garantizado.
            """)
        with c2:
            st.markdown("""
**🟡 EXCESO**
```
diferencia = orden − Necesidad_fmt
Si diferencia > 1 formato → EXCESO
```
> Se tolera hasta 1 formato extra por redondeo (no se puede
> pedir medio saco). Solo alerta si sobra **más de un formato**.

**⚫ DESCONOCIDO**
```
Si ingrediente_id no existe en catálogo → DESCONOCIDO
```
> Error de escritura o ingrediente nuevo sin registrar.
            """)

    # Vista ejecutiva: solo tarjetas de decisión
    # Vista detallada: tarjetas + tabla completa
    orden_tipos = ["NO_PEDIDO", "QUIEBRE", "EXCESO", "INGREDIENTE_DESCONOCIDO"]
    af_ord = af.copy()
    af_ord["_o"] = af_ord["tipo_alerta"].map({t:i for i,t in enumerate(orden_tipos)})
    af_ord = af_ord.sort_values(["_o","sucursal","nombre"]).drop(columns="_o").reset_index(drop=True)

    IMPACTO_PIZZA = {
        "harina": 250, "mozzarella": 150, "salsa_pelatti": 80,
        "pepperoni": 60, "jamon": 60, "parmesano": 30,
        "aceite_oliva": 20, "albahaca": 5, "arugula": 10,
    }

    ACCIONES = {
        "QUIEBRE":                 "Aumentar la orden antes de enviarla al proveedor.",
        "NO_PEDIDO":               "Agregar este ingrediente a la orden de inmediato.",
        "EXCESO":                  "Reducir la cantidad para liberar capital y evitar vencimientos.",
        "INGREDIENTE_DESCONOCIDO": "Verificar el ID. Puede ser un error de escritura.",
    }

    st.markdown("### 🚨 Alertas que requieren acción")

    for _, row in af_ord.iterrows():
        tipo   = row["tipo_alerta"]
        ing_id = row["ingrediente_id"]
        es_per = ing_id in pereced_ids
        accion = ACCIONES.get(tipo, "Revisar manualmente.")
        per_txt = " 🌿 PERECEDERO" if es_per else ""

        # Línea de contexto numérico
        if tipo != "INGREDIENTE_DESCONOCIDO":
            unidad  = ub_map.get(ing_id, "uds")
            ctx_txt = (
                f"Stock: {row['stock_actual']:.1f} {unidad} · "
                f"Proyectado: {row['consumo_proyectado']:.1f} · "
                f"Necesidad: {row['necesidad_formatos']} fmt · "
                f"Orden actual: {int(row['orden_formatos'])} fmt"
            )
        else:
            ctx_txt = f"ID en la orden: {ing_id}"

        # Impacto en pizzas
        impacto_txt = ""
        if tipo in ("QUIEBRE", "NO_PEDIDO") and ing_id in IMPACTO_PIZZA:
            faltante_kg   = abs(row["diferencia"]) * ubf_map.get(ing_id, 1)
            pizzas_riesgo = int(faltante_kg * 1000 / IMPACTO_PIZZA[ing_id])
            impacto_txt   = f"\n⚡ Impacto estimado: ~{pizzas_riesgo} pizzas en riesgo."
        elif tipo == "EXCESO":
            extra = int(row["diferencia"])
            impacto_txt = (
                f"\n💸 {extra} formato(s) extra."
                + (" Este ingrediente es perecedero — el exceso no se puede guardar." if es_per
                   else " Capital inmovilizado innecesariamente.")
            )

        titulo  = f"**{tipo}{per_txt}** · {row['nombre']} — {row['sucursal']} · _{row['proveedor']}_"
        cuerpo  = f"{row['mensaje']}\n\n{ctx_txt}{impacto_txt}\n\n✅ **Acción:** {accion}"
        contenido = f"{titulo}\n\n{cuerpo}"

        if tipo in ("QUIEBRE", "NO_PEDIDO"):
            st.error(contenido)
        elif tipo == "EXCESO":
            st.warning(contenido)
        else:
            st.info(contenido)

    # Vista detallada: tabla completa
    if vista == "🔍 Detallada":
        st.markdown('<div class="sec">📋 Tabla completa de alertas</div>', unsafe_allow_html=True)

        COLS = {
            "sucursal":"Sucursal","nombre":"Ingrediente","proveedor":"Proveedor",
            "tipo_alerta":"Tipo","stock_actual":"Stock actual",
            "consumo_proyectado":"Consumo proy.","necesidad_formatos":"Necesidad (fmt)",
            "orden_formatos":"Orden (fmt)","diferencia":"Diferencia",
        }
        tbl = af_ord[list(COLS)].rename(columns=COLS).copy()
        tbl["Stock actual"]    = tbl["Stock actual"].apply(lambda x: f"{x:.1f}")
        tbl["Consumo proy."]   = tbl["Consumo proy."].apply(lambda x: f"{x:.1f}")

        def _color(row):
            t = row["Tipo"]
            if t in ("QUIEBRE","NO_PEDIDO"): return ["background:#FFCCCC;color:#7B0000;"]*len(row)
            if t == "EXCESO":                return ["background:#FFF9C4;color:#5C4B00;"]*len(row)
            if t == "INGREDIENTE_DESCONOCIDO": return ["background:#E0E0E0;color:#333;"]*len(row)
            return [""]*len(row)

        st.dataframe(
            tbl.style.apply(_color, axis=1),
            use_container_width=True,
            height=min(420, 45 + 38*len(tbl)),
            hide_index=True,
        )





# ────────────────────────────────────────────────────────────────────────
# TAB 2 — ANÁLISIS
# ────────────────────────────────────────────────────────────────────────
with tab_analisis:

    COLOR_MAP = {
        "QUIEBRE":"#DC2626","NO_PEDIDO":"#F97316",
        "EXCESO":"#D97706","INGREDIENTE_DESCONOCIDO":"#6B7280",
    }

    g1, g2 = st.columns(2)

    # Gráfica 1 — Alertas por sucursal
    with g1:
        st.markdown('<div class="sec">Alertas por sucursal</div>', unsafe_allow_html=True)
        st.caption("¿Qué sucursal necesita más atención esta semana?")
        conteo = af.groupby(["sucursal","tipo_alerta"]).size().reset_index(name="n")
        if conteo.empty:
            st.info("Sin datos con los filtros aplicados.")
        else:
            fig1 = px.bar(conteo, x="sucursal", y="n", color="tipo_alerta",
                          color_discrete_map=COLOR_MAP, barmode="stack", text_auto=True,
                          labels={"sucursal":"","n":"Alertas","tipo_alerta":"Tipo"})
            fig1.update_layout(
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                font_color="#E5E7EB", legend_title_text="", margin=dict(t=10,b=0),
                legend=dict(orientation="h", y=-0.2),
            )
            fig1.update_traces(textfont_size=11)
            st.plotly_chart(fig1, use_container_width=True)
            suc_max = conteo.groupby("sucursal")["n"].sum().idxmax()
            n_max   = int(conteo.groupby("sucursal")["n"].sum().max())
            st.info(f"💡 **{suc_max}** tiene más alertas esta semana ({n_max}).")

    # Gráfica 2 — Top diferencias
    with g2:
        st.markdown('<div class="sec">Ingredientes más críticos</div>', unsafe_allow_html=True)
        st.caption("Mayor desviación entre lo pedido y lo necesario.")
        df_dif = af[af["tipo_alerta"] != "INGREDIENTE_DESCONOCIDO"].copy()
        df_dif["dif_abs"] = df_dif["diferencia"].abs()
        df_dif = df_dif.nlargest(12,"dif_abs").copy()
        if df_dif.empty:
            st.info("Sin datos.")
        else:
            df_dif["lbl"]   = df_dif["nombre"] + " (" + df_dif["sucursal"] + ")"
            df_dif["color"] = df_dif["tipo_alerta"].map(COLOR_MAP)
            df_dif = df_dif.sort_values("diferencia")
            fig2 = px.bar(df_dif, x="diferencia", y="lbl", orientation="h",
                          color="color", color_discrete_map="identity", text="diferencia",
                          labels={"diferencia":"Diferencia (formatos)","lbl":""},
                          custom_data=["tipo_alerta","mensaje"])
            fig2.update_traces(
                texttemplate="%{text:+d}",
                hovertemplate="<b>%{y}</b><br>%{customdata[0]}<br>%{customdata[1]}<extra></extra>",
            )
            fig2.update_layout(
                plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                font_color="#E5E7EB", showlegend=False, margin=dict(t=10,b=0),
            )
            fig2.add_vline(x=0, line_dash="dot", line_color="#9CA3AF", opacity=0.5)
            st.plotly_chart(fig2, use_container_width=True)
            st.caption("Negativo = piden menos de lo que necesitan · Positivo = piden de más.")

    st.markdown("---")

    # Gráfica 3 — Proyectado vs pedido (ancho completo)
    st.markdown('<div class="sec">Consumo proyectado vs lo que pidieron</div>', unsafe_allow_html=True)
    st.caption("Unidades base (kg / L / und). Barra azul = necesidad proyectada · Verde = lo que ordenaron.")

    df_vs = af[af["tipo_alerta"] != "INGREDIENTE_DESCONOCIDO"].copy()
    if df_vs.empty:
        st.info("Sin datos.")
    else:
        df_vs["orden_ub"] = df_vs["orden_formatos"] * df_vs["ingrediente_id"].map(ubf_map).fillna(1)
        df_vs["lbl"]      = df_vs["nombre"] + " (" + df_vs["sucursal"] + ")"
        df_vs = df_vs.sort_values("consumo_proyectado", ascending=False).head(20)

        fig3 = go.Figure()
        fig3.add_trace(go.Bar(name="Consumo proyectado", x=df_vs["lbl"], y=df_vs["consumo_proyectado"],
                              marker_color="#60A5FA",
                              hovertemplate="<b>%{x}</b><br>Proyectado: %{y:.1f}<extra></extra>"))
        fig3.add_trace(go.Bar(name="Orden actual", x=df_vs["lbl"], y=df_vs["orden_ub"],
                              marker_color="#34D399",
                              hovertemplate="<b>%{x}</b><br>Pedido: %{y:.1f}<extra></extra>"))
        fig3.update_layout(
            barmode="group",
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            font_color="#E5E7EB", xaxis_tickangle=-40,
            legend=dict(orientation="h", y=1.08),
            margin=dict(t=30,b=10),
        )
        st.plotly_chart(fig3, use_container_width=True)

    # Vista detallada: resumen por sucursal expandible
    if vista == "🔍 Detallada":
        st.markdown("---")
        st.markdown('<div class="sec">🏪 Detalle por sucursal</div>', unsafe_allow_html=True)
        for suc in sorted(af["sucursal"].unique()):
            af_s     = af[af["sucursal"] == suc]
            n_crit_s = len(af_s[af_s["tipo_alerta"].isin(["QUIEBRE","NO_PEDIDO"])])
            icono    = "🔴" if n_crit_s > 0 else "🟡"
            with st.expander(f"{icono} {suc} — {len(af_s)} alerta(s)"):
                col_o, col_a = st.columns(2)
                with col_o:
                    st.markdown("**Orden enviada**")
                    o_suc = ord_df[ord_df["sucursal"]==suc].merge(
                        ing_df[["ingrediente_id","nombre","proveedor","formato_compra"]],
                        on="ingrediente_id", how="left")
                    o_suc["nombre"]    = o_suc["nombre"].fillna(o_suc["ingrediente_id"])
                    o_suc["proveedor"] = o_suc["proveedor"].fillna("Desconocido")
                    st.dataframe(
                        o_suc[["nombre","formato_compra","cantidad_formatos","proveedor"]]
                        .rename(columns={"nombre":"Ingrediente","formato_compra":"Formato",
                                         "cantidad_formatos":"Cant.","proveedor":"Proveedor"})
                        .sort_values("Ingrediente"),
                        use_container_width=True, hide_index=True)
                with col_a:
                    st.markdown("**Alertas**")
                    for _, row in af_s.iterrows():
                        t = row["tipo_alerta"]
                        if t in ("QUIEBRE","NO_PEDIDO"): st.error(f"**{t}** · {row['nombre']}: {row['mensaje']}")
                        elif t == "EXCESO":              st.warning(f"**{t}** · {row['nombre']}: {row['mensaje']}")
                        else:                            st.info(f"**{t}** · {row['nombre']}: {row['mensaje']}")



# ────────────────────────────────────────────────────────────────────────
# TAB 3 — PROVEEDORES
# ────────────────────────────────────────────────────────────────────────
with tab_proveedores:
    st.markdown('<div class="sec">📦 Pedido corregido agrupado por proveedor</div>',
                unsafe_allow_html=True)
    st.caption("Correcciones sugeridas. Úsalas como base para contactar a cada proveedor antes de confirmar la orden.")

    af_corr = af[af["tipo_alerta"] != "INGREDIENTE_DESCONOCIDO"].copy()

    if af_corr.empty:
        st.success("✅ No hay correcciones necesarias para ingredientes conocidos.")
    else:
        for prov in sorted(af_corr["proveedor"].unique()):
            ap          = af_corr[af_corr["proveedor"] == prov]
            n_crit_p    = len(ap[ap["tipo_alerta"].isin(["QUIEBRE","NO_PEDIDO"])])
            icono_p     = "🚨" if n_crit_p > 0 else "⚠️"
            estado_p    = f"{n_crit_p} crítica(s)" if n_crit_p else "solo excesos"

            with st.expander(f"{icono_p} {prov} — {len(ap)} corrección(es) · {estado_p}", expanded=n_crit_p > 0):
                filas = []
                for _, row in ap.iterrows():
                    t, oa, nec = row["tipo_alerta"], int(row["orden_formatos"]), int(row["necesidad_formatos"])
                    if   t == "NO_PEDIDO": accion = f"➕ AGREGAR {nec} fmt"
                    elif t == "QUIEBRE":  accion = f"⬆️ SUBIR de {oa} → {nec} fmt"
                    else:                 accion = f"⬇️ BAJAR de {oa} → {nec} fmt"

                    es_p = row["ingrediente_id"] in pereced_ids
                    nota = " ⚠️ perecedero" if es_p else ""
                    filas.append({
                        "Sucursal":           row["sucursal"],
                        "Ingrediente":        row["nombre"] + nota,
                        "Tipo":               t,
                        "Orden actual (fmt)": oa,
                        "Sugerido (fmt)":     nec,
                        "Diferencia":         nec - oa,
                        "Acción":             accion,
                    })

                df_p = pd.DataFrame(filas)

                def _cp(row):
                    if row["Tipo"] in ("QUIEBRE","NO_PEDIDO"):
                        return ["background:#FFCCCC;color:#7B0000;"]*len(row)
                    if row["Tipo"] == "EXCESO":
                        return ["background:#FFF9C4;color:#5C4B00;"]*len(row)
                    return [""]*len(row)

                st.dataframe(df_p.style.apply(_cp, axis=1), use_container_width=True, hide_index=True)

    # Ingredientes desconocidos (si los hay)
    af_desc = af[af["tipo_alerta"] == "INGREDIENTE_DESCONOCIDO"]
    if not af_desc.empty:
        st.markdown("---")
        st.markdown('<div class="sec">⚫ Ingredientes desconocidos</div>', unsafe_allow_html=True)
        st.caption("Estos IDs no existen en el catálogo. Verificar antes de confirmar la orden.")
        st.dataframe(
            af_desc[["sucursal","ingrediente_id","orden_formatos","mensaje"]]
            .rename(columns={"sucursal":"Sucursal","ingrediente_id":"ID en orden",
                             "orden_formatos":"Formatos","mensaje":"Mensaje"}),
            use_container_width=True, hide_index=True,
        )

    # Exportar siempre disponible en este tab
    st.markdown("---")
    st.markdown('<div class="sec">📥 Exportar</div>', unsafe_allow_html=True)

    # Generar ambos archivos ANTES de los botones
    csv_data = af.to_csv(index=False).encode("utf-8-sig")

    buf_excel = io.BytesIO()
    with pd.ExcelWriter(buf_excel, engine="openpyxl") as _w:
        af.to_excel(_w, index=False, sheet_name="Alertas")
        af.groupby(["sucursal","tipo_alerta"]).size().reset_index(name="n").to_excel(
            _w, index=False, sheet_name="Resumen")
        if not af_corr.empty:
            af_corr.to_excel(_w, index=False, sheet_name="Pedido corregido")
    buf_excel.seek(0)
    excel_data = buf_excel.getvalue()

    cc2, cx2 = st.columns(2)
    with cc2:
        st.download_button(
            label="⬇️ Descargar CSV",
            data=csv_data,
            file_name="alertas_barrio_pizza.csv",
            mime="text/csv",
            key="dl_csv",
            use_container_width=True,
        )
    with cx2:
        st.download_button(
            label="⬇️ Descargar Excel completo",
            data=excel_data,
            file_name="alertas_barrio_pizza.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="dl_excel",
            use_container_width=True,
        )


# ────────────────────────────────────────────────────────────────────────
# TAB 4 — ANOMALÍAS INTER-SUCURSAL
# ────────────────────────────────────────────────────────────────────────
with tab_anomalias:
    from utils.anomalias import detectar_anomalias

    st.markdown('<div class="sec">🔍 Detección de órdenes inusuales entre sucursales</div>',
                unsafe_allow_html=True)
    st.caption(
        "Compara lo que pide cada sucursal para cada ingrediente contra el promedio "
        "del resto. Si una sucursal pide significativamente más o menos que sus pares, "
        "aparece aquí como anomalía."
    )

    col_z, col_ms = st.columns(2)
    umbral_z   = col_z.slider("Sensibilidad (z-score)", 1.0, 3.0, 1.8, 0.1,
                               help="Menor = más sensible, más anomalías detectadas")
    min_suc    = col_ms.slider("Mín. sucursales para analizar", 2, 4, 3,
                               help="Cuántas sucursales deben pedir el ingrediente para comparar")

    anom_df = detectar_anomalias(ord_df, ing_df, umbral_z=umbral_z, min_sucursales=min_suc)

    if anom_df.empty:
        st.success("✅ No se detectaron órdenes inusuales con los parámetros actuales.")
    else:
        n_alto = len(anom_df[anom_df["tipo_anomalia"] == "ANOM_ALTO"])
        n_bajo = len(anom_df[anom_df["tipo_anomalia"] == "ANOM_BAJO"])

        ma, mb = st.columns(2)
        ma.metric("📈 Pedidos inusualmente ALTOS", n_alto,
                  delta="Verificar si es necesidad real o error", delta_color="inverse")
        mb.metric("📉 Pedidos inusualmente BAJOS", n_bajo,
                  delta="Verificar si el stock local justifica la diferencia", delta_color="off")

        st.markdown("---")

        # Gráfico de burbujas: z-score por ingrediente/sucursal
        import plotly.express as px
        anom_df["abs_z"] = anom_df["z_score"].abs()
        anom_df["color_tipo"] = anom_df["tipo_anomalia"].map(
            {"ANOM_ALTO": "#F97316", "ANOM_BAJO": "#6366F1"}
        )
        fig_anom = px.scatter(
            anom_df,
            x="nombre", y="sucursal",
            size="abs_z", color="tipo_anomalia",
            color_discrete_map={"ANOM_ALTO": "#F97316", "ANOM_BAJO": "#6366F1"},
            hover_data={"mensaje": True, "z_score": ":.2f",
                        "orden_formatos": True, "media_ub": ":.1f", "abs_z": False},
            labels={"nombre": "Ingrediente", "sucursal": "Sucursal",
                    "tipo_anomalia": "Tipo", "z_score": "Z-score"},
            title="Anomalías detectadas — tamaño = magnitud de la desviación",
        )
        fig_anom.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            font_color="#E5E7EB", margin=dict(t=40, b=10),
            xaxis_tickangle=-35,
        )
        st.plotly_chart(fig_anom, use_container_width=True)

        # Tarjetas por anomalía
        st.markdown("### Detalle de anomalías")
        for _, row in anom_df.iterrows():
            es_alto = row["tipo_anomalia"] == "ANOM_ALTO"
            icono   = "📈" if es_alto else "📉"
            per_txt = " · 🌿 perecedero" if row.get("es_perecedero") == "Si" else ""
            contenido = (
                f"**{icono} {row['tipo_anomalia']}** · {row['nombre']} — {row['sucursal']}{per_txt}\n\n"
                f"{row['mensaje']}\n\n"
                f"Z-score: **{row['z_score']:+.2f}** · "
                f"Pedido: **{row['orden_formatos']:.0f} fmt** · "
                f"Promedio grupo: **{row['media_ub']/ing_df.set_index('ingrediente_id')['unidad_base_por_formato'].get(row['ingrediente_id'], 1):.1f} fmt**"
            )
            if es_alto:
                st.warning(contenido)
            else:
                st.info(contenido)


# ────────────────────────────────────────────────────────────────────────
# TAB 5 — EDITOR DE ÓRDENES
# ────────────────────────────────────────────────────────────────────────
with tab_editor:
    st.markdown('<div class="sec">✏️ Cargar y editar órdenes de compra</div>',
                unsafe_allow_html=True)
    st.caption(
        "Sube un nuevo CSV de órdenes o edita las cantidades directamente en la tabla. "
        "Las alertas se recalculan al instante con los cambios."
    )

    # ── Upload ─────────────────────────────────────────────────────────
    st.markdown("#### 📂 Subir nuevo archivo de órdenes")
    uploaded = st.file_uploader(
        "Arrastra o selecciona un archivo CSV",
        type=["csv"],
        help="Formato esperado: sucursal, ingrediente_id, cantidad_formatos",
        key="upload_orden",
    )

    if uploaded is not None:
        try:
            orden_cargada = pd.read_csv(uploaded, encoding="utf-8-sig",
                                        dtype={"sucursal": str, "ingrediente_id": str,
                                               "cantidad_formatos": float})
            # Validar columnas mínimas
            cols_req = {"sucursal", "ingrediente_id", "cantidad_formatos"}
            if not cols_req.issubset(set(orden_cargada.columns)):
                st.error(f"❌ El archivo debe tener las columnas: {', '.join(cols_req)}")
            else:
                st.session_state["orden_editada"] = orden_cargada
                st.success(f"✅ Archivo cargado: {len(orden_cargada)} filas de {orden_cargada['sucursal'].nunique()} sucursal(es).")
        except Exception as e:
            st.error(f"❌ Error al leer el archivo: {e}")

    # ── Editor en vivo ─────────────────────────────────────────────────
    st.markdown("#### 🖊️ Editar cantidades directamente")
    st.caption("Modifica las cantidades en la tabla. Los cambios se reflejan en las alertas al presionar **Recalcular**.")

    # Usar orden editada si existe, si no la original
    orden_base = st.session_state.get("orden_editada", ord_df).copy()

    # Enriquecer con nombre para facilitar edición
    orden_display = orden_base.merge(
        ing_df[["ingrediente_id", "nombre", "formato_compra", "proveedor"]],
        on="ingrediente_id", how="left"
    )
    orden_display["nombre"] = orden_display["nombre"].fillna(orden_display["ingrediente_id"])

    orden_editada = st.data_editor(
        orden_display[["sucursal", "nombre", "formato_compra", "cantidad_formatos", "proveedor"]].rename(
            columns={"nombre": "Ingrediente", "formato_compra": "Formato",
                     "cantidad_formatos": "Cantidad (fmt)", "proveedor": "Proveedor",
                     "sucursal": "Sucursal"}
        ),
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        column_config={
            "Sucursal":       st.column_config.TextColumn(disabled=True),
            "Ingrediente":    st.column_config.TextColumn(disabled=True),
            "Formato":        st.column_config.TextColumn(disabled=True),
            "Proveedor":      st.column_config.TextColumn(disabled=True),
            "Cantidad (fmt)": st.column_config.NumberColumn(
                min_value=0, step=1, format="%d fmt",
                help="Modifica esta columna para ajustar la orden"
            ),
        },
        key="editor_tabla",
    )

    if st.button("🔄 Recalcular alertas con estos cambios", use_container_width=True, key="btn_recalc"):
        # Reconstruir orden_df con los cambios
        orden_nueva = orden_base.copy()
        orden_nueva["cantidad_formatos"] = orden_editada["Cantidad (fmt)"].values
        st.session_state["orden_editada"] = orden_nueva

        # Recalcular alertas
        from utils.alerts import generar_alertas as _ga
        nuevas_alertas = _ga(ing_df, datos["consumo"], datos["inventario"], orden_nueva)
        n_crit_nuevo = len(nuevas_alertas[nuevas_alertas["tipo_alerta"].isin(["QUIEBRE", "NO_PEDIDO"])])
        n_exc_nuevo  = len(nuevas_alertas[nuevas_alertas["tipo_alerta"] == "EXCESO"])

        st.success(f"✅ Recalculado: **{len(nuevas_alertas)}** alertas · {n_crit_nuevo} críticas · {n_exc_nuevo} excesos.")

        if not nuevas_alertas.empty:
            COLS_R = {"sucursal": "Sucursal", "nombre": "Ingrediente",
                      "tipo_alerta": "Tipo", "necesidad_formatos": "Necesidad",
                      "orden_formatos": "Orden", "diferencia": "Diferencia", "mensaje": "Mensaje"}
            st.dataframe(nuevas_alertas[list(COLS_R)].rename(columns=COLS_R),
                         use_container_width=True, hide_index=True)

    # ── Descargar plantilla ────────────────────────────────────────────
    st.markdown("---")
    st.markdown("#### 📋 Descargar plantilla de órdenes")
    plantilla = ord_df[["sucursal", "ingrediente_id", "cantidad_formatos"]].copy()
    st.download_button(
        "⬇️ Descargar plantilla CSV",
        data=plantilla.to_csv(index=False).encode("utf-8-sig"),
        file_name="plantilla_orden_compra.csv",
        mime="text/csv",
        key="dl_plantilla",
        use_container_width=True,
    )


# ────────────────────────────────────────────────────────────────────────
# TAB 6 — SEMÁFORO DE SALUD SEMANAL
# ────────────────────────────────────────────────────────────────────────
with tab_salud:

    st.markdown('<div class="sec">💚 Semáforo de salud semanal por sucursal</div>',
                unsafe_allow_html=True)
    st.caption(
        "Score de 0 a 100 basado en la calidad de las órdenes de compra. "
        "100 = orden perfecta sin alertas. Cada alerta penaliza según su severidad."
    )

    # Calcular score por sucursal
    # Penalizaciones: QUIEBRE=25, NO_PEDIDO=20, EXCESO=8, DESCONOCIDO=5
    PENALIDAD = {"QUIEBRE": 25, "NO_PEDIDO": 20, "EXCESO": 8, "INGREDIENTE_DESCONOCIDO": 5}

    scores = []
    todas_suc_salud = sorted(
        set(inv_df["sucursal"].unique()) |
        set(alertas_df["sucursal"].unique() if not alertas_df.empty else [])
    )

    for suc in todas_suc_salud:
        af_suc   = alertas_df[alertas_df["sucursal"] == suc]
        penalt   = sum(PENALIDAD.get(t, 0) for t in af_suc["tipo_alerta"])
        score    = max(0, 100 - penalt)
        n_items  = len(ord_df[ord_df["sucursal"] == suc])
        n_qbr_s  = len(af_suc[af_suc["tipo_alerta"] == "QUIEBRE"])
        n_nop_s  = len(af_suc[af_suc["tipo_alerta"] == "NO_PEDIDO"])
        n_exc_s  = len(af_suc[af_suc["tipo_alerta"] == "EXCESO"])

        if score >= 80:
            color = "#10B981"; semaforo = "🟢"; estado = "Saludable"
        elif score >= 50:
            color = "#F59E0B"; semaforo = "🟡"; estado = "Con problemas"
        else:
            color = "#F43F5E"; semaforo = "🔴"; estado = "Crítico"

        scores.append({
            "sucursal": suc, "score": score, "color": color,
            "semaforo": semaforo, "estado": estado,
            "n_items": n_items, "n_qbr": n_qbr_s,
            "n_nop": n_nop_s, "n_exc": n_exc_s,
        })

    scores_df = pd.DataFrame(scores).sort_values("score", ascending=False)

    # ── Gauges ────────────────────────────────────────────────────────
    cols_gauge = st.columns(len(scores_df))
    for i, (_, row) in enumerate(scores_df.iterrows()):
        with cols_gauge[i]:
            fig_g = go.Figure(go.Indicator(
                mode="gauge+number",
                value=row["score"],
                number={"font": {"size": 28, "color": row["color"]}, "suffix": "pts"},
                gauge={
                    "axis": {"range": [0, 100], "tickfont": {"size": 9, "color": "#6B7280"}},
                    "bar": {"color": row["color"], "thickness": 0.25},
                    "bgcolor": "#1C1C28",
                    "borderwidth": 0,
                    "steps": [
                        {"range": [0, 50],  "color": "#2D0A14"},
                        {"range": [50, 80], "color": "#2D2000"},
                        {"range": [80, 100],"color": "#002B1A"},
                    ],
                    "threshold": {
                        "line": {"color": row["color"], "width": 3},
                        "thickness": 0.8,
                        "value": row["score"],
                    },
                },
                title={"text": f"<b>{row['sucursal']}</b><br><span style='font-size:12px;color:{row['color']}'>{row['semaforo']} {row['estado']}</span>",
                       "font": {"size": 13, "color": "#E5E7EB"}},
            ))
            fig_g.update_layout(
                height=220, margin=dict(t=60, b=10, l=20, r=20),
                paper_bgcolor="rgba(0,0,0,0)", font_color="#E5E7EB",
            )
            st.plotly_chart(fig_g, use_container_width=True)

    st.markdown("---")

    # ── Tabla resumen de scores ───────────────────────────────────────
    st.markdown("#### Desglose de penalizaciones")
    st.caption("Penalizaciones: QUIEBRE −25 · NO PEDIDO −20 · EXCESO −8 · DESCONOCIDO −5")

    tbl_scores = scores_df[["semaforo","sucursal","score","estado","n_qbr","n_nop","n_exc"]].copy()
    tbl_scores.columns = ["","Sucursal","Score","Estado","Quiebres","No pedidos","Excesos"]

    def _color_score(row):
        s = row["Score"]
        if s >= 80: return [""] * len(row)
        if s >= 50: return ["background:#2D2000;color:#FDE68A;"] * len(row)
        return ["background:#2D0A14;color:#FDA4AF;"] * len(row)

    st.dataframe(
        tbl_scores.style.apply(_color_score, axis=1),
        use_container_width=True, hide_index=True,
    )

    # ── Gráfico de barras del score ───────────────────────────────────
    fig_score = go.Figure(go.Bar(
        x=scores_df["sucursal"],
        y=scores_df["score"],
        marker_color=scores_df["color"],
        text=scores_df["score"].astype(str) + " pts",
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>Score: %{y}/100<extra></extra>",
    ))
    fig_score.add_hline(y=80, line_dash="dot", line_color="#10B981",
                         annotation_text="Saludable (80)", annotation_position="right",
                         opacity=0.6)
    fig_score.add_hline(y=50, line_dash="dot", line_color="#F59E0B",
                         annotation_text="Mínimo aceptable (50)", annotation_position="right",
                         opacity=0.6)
    fig_score.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font_color="#E5E7EB", yaxis_range=[0, 115],
        margin=dict(t=20, b=10), showlegend=False,
    )
    st.plotly_chart(fig_score, use_container_width=True)


# ────────────────────────────────────────────────────────────────────────
# TAB 7 — ASISTENTE IA
# ────────────────────────────────────────────────────────────────────────
with tab_chat:
    from utils.ai_chat import responder_pregunta

    st.markdown('<div class="sec">🤖 Consulta los datos en lenguaje natural</div>',
                unsafe_allow_html=True)
    st.caption(
        "Funciona sin API key usando análisis de reglas. "
        "Con `OPENAI_API_KEY` o `ANTHROPIC_API_KEY` en un archivo `.env` las respuestas son mucho más ricas."
    )

    def _ctx(df: pd.DataFrame) -> str:
        if df.empty:
            return "No hay alertas."
        lines = [f"Total alertas: {len(df)}"]
        for t in ["QUIEBRE","NO_PEDIDO","EXCESO","INGREDIENTE_DESCONOCIDO"]:
            sub = df[df["tipo_alerta"] == t]
            if not sub.empty:
                lines.append(f"\n{t} ({len(sub)}):")
                for _, r in sub.iterrows():
                    lines.append(f"  - {r['sucursal']} | {r['nombre']} | {r['mensaje']}")
        return "\n".join(lines)

    ctx_ia = _ctx(alertas_df)

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Sugerencias rápidas
    st.markdown("**Preguntas frecuentes:**")
    sugs = [
        "¿Qué sucursal tiene más riesgo de quiebre?",
        "¿Qué ingredientes se olvidaron pedir?",
        "¿Dónde se está pidiendo demasiado?",
        "Dame un resumen ejecutivo de las alertas",
    ]
    sg_cols = st.columns(len(sugs))
    for i, sg in enumerate(sugs):
        if sg_cols[i].button(sg, key=f"sg_{i}", use_container_width=True):
            st.session_state.chat_history.append({"role":"user","content":sg})
            with st.spinner("Pensando..."):
                resp = responder_pregunta(sg, ctx_ia, st.session_state.chat_history[:-1])
            st.session_state.chat_history.append({"role":"assistant","content":resp})
            st.rerun()

    st.markdown("")

    # Historial
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Botón limpiar historial
    if st.session_state.chat_history:
        if st.button("🗑️ Limpiar conversación", key="clear_chat"):
            st.session_state.chat_history = []
            st.rerun()

    # Input libre
    pregunta = st.chat_input("Ej: ¿Qué sucursal tiene más riesgo de quiebre?")
    if pregunta:
        st.session_state.chat_history.append({"role":"user","content":pregunta})
        with st.chat_message("user"):
            st.markdown(pregunta)
        with st.chat_message("assistant"):
            with st.spinner("Pensando..."):
                respuesta = responder_pregunta(pregunta, ctx_ia, st.session_state.chat_history[:-1])
            st.markdown(respuesta)
        st.session_state.chat_history.append({"role":"assistant","content":respuesta})

# ── Footer ─────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("🍕 Barrio Pizza · Dashboard de Revisión de Órdenes · Generado automáticamente")
