"""Styling helpers para el dashboard Streamlit (DASH-02).

Fuente de verdad para los colores por nivel de riesgo. Los 4 niveles
``("bajo", "medio", "alto", "crítico")`` son canónicos del proyecto y están
sincronizados con:

- ``src/ids/risk/scorer.py``        (Literal ``RiskLevel``)
- ``src/ids/storage/schema.py``     (CHECK constraint en ``risk_level``)
- ``src/ids/api/schemas.py``        (Literal ``risk_level`` en ``AlertOut``)
- ``dashboard/styling.py``          (este archivo — ``RISK_COLORS``)

Si cambian los nombres, TOCAR los 4 archivos en el mismo PR (política
análoga a §9 de ``docs/risk_matrix.md`` de 01-02).

Usage (en una página Streamlit):

.. code-block:: python

    from dashboard.styling import style_risk_column
    styled = df.style.applymap(style_risk_column, subset=["risk_level"])
    st.dataframe(styled)

Color fallback ``#E0E0E0`` (gris) para valores fuera del conjunto canónico —
protege contra datos legacy o typos que llegan desde la DB (aunque el CHECK
constraint de ``storage/schema.py`` ya los bloquea al insertar; defense-in-
depth para rendering).
"""
from __future__ import annotations

from typing import Optional


# Mapa canónico nivel → color HEX uppercase (regex ``^#[0-9A-F]{6}$``).
# Hex exactos decididos por el estudiante (D-02 del plan):
#   verde   = bajo       → informativo
#   amarillo= medio      → atención
#   naranja = alto       → investigar
#   rojo    = crítico    → acción inmediata
RISK_COLORS: dict[str, str] = {
    "bajo":    "#4CAF50",   # verde (Material Design Green 500)
    "medio":   "#FFEB3B",   # amarillo (Material Design Yellow 500)
    "alto":    "#FF9800",   # naranja (Material Design Orange 500)
    "crítico": "#F44336",   # rojo (Material Design Red 500)
}

# Color para valores desconocidos / None / strings vacíos.
# Gris neutral — señal visual de "dato faltante/inválido" sin alarmar.
_UNKNOWN_COLOR = "#E0E0E0"


def style_risk_column(val: Optional[str]) -> str:
    """Retorna CSS ``background-color`` para una celda según su ``risk_level``.

    Uso con ``pandas.Styler``:

    .. code-block:: python

        df.style.applymap(style_risk_column, subset=["risk_level"])

    Args:
        val: nombre del nivel de riesgo (``"bajo"``, ``"medio"``, ``"alto"``,
            ``"crítico"``) o ``None`` / otro string.

    Returns:
        String CSS ``"background-color: #<hex>"``. Fallback a ``#E0E0E0``
        (gris) para ``None``, strings vacíos y valores fuera del conjunto
        canónico. Case-sensitive: ``"ALTO"`` → gris (el contrato canónico
        es minúsculas — sync con ``src/ids/risk/scorer.py``).
    """
    if not val:
        # None, string vacío, 0, etc. → gris
        return f"background-color: {_UNKNOWN_COLOR}"
    color = RISK_COLORS.get(val, _UNKNOWN_COLOR)
    return f"background-color: {color}"


__all__ = ["RISK_COLORS", "style_risk_column"]
