"""Dashboard IDS — landing page "Resumen" (DASH-01, DASH-03, DASH-04).

Multipágina Streamlit (páginas auto-registradas desde ``dashboard/pages/``).
Este archivo es la entrada (página 1 = "Resumen") y también define el
sidebar global que las demás páginas comparten vía ``st.session_state``.

Arranque:

.. code-block:: text

    streamlit run dashboard/app.py \\
        --server.address=127.0.0.1 \\
        --server.port=8501

O, simultáneamente con el backend (uvicorn + streamlit en un solo
comando, ver ``run.py`` de Phase 1 D-05):

.. code-block:: text

    python run.py demo

Anti-drift (paper §VII, gate DASH-07): este módulo NO importa
``ids.inference``. Toda comunicación con el backend pasa por
``dashboard.api_client.IDSClient`` que hace HTTP contra ``127.0.0.1:8000``.
Esta separación es verificada por el test estático
``test_dashboard_package_does_not_import_ids_inference``.
"""
from __future__ import annotations

import os

import pandas as pd
import streamlit as st

from dashboard.api_client import APIConnectionError, APIValidationError, IDSClient
from dashboard.plots import attack_type_bar, risk_donut, timeseries_figure


# --------------------------------------------------------------- page config

st.set_page_config(
    page_title="IDS — Detección de amenazas LAN/WLAN",
    page_icon=None,  # sin emojis (CLAUDE.md §Communication)
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------------------- client cache

@st.cache_resource
def get_client(base_url: str) -> IDSClient:
    """IDSClient cacheado por sesión — evita abrir socket nuevo por rerun."""
    return IDSClient(base_url=base_url)


# --------------------------------------------------------------- sidebar global
# Los filtros se guardan en ``st.session_state`` para que las otras páginas
# (1_Alertas, 2_Historial) los consuman sin re-renderizarlos.

st.sidebar.title("Filtros globales")

default_base_url = os.getenv("IDS_API_BASE_URL", "http://127.0.0.1:8000")
base_url = st.sidebar.text_input(
    "URL del backend",
    value=default_base_url,
    help=(
        "FastAPI expuesto por ``python run.py demo`` (default: "
        "http://127.0.0.1:8000). Solo cambiar si corres el backend en "
        "otro host/puerto."
    ),
)

segment_filter = st.sidebar.radio(
    "Segmento",
    options=["Todos", "LAN", "WLAN"],
    index=0,
    horizontal=True,
)

# Opciones de tipo de ataque — subset canónico del paper §VI-E.
_KNOWN_ATTACK_TYPES = [
    "DoS",
    "PortScan",
    "Brute Force",
    "Web Attack",
    "Infiltration",
    "Botnet",
    "Deauth",
    "Evil Twin",
]
attack_filter = st.sidebar.multiselect(
    "Tipo de ataque",
    options=_KNOWN_ATTACK_TYPES,
    default=[],
    help=(
        "Filtra el historial por uno o más tipos de ataque. "
        "Vacío = sin filtro."
    ),
)

# Guardamos filtros en session_state para las otras páginas.
st.session_state["base_url"] = base_url
st.session_state["segment_filter"] = segment_filter
st.session_state["attack_filter"] = attack_filter


# --------------------------------------------------------------- main: Resumen

st.title("Resumen de actividad")
st.caption(
    "Sistema inteligente de detección de amenazas en LAN/WLAN — "
    "CRISP-DM Fase 6 Despliegue B · Paper IEEE §VI-F"
)

client = get_client(base_url)


def _fetch_recent_events(
    client: IDSClient,
    segment: str,
    attack_types: list[str],
) -> pd.DataFrame:
    """Pide los últimos eventos al backend y retorna DataFrame plano.

    El backend acepta solo 1 ``attack_type`` por query; si el filtro
    tiene múltiples valores se llama sin filtro y se filtra client-side
    (trade-off: menos roundtrips, más memoria local — aceptable para
    demo académica con <1k eventos).
    """
    seg_param = None if segment == "Todos" else segment
    page = client.events(
        segment=seg_param,
        page=1,
        page_size=500,
    )
    items = page.get("items", [])
    if not items:
        return pd.DataFrame()
    df = pd.DataFrame(items)
    if attack_types and "attack_type" in df.columns:
        df = df[df["attack_type"].isin(attack_types)]
    return df


# Degradación visible: nunca mostrar un traceback crudo al evaluador.
try:
    df_events = _fetch_recent_events(client, segment_filter, attack_filter)
except APIConnectionError as exc:
    st.error(
        f"No se pudo contactar el backend en {base_url}. "
        f"¿Está corriendo ``python run.py run`` o ``python run.py demo``? "
        f"Detalle: {exc}"
    )
    df_events = pd.DataFrame()
except APIValidationError as exc:
    st.warning(f"Filtros inválidos enviados al backend: {exc}")
    df_events = pd.DataFrame()


# --------------------------------------------------------------- 3 Plotly charts

col1, col2 = st.columns(2)

# --- (1) Serie temporal — eventos por hora y segmento
if not df_events.empty and "timestamp" in df_events.columns:
    df_ts = (
        df_events.assign(
            hour=pd.to_datetime(df_events["timestamp"]).dt.floor("h"),
        )
        .groupby(["hour", "segment"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
else:
    df_ts = pd.DataFrame()

with col1:
    st.subheader("Eventos por hora")
    st.plotly_chart(
        timeseries_figure(df_ts),
        use_container_width=True,
        key="chart_timeseries",
    )

# --- (2) Barra por tipo de ataque
if not df_events.empty and "attack_type" in df_events.columns:
    df_at = (
        df_events.dropna(subset=["attack_type"])
        .groupby("attack_type", as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
else:
    df_at = pd.DataFrame()

with col2:
    st.subheader("Ataques por tipo")
    st.plotly_chart(
        attack_type_bar(df_at),
        use_container_width=True,
        key="chart_attack_bar",
    )

# --- (3) Donut de riesgo (ancho completo)
if not df_events.empty and "risk_level" in df_events.columns:
    df_risk = (
        df_events.dropna(subset=["risk_level"])
        .groupby("risk_level", as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
else:
    df_risk = pd.DataFrame()

st.subheader("Distribución por nivel de riesgo")
st.plotly_chart(
    risk_donut(df_risk),
    use_container_width=True,
    key="chart_risk_donut",
)


# --------------------------------------------------------------- footer metrics

st.divider()
st.subheader("Métricas del modelo ganador")

try:
    metrics = client.metrics()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tipo", metrics.get("winner_type") or "N/A")
    c2.metric(
        "F1",
        f"{metrics['f1']:.3f}" if metrics.get("f1") is not None else "N/A",
    )
    c3.metric(
        "Precision",
        f"{metrics['precision']:.3f}"
        if metrics.get("precision") is not None
        else "N/A",
    )
    c4.metric(
        "FPR",
        f"{metrics['fpr']:.3f}" if metrics.get("fpr") is not None else "N/A",
    )
    source = metrics.get("source_path")
    if source:
        st.caption(f"Fuente: ``{source}``")
except APIConnectionError as exc:
    st.info(
        f"Métricas no disponibles: backend no responde ({exc})."
    )
except APIValidationError as exc:
    st.info(f"Métricas no disponibles: {exc}")
