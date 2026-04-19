"""Página Historial — consulta paginada del log (DASH-04, DASH-05, DASH-06).

Consume ``GET /events`` con:

- Filtros heredados del sidebar global: ``segment``, ``attack_type``.
- Filtros propios de esta página: ``date_from``, ``date_to`` (via
  ``st.date_input``) y ``risk_level`` (selectbox).
- Paginación: ``page``, ``page_size`` (via ``st.number_input``).

Renderiza la tabla con ``risk_level`` coloreada + metadata de paginación
("Página X de Y · total N eventos").

Anti-drift (gate DASH-07): esta página NO importa ``ids.inference`` ni
``ids.storage``. Consulta el log vía HTTP al endpoint de Phase 6.
"""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from dashboard.api_client import APIConnectionError, APIValidationError, IDSClient
from dashboard.styling import style_risk_column


st.set_page_config(page_title="Historial — IDS", layout="wide")
st.title("Historial de eventos")

# -------- Recupera filtros del sidebar global
base_url = st.session_state.get("base_url", "http://127.0.0.1:8000")
segment_filter = st.session_state.get("segment_filter", "Todos")
attack_filter = st.session_state.get("attack_filter", [])


@st.cache_resource
def get_client(url: str) -> IDSClient:
    """Cliente cacheado — una sola conexión httpx por URL base."""
    return IDSClient(base_url=url)


client = get_client(base_url)


# -------- Filtros propios de esta página (DASH-05)
c1, c2, c3, c4 = st.columns([2, 2, 2, 1])

_today = date.today()
date_from = c1.date_input(
    "Desde",
    value=_today - timedelta(days=7),
    help="Fecha inicial (inclusive)",
)
date_to = c2.date_input(
    "Hasta",
    value=_today,
    help="Fecha final (inclusive)",
)

_risk_options = ["Todos", "bajo", "medio", "alto", "crítico"]
risk_choice = c3.selectbox(
    "Nivel de riesgo",
    options=_risk_options,
    index=0,
)

page_size = c4.number_input(
    "Por página",
    min_value=10,
    max_value=1000,
    value=50,
    step=10,
)

page = st.number_input(
    "Página",
    min_value=1,
    value=1,
    step=1,
)


# -------- Traduce filtros a query params del backend
# El endpoint ``GET /events`` (Phase 6) acepta solo 1 ``attack_type`` por
# query; si el sidebar tiene múltiples valores enviamos el primero y
# filtramos client-side el resto.
attack_param = attack_filter[0] if attack_filter else None
segment_param = segment_filter if segment_filter in ("LAN", "WLAN") else None
risk_param = None if risk_choice == "Todos" else risk_choice

try:
    page_data = client.events(
        attack_type=attack_param,
        segment=segment_param,
        risk_level=risk_param,
        date_from=date_from.isoformat() if date_from else None,
        date_to=date_to.isoformat() if date_to else None,
        page=int(page),
        page_size=int(page_size),
    )
except APIConnectionError as exc:
    st.error(
        f"Backend offline en {base_url}. Verifica que "
        f"``python run.py demo`` esté corriendo. Detalle: {exc}"
    )
    page_data = {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": int(page_size),
        "total_pages": 0,
    }
except APIValidationError as exc:
    st.warning(f"Filtros inválidos: {exc}")
    page_data = {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": int(page_size),
        "total_pages": 0,
    }

items = page_data.get("items", [])
total = page_data.get("total", 0)
total_pages = page_data.get("total_pages", 0)

st.caption(
    f"Total: **{total}** eventos · "
    f"Página {page_data.get('page', page)} de {total_pages or 1}"
)


# -------- Tabla coloreada + download CSV (DASH-02 + DASH-06)
if items:
    df = pd.DataFrame(items)
    # Filtro client-side si el sidebar tenía múltiples attack_type
    if len(attack_filter) > 1 and "attack_type" in df.columns:
        df = df[df["attack_type"].isin(attack_filter)]

    if df.empty:
        st.info("Sin resultados tras aplicar filtros client-side.")
    else:
        # ``risk_level`` puede venir ``None`` en eventos benignos —
        # ``style_risk_column`` maneja None con fallback gris.
        if "risk_level" in df.columns:
            styled = df.style.applymap(
                style_risk_column,
                subset=["risk_level"],
            )
            st.dataframe(styled, use_container_width=True, hide_index=True)
        else:
            st.dataframe(df, use_container_width=True, hide_index=True)

        # Download CSV de la página actual (DASH-06 aplica también aquí)
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Descargar página actual (CSV)",
            data=csv_bytes,
            file_name=f"historial_p{int(page)}.csv",
            mime="text/csv",
        )
else:
    st.info(
        "No hay eventos en el rango seleccionado. "
        "Prueba ampliar el rango de fechas o subir un ``.pcap`` en la "
        "página Alertas."
    )
