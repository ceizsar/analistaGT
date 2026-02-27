import json
import pathlib
import streamlit as st
import plotly.graph_objects as go

# ─────────────────────────────────────────────
# Configuración de página
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="AnalistaGT · Transparencia Judicial",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# Paleta de colores ideológicos
# ─────────────────────────────────────────────
COLORES_POSTURA: dict[str, str] = {
    "institucionalista": "#1E88E5",
    "garantista": "#43A047",
    "conservador": "#E53935",
    "progresista": "#8E24AA",
    "independiente": "#00ACC1",
    "liberal": "#FFB300",
}
COLOR_FALLBACK = "#FB8C00"


def color_postura(etiqueta: str) -> str:
    """Retorna el color hex para una categoría de postura."""
    for clave, color in COLORES_POSTURA.items():
        if clave in etiqueta.lower():
            return color
    return COLOR_FALLBACK


# ─────────────────────────────────────────────
# Carga de sesiones desde /data
# ─────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def cargar_sesiones() -> dict[str, dict]:
    """Escanea ./data/*.json y retorna {titulo: datos}."""
    data_dir = pathlib.Path(__file__).parent / "data"
    sesiones: dict[str, dict] = {}
    if not data_dir.exists():
        return sesiones
    for archivo in sorted(data_dir.glob("*.json")):
        try:
            datos = json.loads(archivo.read_text(encoding="utf-8"))
            titulo = datos.get("metadata", {}).get("titulo", archivo.stem)
            sesiones[titulo] = datos
        except Exception:
            pass
    return sesiones


# ─────────────────────────────────────────────
# Inicialización del estado de la sesión
# ─────────────────────────────────────────────
if "start_seconds" not in st.session_state:
    st.session_state["start_seconds"] = 0
if "candidato_seleccionado" not in st.session_state:
    st.session_state["candidato_seleccionado"] = None


