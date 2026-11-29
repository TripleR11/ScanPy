"""Interfaz web: Analizador de Código Fuente asistido por LLM local.

Diseño orientado a desarrolladores: dashboard técnico, limpio, interactivo y
con personalidad. No lineal: métricas arriba, detalle por pestañas, código
con anotaciones y exportación de reporte.
"""

import json

import streamlit as st

from config import MODELO, OLLAMA_URL
from src.report import generar_reporte

st.set_page_config(
    page_title="ScanPy · Analizador de Código Python",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# CSS: personalidad técnica, tema oscuro, acentos nítidos
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Inter:wght@400;500;600;700&display=swap');

    :root {
        --bg: #0a0e17;
        --surface: #111827;
        --surface-hover: #161e2e;
        --border: #1f2937;
        --border-focus: #06b6d4;
        --text: #e5e7eb;
        --text-muted: #94a3b8;
        --accent-cyan: #06b6d4;
        --accent-amber: #f59e0b;
        --accent-red: #ef4444;
        --accent-green: #10b981;
        --accent-purple: #a855f7;
    }

    .stApp {
        background: var(--bg);
        color: var(--text);
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
    }

    /* Ocultar elementos por defecto de Streamlit que rompen el diseño */
    header[data-testid="stHeader"] { display: none !important; }
    footer { display: none !important; }
    .stDeployButton { display: none !important; }

    /* Sidebar más estrecha y oscura */
    section[data-testid="stSidebar"] {
        background: #0f172a !important;
        border-right: 1px solid var(--border);
    }
    section[data-testid="stSidebar"] .stMarkdown,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stSelectbox label,
    section[data-testid="stSidebar"] .stSlider label {
        color: var(--text) !important;
    }

    /* Inputs y text areas */
    .stTextArea textarea {
        background: #0b1120 !important;
        border: 1px solid var(--border) !important;
        color: var(--text) !important;
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 13px !important;
        line-height: 1.6 !important;
        border-radius: 8px !important;
    }
    .stTextArea textarea:focus {
        border-color: var(--border-focus) !important;
        box-shadow: 0 0 0 1px var(--border-focus) !important;
    }

    /* Botón principal */
    .stButton > button {
        background: linear-gradient(135deg, var(--accent-cyan), #0891b2);
        color: #00151a;
        border: none;
        border-radius: 8px;
        font-weight: 700;
        font-family: 'Inter', sans-serif;
        font-size: 14px;
        padding: 0.75rem 1.5rem;
        width: 100%;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 0 20px rgba(6, 182, 212, 0.25);
    }
    .stButton > button:active {
        transform: translateY(0);
    }

    /* Tarjetas */
    .card {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 1.25rem;
        margin-bottom: 1rem;
        transition: border 0.2s;
    }
    .card:hover {
        border-color: var(--border-focus);
    }
    .card-header {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        margin-bottom: 0.75rem;
        font-size: 0.85rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: var(--text-muted);
    }
    .card-title {
        font-size: 1.1rem;
        font-weight: 700;
        margin: 0 0 0.75rem 0;
        color: var(--text);
    }

    /* Badges de severidad */
    .badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }
    .badge-alta { background: rgba(239, 68, 68, 0.15); color: var(--accent-red); border: 1px solid rgba(239, 68, 68, 0.3); }
    .badge-media { background: rgba(245, 158, 11, 0.15); color: var(--accent-amber); border: 1px solid rgba(245, 158, 11, 0.3); }
    .badge-baja { background: rgba(16, 185, 129, 0.15); color: var(--accent-green); border: 1px solid rgba(16, 185, 129, 0.3); }

    /* Métricas */
    div[data-testid="stMetric"] {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 1rem;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        font-size: 1.75rem;
        font-weight: 700;
        color: var(--accent-cyan);
        font-family: 'JetBrains Mono', monospace;
    }
    div[data-testid="stMetric"] [data-testid="stMetricLabel"] {
        color: var(--text-muted);
        font-size: 0.85rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* Hallazgos (filas de error / mala práctica) */
    .finding {
        background: var(--surface);
        border: 1px solid var(--border);
        border-left: 3px solid var(--border);
        border-radius: 0 8px 8px 0;
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
        cursor: pointer;
        transition: all 0.15s;
    }
    .finding:hover {
        border-left-color: var(--accent-cyan);
        background: var(--surface-hover);
    }
    .finding-alta { border-left-color: var(--accent-red); }
    .finding-media { border-left-color: var(--accent-amber); }
    .finding-baja { border-left-color: var(--accent-green); }
    .finding-header {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin-bottom: 0.35rem;
    }
    .finding-linea {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        color: var(--text-muted);
        background: #0b1120;
        padding: 2px 8px;
        border-radius: 4px;
    }
    .finding-desc {
        font-size: 13.5px;
        color: var(--text);
        margin: 0 0 0.5rem 0;
    }
    .finding-origen {
        font-size: 10px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: var(--text-muted);
        font-weight: 700;
    }
    .finding-sugerencia {
        font-size: 12.5px;
        color: var(--text-muted);
        margin-top: 0.35rem;
        padding-left: 1rem;
        border-left: 2px solid var(--border);
    }

    /* Estado vacío */
    .empty-state {
        text-align: center;
        padding: 4rem 2rem;
        color: var(--text-muted);
    }
    .empty-state h2 {
        color: var(--text);
        margin-bottom: 0.5rem;
        font-weight: 700;
    }

    /* Header principal */
    .app-header {
        background: linear-gradient(135deg, rgba(6, 182, 212, 0.10), rgba(168, 85, 247, 0.05));
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1.5rem 2rem;
        margin-bottom: 1.5rem;
        display: flex;
        align-items: center;
        gap: 1rem;
    }
    .app-header h1 {
        margin: 0;
        font-size: 1.5rem;
        font-weight: 800;
        letter-spacing: -0.02em;
    }
    .app-header p {
        margin: 0.25rem 0 0 0;
        color: var(--text-muted);
        font-size: 0.9rem;
    }
    .tech-tags {
        display: flex;
        gap: 0.5rem;
        margin-left: auto;
    }
    .tech-tag {
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        padding: 4px 10px;
        border-radius: 6px;
        border: 1px solid rgba(6, 182, 212, 0.3);
        color: var(--accent-cyan);
        background: rgba(6, 182, 212, 0.1);
    }

    /* Sección de código anotado */
    .code-block {
        background: #0b1120;
        border: 1px solid var(--border);
        border-radius: 8px;
        overflow: hidden;
        font-family: 'JetBrains Mono', monospace;
        font-size: 12.5px;
        line-height: 1.5;
    }
    .code-line {
        display: flex;
        padding: 4px 12px;
        border-bottom: 1px solid #162135;
    }
    .code-line:last-child { border-bottom: none; }
    .code-line-number {
        width: 40px;
        color: #334155;
        user-select: none;
        text-align: right;
        padding-right: 12px;
    }
    .code-content { flex: 1; color: #cbd5e1; }

    /* Tag de origen */
    .tag-origen {
        font-size: 10px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        padding: 1px 6px;
        border-radius: 4px;
        margin-left: 0.5rem;
    }
    .tag-estatico { background: rgba(6, 182, 212, 0.15); color: var(--accent-cyan); border: 1px solid rgba(6, 182, 212, 0.3); }
    .tag-llm { background: rgba(168, 85, 247, 0.15); color: var(--accent-purple); border: 1px solid rgba(168, 85, 247, 0.3); }

    /* Scrollbar */
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: var(--bg); }
    ::-webkit-scrollbar-thumb { background: #334155; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--border-focus); }

    /* Tabs personalizados */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background: var(--surface);
        border-bottom: 1px solid var(--border);
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        color: var(--text-muted);
        border: none;
        border-bottom: 2px solid transparent;
        padding: 0.75rem 1.25rem;
        font-weight: 600;
        font-size: 0.9rem;
        transition: all 0.2s;
    }
    .stTabs [data-baseweb="tab"][aria-selected="true"] {
        color: var(--accent-cyan);
        border-bottom: 2px solid var(--accent-cyan);
        background: rgba(6, 182, 212, 0.05);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
SEVERIDAD_COLOR = {
    "alta": "var(--accent-red)",
    "media": "var(--accent-amber)",
    "baja": "var(--accent-green)",
}

SEVERIDAD_EMOJI = {
    "alta": "🔴",
    "media": "🟡",
    "baja": "🟢",
}

ORIGEN_TAG = {
    "estatico": "tag-estatico",
    "llm": "tag-llm",
}

def badge_html(severidad: str) -> str:
    clave = str(severidad).lower() if severidad else "baja"
    return f'<span class="badge badge-{clave}">{SEVERIDAD_EMOJI.get(clave, "●")} {clave.upper()}</span>'

def origen_tag(origen: str) -> str:
    clase = ORIGEN_TAG.get(origen, "tag-estatico")
    texto = "ESTÁTICO" if origen == "estatico" else "LLM"
    return f'<span class="tag-origen {clase}">{texto}</span>'

# ---------------------------------------------------------------------------
# Estado de sesión
# ---------------------------------------------------------------------------
if "reporte" not in st.session_state:
    st.session_state.reporte = None
if "codigo_analizado" not in st.session_state:
    st.session_state.codigo_analizado = ""

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="app-header">
        <div>
            <h1>🔍 ScanPy</h1>
            <p>Analizador híbrido de código Python: análisis estático + LLM local (Ollama).
            Detecta errores, malas prácticas y estima autoría por IA. Todo offline.</p>
        </div>
        <div class="tech-tags">
            <span class="tech-tag">LLM Local</span>
            <span class="tech-tag">100% Offline</span>
            <span class="tech-tag">Modelo: {MODELO}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar: entrada y configuración
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### ⌨️ Entrada de código")

    archivo = st.file_uploader("Subir archivo .py", type=["py"], key="uploader")
    codigo_subido = archivo.read().decode("utf-8") if archivo else ""

    codigo = st.text_area(
        "Pega el código Python aquí",
        value=codigo_subido,
        height=320,
        placeholder="def ejemplo():\n    pass",
        key="codigo_input",
    )

    lineas_codigo = len([l for l in codigo.splitlines() if l.strip()])
    st.caption(f"{lineas_codigo} líneas de código")

    st.divider()

    st.markdown("### ⚙️ Configuración rápida")
    umbral_complejidad = st.slider(
        "Umbral complejidad ciclomática",
        min_value=5, max_value=20, value=10,
        help="Funciones con complejidad superior se marcan como mala práctica.",
    )
    umbral_funcion = st.slider(
        "Umbral longitud de función (líneas)",
        min_value=15, max_value=100, value=30,
    )

    st.divider()

    analizar = st.button("▶ Ejecutar análisis", type="primary", use_container_width=True)

    st.caption(f"Motor LLM: `{MODELO}`")
    st.caption(f"Ollama: `{OLLAMA_URL}`")

# ---------------------------------------------------------------------------
# Ejecución
# ---------------------------------------------------------------------------
if analizar:
    if not codigo or not codigo.strip():
        st.error("⚠ El código está vacío. Pega código o sube un archivo .py.")
    else:
        with st.spinner("⚙ Ejecutando pipeline: estático → heurísticas → LLM local..."):
            reporte = generar_reporte(codigo)
        st.session_state.reporte = reporte
        st.session_state.codigo_analizado = codigo

reporte = st.session_state.reporte

# ---------------------------------------------------------------------------
# Estado vacío
# ---------------------------------------------------------------------------
if reporte is None or "error" in reporte:
    if reporte and "error" in reporte:
        st.error(f"⚠ {reporte['error']}")
    st.markdown(
        """
        <div class="empty-state">
            <h2>Listo para analizar</h2>
            <p>Pega código Python en la barra lateral, ajusta los umbrales si lo deseas
            y presiona <strong>Ejecutar análisis</strong>.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()

if reporte.get("truncado"):
    st.warning(
        "El código superó el límite de 300 líneas y fue truncado para el análisis."
    )

# ---------------------------------------------------------------------------
# Dashboard principal: métricas
# ---------------------------------------------------------------------------
resumen = reporte["resumen_severidad"]
total_hallazgos = resumen["alta"] + resumen["media"] + resumen["baja"]

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("🔴 Alta", resumen["alta"])
m2.metric("🟡 Media", resumen["media"])
m3.metric("🟢 Baja", resumen["baja"])
m4.metric("🤖 Prob. IA", f"{reporte['probabilidad_ia']}%")
m5.metric("📄 Total", total_hallazgos)

st.divider()

# ---------------------------------------------------------------------------
# Pestañas de resultados
# ---------------------------------------------------------------------------
tab_resumen, tab_ia, tab_errores, tab_practicas, tab_codigo = st.tabs(
    [
        "📊 Resumen ejecutivo",
        "🤖 Detección de IA",
        "🐞 Errores",
        "🧹 Malas prácticas",
        "💻 Código anotado",
    ]
)

# ---- Resumen ejecutivo ----
with tab_resumen:
    st.markdown("### Hallazgos por severidad")

    import altair as alt

    datos_grafico = [
        {"severidad": "Alta", "cantidad": resumen["alta"], "color": "#ef4444"},
        {"severidad": "Media", "cantidad": resumen["media"], "color": "#f59e0b"},
        {"severidad": "Baja", "cantidad": resumen["baja"], "color": "#10b981"},
    ]
    grafico = (
        alt.Chart(alt.Data(values=datos_grafico))
        .mark_bar(cornerRadius=4)
        .encode(
            x=alt.X("severidad:N", sort=["Baja", "Media", "Alta"], title=None),
            y=alt.Y("cantidad:Q", title="Cantidad"),
            color=alt.Color("color:N", scale=None, legend=None),
        )
        .properties(height=200)
    )
    st.altair_chart(grafico, use_container_width=True)

    col_izq, col_der = st.columns(2)
    with col_izq:
        st.markdown("#### 🐞 Errores encontrados")
        n_errores = len(reporte["errores"])
        if n_errores:
            altos = sum(1 for e in reporte["errores"] if e.get("severidad") == "alta")
            st.metric("Total", n_errores)
            st.metric("Severidad alta", altos)
        else:
            st.success("✅ Sin errores detectados.")
    with col_der:
        st.markdown("#### 🧹 Malas prácticas encontradas")
        n_mp = len(reporte["malas_practicas"])
        if n_mp:
            principios = {m.get("principio_vulnerado", "—") for m in reporte["malas_practicas"]}
            st.metric("Total", n_mp)
            st.metric("Principios vulnerados", len(principios))
        else:
            st.success("✅ Sin malas prácticas detectadas.")

    st.markdown("#### 🤖 Estimación de autoría por IA")
    prob = reporte["probabilidad_ia"]
    conf = reporte.get("nivel_confianza_ia", "medio")
    st.progress(min(max(int(prob), 0), 100) / 100)
    st.caption(f"Probabilidad: {prob}% · Confianza: {conf}")
    st.caption("Estimación basada en indicadores, no un veredicto definitivo.")

# ---- Detección de IA ----
with tab_ia:
    prob = reporte["probabilidad_ia"]
    conf = reporte.get("nivel_confianza_ia", "medio")

    col_a, col_b = st.columns([1, 2])
    with col_a:
        st.markdown("#### Probabilidad estimada")
        st.markdown(
            f"""
            <div style="font-size: 3rem; font-weight: 800; font-family: 'JetBrains Mono', monospace;
                        color: var(--accent-cyan); line-height: 1;">
                {prob}%
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(min(max(int(prob), 0), 100) / 100)
        st.caption(f"Nivel de confianza: `{conf.upper()}`")

    with col_b:
        st.markdown("#### Justificación del modelo")
        if reporte.get("resumen_ia"):
            st.markdown(
                f'<div class="card"><div class="card-title">Resumen LLM</div>'
                f'{reporte["resumen_ia"]}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.info("El modelo no proporcionó un resumen explícito.")

    st.markdown("#### Evidencias consideradas")
    evidencias = reporte.get("justificacion_ia", [])
    if evidencias:
        for e in evidencias:
            st.markdown(f'<div class="finding"><div class="finding-desc">{e}</div></div>', unsafe_allow_html=True)
    else:
        st.info("No se registraron evidencias específicas.")

    st.caption(
        "Esta es una **estimación basada en indicadores**, no un veredicto definitivo sobre la autoría del código."
    )

# ---- Errores ----
with tab_errores:
    errores = reporte["errores"]
    st.markdown(f"### 🐞 Errores ({len(errores)})")

    if errores:
        # Filtro por severidad
        filtro = st.multiselect(
            "Filtrar por severidad",
            options=["alta", "media", "baja"],
            default=["alta", "media", "baja"],
            format_func=lambda x: f"{SEVERIDAD_EMOJI[x]} {x.upper()}",
        )
        filtrados = [e for e in errores if e.get("severidad") in filtro]

        for e in filtrados:
            sev = e.get("severidad", "baja")
            origen = e.get("origen", "estatico")
            st.markdown(
                f"""
                <div class="finding finding-{sev}">
                    <div class="finding-header">
                        <span class="finding-linea">Línea {e.get('linea', '—')}</span>
                        {badge_html(sev)}
                        {origen_tag(origen)}
                    </div>
                    <div class="finding-desc">{e.get('descripcion', '')}</div>
                    <div class="finding-origen">Tipo: {e.get('tipo', '—')} · Origen: {origen}</div>
                    {f'<div class="finding-sugerencia"><strong>Sugerencia:</strong> {e.get("sugerencia_correccion", "")}</div>' if e.get("sugerencia_correccion") else ""}
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            '<div class="card"><div class="card-header">✅ Sin errores</div>'
            "No se detectaron errores de sintaxis, lógica o ejecución.</div>",
            unsafe_allow_html=True,
        )

# ---- Malas prácticas ----
with tab_practicas:
    malas_practicas = reporte["malas_practicas"]
    st.markdown(f"### 🧹 Malas prácticas ({len(malas_practicas)})")

    if malas_practicas:
        filtro = st.multiselect(
            "Filtrar por severidad",
            options=["alta", "media", "baja"],
            default=["alta", "media", "baja"],
            format_func=lambda x: f"{SEVERIDAD_EMOJI[x]} {x.upper()}",
            key="filtro_mp",
        )
        filtrados = [m for m in malas_practicas if m.get("severidad", "baja") in filtro]

        for m in filtrados:
            sev = m.get("severidad", "baja")
            origen = m.get("origen", "estatico")
            st.markdown(
                f"""
                <div class="finding finding-{sev}">
                    <div class="finding-header">
                        <span class="finding-linea">Línea {m.get('linea', '—')}</span>
                        {badge_html(sev)}
                        {origen_tag(origen)}
                    </div>
                    <div class="finding-desc">{m.get('descripcion', '')}</div>
                    <div class="finding-origen">Principio: {m.get('principio_vulnerado', '—')} · Origen: {origen}</div>
                    {f'<div class="finding-sugerencia"><strong>Propuesta de mejora:</strong> {m.get("propuesta_mejora", "")}</div>' if m.get("propuesta_mejora") else ""}
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.markdown(
            '<div class="card"><div class="card-header">✅ Sin malas prácticas</div>'
            "No se detectaron violaciones a principios de Clean Code / SOLID.</div>",
            unsafe_allow_html=True,
        )

# ---- Código anotado ----
with tab_codigo:
    st.markdown("### 💻 Código con anotaciones de hallazgos")

    lineas = st.session_state.codigo_analizado.splitlines()

    # Indexar hallazgos por línea
    hallazgos_por_linea = {}
    for e in reporte["errores"]:
        l = e.get("linea")
        if l and isinstance(l, int):
            hallazgos_por_linea.setdefault(l, []).append(("error", e))
    for m in reporte["malas_practicas"]:
        l = m.get("linea")
        if l and isinstance(l, int):
            hallazgos_por_linea.setdefault(l, []).append(("mala_practica", m))

    # Renderizar código con números de línea y marcas
    html_lineas = []
    for i, linea in enumerate(lineas, start=1):
        tiene_hallazgo = i in hallazgos_por_linea
        badge_linea = ""
        tooltip = ""
        if tiene_hallazgo:
            tipos = hallazgos_por_linea[i]
            emojis = []
            for tipo, item in tipos:
                sev = item.get("severidad", "baja")
                emojis.append(SEVERIDAD_EMOJI.get(sev, "●"))
            badge_linea = f'<span class="finding-linea" style="background: #1e293b; color: #f8fafc; font-weight: 700;">{" ".join(emojis)}</span>'
            tooltip = "title='{}'".format(" · ".join(f"{t.get('descripcion','')}" for _, t in tipos))
        else:
            badge_linea = f'<span class="finding-linea">{i}</span>'

        html_lineas.append(
            f'<div class="code-line" {tooltip}><div class="code-line-number">{badge_linea}</div>'
            f'<div class="code-content">{linea}</div></div>'
        )

    codigo_html = "\n".join(html_lineas)
    st.markdown(
        f'<div class="code-block">{codigo_html}</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Las líneas con emojis tienen hallazgos asociados. Pasa el cursor para ver la descripción."
    )

# ---------------------------------------------------------------------------
# Exportación
# ---------------------------------------------------------------------------
st.divider()
col_exp, _ = st.columns([1, 4])
with col_exp:
    st.download_button(
        "⬇ Descargar reporte completo (JSON)",
        data=json.dumps(reporte, ensure_ascii=False, indent=2),
        file_name="reporte_codaudit.json",
        mime="application/json",
        use_container_width=True,
    )
