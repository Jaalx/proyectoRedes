"""3 funciones Plotly para el dashboard Streamlit (DASH-03).

Cada función acepta un DataFrame pandas con shape documentado y retorna un
``plotly.graph_objects.Figure`` listo para ``st.plotly_chart(fig,
use_container_width=True)``.

Diseño empty-first: un DataFrame vacío (o ``None``) NO debe crashear —
retorna una Figure con annotation "Sin datos…" en español para que el
dashboard degrade visualmente cuando el backend aún no tiene eventos
persistidos (p.ej. primer arranque de la demo, antes de que el admin
haya clasificado ningún pcap).

Paridad visual con la tabla: ``risk_donut`` usa ``color_discrete_map=
RISK_COLORS`` para que cada sector del donut coincida con el color de la
celda correspondiente en ``st.dataframe(df.style.applymap(style_risk_column,
subset=["risk_level"]))``.
"""
from __future__ import annotations

from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.styling import RISK_COLORS


def _empty_figure(message: str = "Sin datos disponibles") -> go.Figure:
    """Figure fallback con mensaje centrado — graceful degradation.

    Args:
        message: texto en español para mostrar (ej. "Sin eventos registrados").

    Returns:
        Figure con annotation centrada, sin ejes ni traces.
    """
    fig = go.Figure()
    fig.update_layout(
        annotations=[
            dict(
                text=message,
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
                font=dict(size=16, color="#888"),
            )
        ],
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )
    return fig


def timeseries_figure(df: Optional[pd.DataFrame]) -> go.Figure:
    """Serie temporal de eventos por hora, una línea por segmento LAN/WLAN.

    Args:
        df: DataFrame con columnas ``['hour', 'count', 'segment']``.

            - ``hour``: timestamp o string ISO parseable por Plotly (``"2026-04-18 12:00"``).
            - ``count``: int — conteo de eventos en ese bucket horario.
            - ``segment``: ``"LAN"`` o ``"WLAN"`` — determina el color de la línea.

    Returns:
        Figure con una línea por segmento. Si ``df`` es ``None`` o vacío,
        retorna Figure con annotation "Sin eventos registrados aún".
    """
    if df is None or df.empty:
        return _empty_figure("Sin eventos registrados aún")

    fig = px.line(
        df,
        x="hour",
        y="count",
        color="segment",
        title="Eventos por hora (últimas 24h)",
        labels={"hour": "Hora", "count": "Eventos", "segment": "Segmento"},
    )
    fig.update_layout(hovermode="x unified")
    return fig


def attack_type_bar(df: Optional[pd.DataFrame]) -> go.Figure:
    """Barras verticales de conteos por tipo de ataque, ordenadas descendente.

    Args:
        df: DataFrame con columnas ``['attack_type', 'count']``.

    Returns:
        Figure de barras. Si ``df`` es ``None`` o vacío, retorna Figure con
        annotation "Sin ataques detectados".
    """
    if df is None or df.empty:
        return _empty_figure("Sin ataques detectados")

    ordered = df.sort_values("count", ascending=False)
    fig = px.bar(
        ordered,
        x="attack_type",
        y="count",
        color="attack_type",
        title="Distribución por tipo de ataque",
        labels={"attack_type": "Tipo de ataque", "count": "Eventos"},
    )
    # Color por attack_type ya comunica la separación — legend redundante.
    fig.update_layout(showlegend=False)
    return fig


def risk_donut(df: Optional[pd.DataFrame]) -> go.Figure:
    """Donut (pie chart con hole=0.4) de distribución por nivel de riesgo.

    Args:
        df: DataFrame con columnas ``['risk_level', 'count']``.
            ``risk_level`` debe estar en ``{'bajo','medio','alto','crítico'}``;
            valores fuera se renderizan con el color por defecto de plotly
            (el contrato canónico viene de la API y storage).

    Returns:
        Figure de pie chart con ``hole=0.4`` y paridad de colores con
        ``dashboard.styling.RISK_COLORS``. Si ``df`` es ``None`` o vacío,
        retorna Figure con annotation "Sin alertas registradas".
    """
    if df is None or df.empty:
        return _empty_figure("Sin alertas registradas")

    fig = px.pie(
        df,
        values="count",
        names="risk_level",
        hole=0.4,
        color="risk_level",
        color_discrete_map=RISK_COLORS,
        title="Distribución de riesgo",
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return fig


__all__ = ["timeseries_figure", "attack_type_bar", "risk_donut"]