# ─────────────────────────────────────────────
# Componentes de UI
# ─────────────────────────────────────────────
def render_reproductor(video_id: str, start: int = 0) -> None:
    """Embebe el reproductor de YouTube con timestamp."""
    # Validación simple: evitar IDs placeholder
    if not video_id or video_id.upper().startswith("ID_"):
        st.info("⚠️ El `video_id` en este JSON es un placeholder. Reemplázalo con el ID real de YouTube.")
        st.markdown(
            """
            <div style='background:#1A1F2E;border-radius:12px;height:360px;
                        display:flex;align-items:center;justify-content:center;
                        color:#555;font-size:1.2rem;'>
                🎬 Video no disponible (ID placeholder)
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    embed_url = (
        f"https://www.youtube.com/embed/{video_id}"
        f"?start={start}&rel=0&modestbranding=1"
    )
    st.components.v1.iframe(embed_url, height=400)


def render_grafica_probabilidades(candidato: dict) -> None:
    """Genera gráfica horizontal de barras con probabilidades."""
    probs: dict = candidato.get("probabilidades", {})
    if not probs:
        return

    etiquetas = list(probs.keys())
    valores = [v * 100 for v in probs.values()]
    colores = [color_postura(k) for k in etiquetas]

    fig = go.Figure(
        go.Bar(
            x=valores,
            y=etiquetas,
            orientation="h",
            marker_color=colores,
            text=[f"{v:.0f}%" for v in valores],
            textposition="auto",
            hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(
        xaxis=dict(range=[0, 100], ticksuffix="%", showgrid=False),
        yaxis=dict(showgrid=False),
        margin=dict(l=0, r=0, t=10, b=0),
        height=max(80 + len(etiquetas) * 40, 140),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#FAFAFA"),
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_thumbnail(video_id: str, nombre: str) -> None:
    """Muestra la miniatura del video o un placeholder."""
    if not video_id or video_id.upper().startswith("ID_"):
        st.markdown(
            f"""
            <div style='background:#1A1F2E;border-radius:8px;height:120px;
                        display:flex;align-items:center;justify-content:center;
                        color:#555;font-size:0.85rem;margin-bottom:8px;'>
                👤 {nombre}
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        thumb_url = f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
        st.image(thumb_url, use_container_width=True)


def render_card_candidato(candidato: dict, video_id: str, idx: int) -> None:
    """Renderiza la card completa de un candidato."""
    nombre = candidato.get("nombre", "Sin nombre")
    timestamp = candidato.get("timestamp", "00:00:00")
    segundos = candidato.get("segundos_inicio", 0)
    postura = candidato.get("postura_categoria", "—")
    perfil = candidato.get("perfil_especifico", "")
    cita = candidato.get("cita_referencia", "")
    color = color_postura(postura)

    es_activo = st.session_state["candidato_seleccionado"] == idx

    with st.container():
        # Contenedor visual de la card
        st.markdown(
            f"""
            <div style='
                border:2px solid {color if es_activo else "#2A2F42"};
                border-radius:12px;padding:16px;margin-bottom:8px;
                background:{"#1A2035" if es_activo else "#12151E"};
                transition:all 0.2s;'>

                <div style='margin-bottom:8px;'>
            """,
            unsafe_allow_html=True,
        )
        render_thumbnail(video_id, nombre)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(f"**{nombre}**")
        st.markdown(
            f"<span style='background:{color};color:#fff;padding:3px 8px;"
            f"border-radius:4px;font-size:0.75rem;'>{postura}</span>",
            unsafe_allow_html=True,
        )
        if perfil:
            st.caption(perfil)
        if cita:
            st.markdown(f"> _{cita}_")

        render_grafica_probabilidades(candidato)

        # Botón de navegación al timestamp
        if st.button(
            f"▶ Ver en {timestamp}",
            key=f"btn_candidato_{idx}",
            use_container_width=True,
            type="primary" if es_activo else "secondary",
        ):
            st.session_state["start_seconds"] = segundos
            st.session_state["candidato_seleccionado"] = idx
            st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# CSS personalizado
# ─────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* Ocultar el menú de hamburguesa de Streamlit */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Cards sin padding extra */
    .block-container {padding-top: 1.5rem;}

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: #0E1117;
        border-right: 1px solid #1A1F2E;
    }

    /* Botones */
    div[data-testid="stButton"] button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.15s;
    }

    /* Blockquote (citas) */
    blockquote {
        border-left: 3px solid #1E88E5;
        padding-left: 12px;
        color: #9AA3B7;
        font-style: italic;
        font-size: 0.9rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ─────────────────────────────────────────────
# Layout principal
# ─────────────────────────────────────────────
def main() -> None:
    sesiones = cargar_sesiones()

    # ── Sidebar ──────────────────────────────
    with st.sidebar:
        st.markdown(
            """
            <div style='text-align:center;padding:12px 0 20px;'>
                <span style='font-size:2rem;'>⚖️</span><br>
                <strong style='font-size:1.1rem;'>AnalistaGT</strong><br>
                <small style='color:#555;'>Transparencia Judicial</small>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if not sesiones:
            st.warning(
                "No se encontraron sesiones.\n\n"
                "Agrega archivos `.json` en la carpeta `/data/`."
            )
            st.stop()

        titulos = list(sesiones.keys())
        titulo_elegido = st.selectbox(
            "Sesión / Video",
            options=titulos,
            index=0,
            help="Cada archivo .json en /data/ genera una opción aquí.",
        )

        sesion = sesiones[titulo_elegido]
        meta = sesion.get("metadata", {})
        candidatos = sesion.get("analisis_candidatos", [])

        st.markdown("---")
        st.markdown(f"**Organismo:** {meta.get('organismo', '—')}")
        st.markdown(f"**Fecha:** {meta.get('fecha', '—')}")
        st.markdown(
            f"**Candidatos:** <span style='background:#1E3A5F;padding:2px 8px;"
            f"border-radius:4px;'>{len(candidatos)}</span>",
            unsafe_allow_html=True,
        )

        st.markdown("---")
        st.caption("Haz clic en **▶ Ver en HH:MM:SS** dentro de cada card para saltar al momento exacto en el video.")

    # ── Área principal ────────────────────────
    video_id: str = sesion.get("video_id", "")

    # Header de la sesión
    st.markdown(
        f"<h1 style='margin-bottom:4px;'>{titulo_elegido}</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<p style='color:#555;margin-bottom:20px;'>"
        f"{meta.get('organismo', '')} · {meta.get('fecha', '')}"
        f"</p>",
        unsafe_allow_html=True,
    )

    # Reproductor
    render_reproductor(video_id, st.session_state["start_seconds"])

    st.markdown("---")

    # Galería de candidatos
    if not candidatos:
        st.info("Este JSON no contiene candidatos en `analisis_candidatos`.")
        return

    n_candidatos = len(candidatos)
    cols_por_fila = 3
    st.markdown(
        f"### Candidatos ({n_candidatos})"
        f"<span style='color:#555;font-size:0.85rem;font-weight:normal;'>"
        f" · Haz clic en un candidato para saltar al momento en el video"
        f"</span>",
        unsafe_allow_html=True,
    )

    # Grid responsive
    for fila_inicio in range(0, n_candidatos, cols_por_fila):
        cols = st.columns(cols_por_fila, gap="medium")
        for col_idx, candidato_idx in enumerate(
            range(fila_inicio, min(fila_inicio + cols_por_fila, n_candidatos))
        ):
            with cols[col_idx]:
                render_card_candidato(
                    candidatos[candidato_idx], video_id, candidato_idx
                )


if __name__ == "__main__":
    main()
