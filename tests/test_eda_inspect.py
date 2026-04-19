"""Tests unitarios del inspect de EDA (MODEL-EDA-03).

Contratos en RESEARCH §3 (Dropped Features — 7 columnas de data leakage) y §7
(Test Strategy — inspect). Cubre las cuatro APIs del módulo
`ids.eda.inspect`:
- `LEAKAGE_FEATURES` — tupla inmutable con EXACTAMENTE las 7 columnas
- `drop_leakage_features(df)` — drop idempotente, sin mutación del input
- `normalize_labels(series)` — strip + upper para unificar BENIGN/Benign
- `inspect_issues(df)` — IssuesReport dataclass con 5 métricas cuantitativas

Todos los tests usan DataFrames pequeños construidos en memoria; sin I/O.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ids.eda.inspect import (
    LEAKAGE_FEATURES,
    IssuesReport,
    drop_leakage_features,
    inspect_issues,
    normalize_labels,
)

# Orden exacto (case-sensitive) esperado por el contrato RESEARCH §3.
_EXPECTED_LEAKAGE_ORDER: tuple[str, ...] = (
    "Flow ID",
    "Source IP",
    "Source Port",
    "Destination IP",
    "Destination Port",
    "Timestamp",
    "Fwd Header Length.1",
)


def test_leakage_features_has_exactly_seven_columns() -> None:
    """`LEAKAGE_FEATURES` tiene exactamente 7 entradas — no más, no menos."""
    assert len(LEAKAGE_FEATURES) == 7


def test_leakage_features_content() -> None:
    """`LEAKAGE_FEATURES` contiene las 7 columnas exactas en el orden canónico."""
    assert tuple(LEAKAGE_FEATURES) == _EXPECTED_LEAKAGE_ORDER


def test_drop_leakage_all_seven_present() -> None:
    """DataFrame con las 7 leakage cols + 3 extras → retorna solo las 3 extras."""
    cols = list(_EXPECTED_LEAKAGE_ORDER) + ["feature_a", "feature_b", "feature_c"]
    df = pd.DataFrame({c: [1, 2, 3] for c in cols})
    result = drop_leakage_features(df)
    assert list(result.columns) == ["feature_a", "feature_b", "feature_c"]


def test_drop_leakage_idempotent() -> None:
    """Aplicar drop dos veces produce el mismo resultado que aplicarlo una vez."""
    cols = list(_EXPECTED_LEAKAGE_ORDER) + ["feature_x", "feature_y"]
    df = pd.DataFrame({c: [1, 2] for c in cols})
    once = drop_leakage_features(df)
    twice = drop_leakage_features(drop_leakage_features(df))
    assert once.equals(twice)


def test_drop_leakage_partial_columns() -> None:
    """Solo 3 de las 7 leakage cols presentes → drop las 3, mantiene extras."""
    partial = ["Flow ID", "Source IP", "Timestamp", "feature_a", "feature_b"]
    df = pd.DataFrame({c: [1, 2, 3] for c in partial})
    result = drop_leakage_features(df)
    assert list(result.columns) == ["feature_a", "feature_b"]


def test_drop_leakage_no_mutation_of_input() -> None:
    """El DataFrame original NO se muta tras llamar a drop_leakage_features."""
    cols = list(_EXPECTED_LEAKAGE_ORDER) + ["keep_me"]
    df = pd.DataFrame({c: [1, 2] for c in cols})
    cols_before = list(df.columns)
    _ = drop_leakage_features(df)
    assert list(df.columns) == cols_before


def test_normalize_labels_benign_variants() -> None:
    """Series con BENIGN/Benign/benign/whitespace → unificados a 'BENIGN'."""
    series = pd.Series(["BENIGN", "Benign", "benign ", " BENIGN", "BENIGN"])
    normalized = normalize_labels(series)
    assert (normalized == "BENIGN").all()


def test_normalize_labels_idempotent() -> None:
    """normalize_labels(normalize_labels(s)) == normalize_labels(s)."""
    series = pd.Series(["BENIGN", "Benign", "DoS Hulk", "portscan ", " ddos"])
    once = normalize_labels(series)
    twice = normalize_labels(normalize_labels(series))
    assert once.equals(twice)


def test_inspect_counts_infs_and_nans() -> None:
    """inspect_issues cuenta Inf y NaN por columna correctamente."""
    df = pd.DataFrame(
        {
            "x": [np.inf, np.inf, np.inf, np.nan, np.nan, 1.0, 2.0, 3.0, 4.0, 5.0],
            "Label": ["BENIGN"] * 10,
        }
    )
    report = inspect_issues(df)
    assert isinstance(report, IssuesReport)
    assert report.n_infs_by_col.get("x") == 3
    assert report.n_nans_by_col.get("x") == 2


def test_inspect_returns_class_distribution() -> None:
    """inspect_issues retorna distribución de clases en porcentaje."""
    labels = ["BENIGN"] * 80 + ["DoS"] * 20
    df = pd.DataFrame({"feature": range(100), "Label": labels})
    report = inspect_issues(df)
    assert report.label_distribution["BENIGN"] == pytest.approx(80.0, abs=0.001)
    assert report.label_distribution["DoS"] == pytest.approx(20.0, abs=0.001)


def test_inspect_counts_duplicates() -> None:
    """inspect_issues cuenta duplicados según la semántica de pandas (keep='first')."""
    # 10 filas totales; 3 idénticas → pandas cuenta 2 como duplicated (la primera cuenta como original)
    df = pd.DataFrame(
        {
            "a": [1, 1, 1, 2, 3, 4, 5, 6, 7, 8],
            "b": [10, 10, 10, 20, 30, 40, 50, 60, 70, 80],
            "Label": ["BENIGN"] * 10,
        }
    )
    report = inspect_issues(df)
    assert report.n_duplicates == 2
