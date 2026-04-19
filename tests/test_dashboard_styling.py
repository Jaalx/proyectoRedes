"""Tests de ``dashboard.styling`` — RISK_COLORS + style_risk_column (DASH-02).

RISK_COLORS es la fuente de verdad visual para los 4 niveles de riesgo
canónicos. Sincronización triple con:

- ``src/ids/risk/scorer.py`` (Literal RiskLevel)
- ``src/ids/storage/schema.py`` (CHECK constraint)
- ``src/ids/api/schemas.py`` (Literal risk_level)

Si cambian los nombres, tocar los 4 archivos en el mismo PR.
"""
from __future__ import annotations

import re

from dashboard.styling import RISK_COLORS, style_risk_column


# ---- Test 1: keys canónicos ----------------------------------------


def test_risk_colors_has_exactly_the_four_canonical_levels() -> None:
    """Los 4 niveles del scorer/storage/api están todos presentes y solo esos."""
    assert set(RISK_COLORS.keys()) == {"bajo", "medio", "alto", "crítico"}
    assert len(RISK_COLORS) == 4


# ---- Test 2: valores hex válidos -----------------------------------


def test_risk_colors_values_are_hex6_uppercase() -> None:
    """Cada valor es ``#RRGGBB`` hex uppercase (regex anchored)."""
    hex_pattern = re.compile(r"^#[0-9A-F]{6}$")
    for level, hex_val in RISK_COLORS.items():
        assert isinstance(hex_val, str), f"{level} → {hex_val} no es str"
        assert hex_pattern.match(hex_val), (
            f"{level} = {hex_val!r} no matchea ^#[0-9A-F]{{6}}$"
        )


def test_risk_colors_semantic_order_green_yellow_orange_red() -> None:
    """Sanity-check semántica del paper: bajo=verde, crítico=rojo.

    Los hex exactos son decisión del estudiante (D-02 del plan), pero la
    familia de color debe respetar la convención de seguridad: verde →
    amarillo → naranja → rojo.
    """
    # Hex canónicos del plan (decisión del estudiante)
    assert RISK_COLORS["bajo"] == "#4CAF50"     # verde
    assert RISK_COLORS["medio"] == "#FFEB3B"    # amarillo
    assert RISK_COLORS["alto"] == "#FF9800"     # naranja
    assert RISK_COLORS["crítico"] == "#F44336"  # rojo


# ---- Test 3: style_risk_column happy path --------------------------


def test_style_risk_column_returns_css_for_known_level() -> None:
    """Valor válido → ``background-color: <hex>`` (CSS aplicable en Styler)."""
    assert style_risk_column("alto") == "background-color: #FF9800"
    assert style_risk_column("bajo") == "background-color: #4CAF50"
    assert style_risk_column("medio") == "background-color: #FFEB3B"
    assert style_risk_column("crítico") == "background-color: #F44336"


# ---- Test 4: fallback a gris para None y desconocidos --------------


def test_style_risk_column_fallback_for_missing_or_unknown() -> None:
    """``None``, string vacío y valores fuera del conjunto → gris neutral."""
    assert style_risk_column(None) == "background-color: #E0E0E0"
    assert style_risk_column("desconocido") == "background-color: #E0E0E0"
    assert style_risk_column("") == "background-color: #E0E0E0"
    # Typos comunes que podrían ocurrir en la DB (aun con CHECK constraint,
    # el cliente podría recibir datos legacy)
    assert style_risk_column("ALTO") == "background-color: #E0E0E0"  # case-sensitive
