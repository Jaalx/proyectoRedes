"""Tests de ``dashboard.plots`` — 3 figures Plotly (DASH-03).

Cada función acepta un DataFrame mínimo y retorna
``plotly.graph_objects.Figure`` listo para ``st.plotly_chart``.

Empty-case es first-class: un DataFrame vacío NO debe crashear (el backend
puede no tener eventos aún si el admin no ha clasificado ningún pcap).

Usa ``skip_if_no_plotly`` para degradar graceful en dev host sin plotly
(aunque plotly está en requirements.txt, mantenemos simetría con los otros
markers).
"""
from __future__ import annotations

import pandas as pd
import pytest

from tests.conftest import skip_if_no_plotly


pytestmark = skip_if_no_plotly


# ---- Test 1: timeseries_figure con datos ---------------------------


def test_timeseries_figure_with_data_returns_line_figure() -> None:
    """DataFrame con buckets horarios + segment → Figure con traces."""
    import plotly.graph_objects as go
    from dashboard.plots import timeseries_figure

    df = pd.DataFrame(
        [
            {"hour": "2026-04-18 12:00", "count": 5, "segment": "LAN"},
            {"hour": "2026-04-18 13:00", "count": 8, "segment": "LAN"},
            {"hour": "2026-04-18 12:00", "count": 2, "segment": "WLAN"},
            {"hour": "2026-04-18 13:00", "count": 3, "segment": "WLAN"},
        ]
    )

    fig = timeseries_figure(df)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) >= 1, "timeseries_figure sin traces"
    # Título en español
    assert fig.layout.title.text is not None
    title_lower = fig.layout.title.text.lower()
    assert any(word in title_lower for word in ("evento", "hora", "tiempo"))


# ---- Test 2: attack_type_bar con datos -----------------------------


def test_attack_type_bar_with_data_returns_bar_figure() -> None:
    """DataFrame con conteos por tipo de ataque → Figure con data[0].type='bar'."""
    import plotly.graph_objects as go
    from dashboard.plots import attack_type_bar

    df = pd.DataFrame(
        [
            {"attack_type": "DoS", "count": 10},
            {"attack_type": "PortScan", "count": 3},
            {"attack_type": "Benign", "count": 100},
        ]
    )

    fig = attack_type_bar(df)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) >= 1
    assert fig.data[0].type == "bar"


# ---- Test 3: risk_donut con datos + color_discrete_map -------------


def test_risk_donut_with_data_is_donut_with_risk_colors_map() -> None:
    """DataFrame con risk_level → Figure pie + hole=0.4 + paridad de colores."""
    import plotly.graph_objects as go
    from dashboard.plots import risk_donut
    from dashboard.styling import RISK_COLORS

    df = pd.DataFrame(
        [
            {"risk_level": "alto", "count": 5},
            {"risk_level": "bajo", "count": 10},
            {"risk_level": "crítico", "count": 2},
        ]
    )

    fig = risk_donut(df)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) >= 1
    assert fig.data[0].type == "pie"
    assert fig.data[0].hole == 0.4, "risk_donut no es donut (hole != 0.4)"

    # Paridad de colores: cada nivel en el DF debe mapearse a su color en RISK_COLORS.
    # Plotly Express guarda el map en fig.data[0].marker.colors (en el orden de
    # fig.data[0].labels). Verificamos que cada color asignado proviene de RISK_COLORS.
    labels = list(fig.data[0].labels)
    colors = list(fig.data[0].marker.colors)
    assert len(labels) == len(colors)
    for label, color in zip(labels, colors):
        assert color.upper() == RISK_COLORS[label].upper(), (
            f"Color de {label} = {color!r}, esperado {RISK_COLORS[label]!r} "
            "(fallo de paridad con dashboard.styling.RISK_COLORS)"
        )


# ---- Test 4: empty DataFrame graceful degradation ------------------


def test_timeseries_figure_empty_returns_figure_with_no_data_annotation() -> None:
    """Empty DF NO crashea → Figure con annotation 'Sin datos' (o equivalente)."""
    import plotly.graph_objects as go
    from dashboard.plots import timeseries_figure

    fig = timeseries_figure(pd.DataFrame())
    assert isinstance(fig, go.Figure)
    # Debe haber al menos una annotation con mensaje en español indicando ausencia
    annotations_text = " ".join(
        str(ann.text or "") for ann in fig.layout.annotations
    ).lower()
    assert "sin" in annotations_text or "datos" in annotations_text or "evento" in annotations_text


def test_attack_type_bar_empty_returns_figure_with_no_data_annotation() -> None:
    """Empty DF → Figure no-None sin raise."""
    import plotly.graph_objects as go
    from dashboard.plots import attack_type_bar

    fig = attack_type_bar(pd.DataFrame())
    assert isinstance(fig, go.Figure)
    annotations_text = " ".join(
        str(ann.text or "") for ann in fig.layout.annotations
    ).lower()
    assert "sin" in annotations_text or "datos" in annotations_text or "ataque" in annotations_text


def test_risk_donut_empty_returns_figure_with_no_data_annotation() -> None:
    """Empty DF → Figure no-None sin raise."""
    import plotly.graph_objects as go
    from dashboard.plots import risk_donut

    fig = risk_donut(pd.DataFrame())
    assert isinstance(fig, go.Figure)
    annotations_text = " ".join(
        str(ann.text or "") for ann in fig.layout.annotations
    ).lower()
    assert "sin" in annotations_text or "datos" in annotations_text or "alerta" in annotations_text


def test_plots_handle_none_input_without_crash() -> None:
    """Defensive: None como input (p.ej. request al backend falló) → Figure."""
    import plotly.graph_objects as go
    from dashboard.plots import attack_type_bar, risk_donut, timeseries_figure

    assert isinstance(timeseries_figure(None), go.Figure)  # type: ignore[arg-type]
    assert isinstance(attack_type_bar(None), go.Figure)  # type: ignore[arg-type]
    assert isinstance(risk_donut(None), go.Figure)  # type: ignore[arg-type]
