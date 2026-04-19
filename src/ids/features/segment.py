"""Inyección de columna 'segment' (DATA-05).

Contrato: LAN para flujos derivados de CICIDS2017, WLAN para capturas propias
del lab UD (deauth 802.11 + evil twin). Habilita evaluación segmentada en
Phase 5 (MODEL-EVAL-05 — gráfica que sustenta la contribución académica
documentada en el paper §VI-E).

Función pura: `df.assign` retorna copia (no muta input). Idempotente.
"""
from __future__ import annotations

from typing import Literal

import pandas as pd


def add_segment(df: pd.DataFrame, segment: Literal["LAN", "WLAN"]) -> pd.DataFrame:
    """Añade columna 'segment' con valor constante.

    Args:
        df: DataFrame de features (post-extract o post-load).
        segment: 'LAN' (CICIDS2017) o 'WLAN' (capturas propias UD). El type
            `Literal` es chequeado estáticamente por type checkers (pyright/mypy);
            en runtime no hay validación — el caller es responsable.

    Returns:
        Copia del DataFrame con columna 'segment' añadida al final.
    """
    return df.assign(segment=segment)
