"""Inspección del dataset CICIDS2017 (MODEL-EDA-03).

Funciones puras que el notebook `01_eda.ipynb` (Plan 02-02) invoca para:
- Eliminar las 7 columnas con data leakage antes del modelado
- Unificar la etiqueta `BENIGN` vs `Benign` (inconsistencia CICIDS2017)
- Cuantificar bugs conocidos (Inf, NaN, duplicados, distribución de clases)

Todas las funciones son no-mutantes (retornan copias) y vectorizadas sobre
pandas (no loops Python). Los tests viven en `tests/test_eda_inspect.py`.

Decisión D-MODEL-EDA-03: la lista `LEAKAGE_FEATURES` está pineada en este
módulo — NO re-derivarla dinámicamente. Cualquier cambio a esta lista debe
actualizar los tests + el notebook + la sección "Dropped Features" en el mismo
commit (política análoga a §9 de `docs/risk_matrix.md`).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import numpy as np
import pandas as pd

# ---- Columnas a eliminar por data leakage (RESEARCH §3) ------------
#
# 7 columnas identificadas como leakage directo en CICIDS2017:
# 1-5: 5-tuple (Flow ID, Source IP, Source Port, Destination IP, Destination Port)
# 6:   Timestamp — schedule de ataques codificado en el orden cronológico
# 7:   Fwd Header Length.1 — columna duplicada por bug de CICFlowMeter
#
# Tipo: `tuple[str, ...]` (inmutable, hashable; permite usar como constante
# global y como argumento de `df.drop(columns=[...])` sin copia extra).
LEAKAGE_FEATURES: tuple[str, ...] = (
    "Flow ID",
    "Source IP",
    "Source Port",
    "Destination IP",
    "Destination Port",
    "Timestamp",
    "Fwd Header Length.1",
)


@dataclass(frozen=True)
class IssuesReport:
    """Snapshot inmutable de los bugs cuantificables en un DataFrame.

    Producido por `inspect_issues(df)`; consumido por el notebook 02-02
    para renderizar una tabla de resumen y por Phase 3 para decidir la
    estrategia de limpieza (imputación vs drop).

    Atributos:
        n_rows: número total de filas del DataFrame inspeccionado
        n_duplicates: filas duplicadas (pandas semantics: keep='first')
        n_infs_by_col: conteo de valores ±np.inf por columna numérica
        n_nans_by_col: conteo de NaN por columna (sólo columnas con >=1 NaN)
        label_distribution: distribución porcentual de la columna label
            (vacío `{}` si la columna no existe en el DataFrame)
    """

    n_rows: int
    n_duplicates: int
    n_infs_by_col: Mapping[str, int]
    n_nans_by_col: Mapping[str, int]
    label_distribution: Mapping[str, float]


def drop_leakage_features(df: pd.DataFrame) -> pd.DataFrame:
    """Elimina las columnas de data leakage (MODEL-EDA-03).

    Contrato:
    - Idempotente: llamar dos veces produce el mismo resultado que una.
    - No muta el DataFrame de entrada (retorna copia via `df.drop`).
    - Sólo elimina las columnas de `LEAKAGE_FEATURES` que realmente están
      presentes; ignora silenciosamente las ausentes (permite llamarla
      sobre cualquier subset del esquema CICIDS2017).

    Args:
        df: DataFrame con (posiblemente) las 7 columnas de leakage.

    Returns:
        Nuevo DataFrame sin las columnas de leakage presentes.
    """
    cols_to_drop = [c for c in LEAKAGE_FEATURES if c in df.columns]
    return df.drop(columns=cols_to_drop)


def normalize_labels(labels: pd.Series) -> pd.Series:
    """Normaliza una columna de etiquetas: strip + upper.

    Resuelve la inconsistencia documentada en CICIDS2017 donde la clase
    benigna aparece tanto como `"BENIGN"` como `"Benign"` (y a veces con
    espacios al inicio/final por padding del CSV).

    Idempotente: `normalize_labels(normalize_labels(s)) == normalize_labels(s)`.

    Args:
        labels: Series de strings (se asume dtype object o string).

    Returns:
        Series normalizada (strip + upper).
    """
    return labels.str.strip().str.upper()


def inspect_issues(df: pd.DataFrame, label_col: str = "Label") -> IssuesReport:
    """Cuantifica bugs conocidos del dataset en un `IssuesReport` inmutable.

    Cálculos realizados:
    1. `n_rows`: `len(df)`
    2. `n_duplicates`: `df.duplicated().sum()` (pandas: marca como duplicada
       cada repetición después de la primera)
    3. `n_infs_by_col`: conteo de ±np.inf por columna numérica (0 omitidos)
    4. `n_nans_by_col`: conteo de NaN por columna (0 omitidos)
    5. `label_distribution`: `value_counts(normalize=True) * 100` sobre
       `label_col`. Retorna `{}` si la columna no existe.

    Args:
        df: DataFrame a inspeccionar.
        label_col: nombre de la columna de etiquetas (default "Label").

    Returns:
        `IssuesReport` frozen dataclass con las 5 métricas.
    """
    # 1) n_rows
    n_rows = int(len(df))

    # 2) n_duplicates
    n_duplicates = int(df.duplicated().sum())

    # 3) n_infs_by_col — sólo columnas numéricas (np.isinf lanza TypeError
    #    sobre dtype object); omitimos columnas con 0 infs para mantener el
    #    dict compacto.
    numeric_df = df.select_dtypes(include=[np.number])
    n_infs_by_col: dict[str, int] = {}
    for col in numeric_df.columns:
        count = int(np.isinf(numeric_df[col]).sum())
        if count > 0:
            n_infs_by_col[col] = count

    # 4) n_nans_by_col — aplica a todas las columnas; omitimos las con 0
    nan_counts = df.isna().sum()
    n_nans_by_col: dict[str, int] = {
        col: int(count) for col, count in nan_counts.items() if count > 0
    }

    # 5) label_distribution — porcentajes; manejamos ausencia de la col
    label_distribution: dict[str, float] = {}
    if label_col in df.columns:
        counts = df[label_col].value_counts(normalize=True) * 100.0
        label_distribution = {str(k): float(v) for k, v in counts.items()}

    return IssuesReport(
        n_rows=n_rows,
        n_duplicates=n_duplicates,
        n_infs_by_col=n_infs_by_col,
        n_nans_by_col=n_nans_by_col,
        label_distribution=label_distribution,
    )
