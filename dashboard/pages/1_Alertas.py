"""Página Alertas — nueva clasificación por upload (DASH-02, DASH-06).

Flujo de usuario:

1. Administrador sube un archivo ``.pcap`` o ``.csv`` con ``st.file_uploader``.
2. El archivo se envía al backend vía ``IDSClient.upload(bytes, filename,
   segment)``.
3. La respuesta (``list[AlertOut]``) se renderiza como tabla pandas con la
   columna ``risk_level`` coloreada según ``RISK_COLORS`` (verde/amarillo/
   naranja/rojo — DASH-02).
4. ``st.download_button`` exporta la tabla visible a CSV (DASH-06).

Anti-drift (paper §VII, gate DASH-07): esta página NO importa
``ids.inference``. Toda inferencia pasa por ``POST /upload``.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.api_client import APIConnectionError, APIValidationError, IDSClient
from dashboard.styling import style_risk_column


st.set_page_config(page_title="Alertas — IDS", layout="wide")
st.title("Alertas: nueva clasificación")

# -------- Recupera filtros del sidebar global (sembrados en app.py)
base_url = st.session_state.get("base_url", "http://127.0.0.1:8000")
segment_filter = st.session_state.get("segment_filter", "Todos")

# Para /upload el segment debe ser LAN o WLAN — si el filtro global es
# "Todos", defaulteamos a LAN (CICIDS2017 origin) con advertencia visible.
upload_segment = segment_filter if segment_filter in ("LAN", "WLAN") else "LAN"
if segment_filter == "Todos":
    st.info(
        "El filtro global es 'Todos' — este upload se etiquetará como "
        "segmento **LAN** por default. Cambia el filtro del sidebar a "
        "**WLAN** si la captura viene del laboratorio 802.11."
    )


@st.cache_resource
def get_client(url: str) -> IDSClient:
    """Cliente cacheado — una sola conexión httpx por URL base."""
    return IDSClient(base_url=url)


client = get_client(base_url)


# -------- Upload control (DASH-02, input side)
uploaded = st.file_uploader(
    "Sube un archivo .pcap o .csv del laboratorio",
    type=["pcap", "csv"],
    help=(
        "Tamaño máximo: 1024 MB (ver ``.streamlit/config.toml`` · DASH-08). "
        "Los ``.pcap`` se procesan con NFStream en el backend; los ``.csv`` "
        "con pandas.read_csv."
    ),
)

alerts_df: pd.DataFrame | None = None

if uploaded is not None:
    bytes_data = uploaded.getvalue()
    st.caption(
        f"Archivo: **{uploaded.name}** · {len(bytes_data):,} bytes · "
        f"segmento **{upload_segment}**"
    )

    with st.spinner(f"Clasificando como segmento {upload_segment}..."):
        try:
            alerts = client.upload(
                pcap=bytes_data,
                filename=uploaded.name,
                segment=upload_segment,
            )
            alerts_df = pd.DataFrame(alerts)
            st.success(f"{len(alerts)} alerta(s) generada(s).")
        except APIConnectionError as exc:
            st.error(
                f"Backend no responde en {base_url}. Verifica que "
                f"``python run.py demo`` esté corriendo. Detalle: {exc}"
            )
        except APIValidationError as exc:
            st.warning(f"El backend rechazó el archivo: {exc}")


# -------- Tabla coloreada (DASH-02, output side)
if alerts_df is not None and not alerts_df.empty:
    # Ordena por severidad — alertas críticas primero para que la vista
    # del evaluador caiga inmediatamente sobre lo importante.
    _severity_order = {"crítico": 0, "alto": 1, "medio": 2, "bajo": 3}
    if "risk_level" in alerts_df.columns:
        alerts_df = alerts_df.assign(
            _rank=alerts_df["risk_level"].map(_severity_order).fillna(99)
        ).sort_values("_rank").drop(columns="_rank")

    if "risk_level" in alerts_df.columns:
        styled = alerts_df.style.applymap(
            style_risk_column,
            subset=["risk_level"],
        )
        st.dataframe(styled, use_container_width=True, hide_index=True)
    else:
        # Defensivo: si el backend no devolvió risk_level (edge case)
        st.dataframe(alerts_df, use_container_width=True, hide_index=True)

    # -------- Download CSV (DASH-06)
    csv_bytes = alerts_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Descargar CSV",
        data=csv_bytes,
        file_name=f"alertas_{uploaded.name}.csv",
        mime="text/csv",
    )
elif uploaded is not None:
    st.info(
        "La clasificación terminó sin alertas (todos los flujos fueron "
        "clasificados como benignos)."
    )
else:
    st.caption("Sube un archivo ``.pcap`` o ``.csv`` para iniciar la clasificación.")
