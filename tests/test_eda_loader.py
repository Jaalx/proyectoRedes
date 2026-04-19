"""Tests unitarios del loader de EDA (MODEL-EDA-03 — helpers).

Contratos descritos en RESEARCH §5 (Fixture Sintético — Contratos Testeables)
y §7 (Test Strategy). Estos tests son el contrato del módulo
`ids.eda.loader` — deben correr sin dataset real presente, apoyándose en
`tmp_path` + `np.random.default_rng(42)` para determinismo.

Cubre:
- `load_or_synth(data_dir, n_rows, seed)` → gate real-vs-synth con 3 modos
  (vacío → synth, CSVs presentes → real, directorio inexistente → synth)
- `_load_real(csvs)` → fallback UTF-8 → latin-1 para CSVs con CP-1252
- `_synth_cicids(n_rows, seed)` → fixture determinista con bugs inyectados
  (Inf, NaN, duplicados, inconsistencia BENIGN vs Benign) + esquema de 21 cols
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ids.eda.loader import _load_real, _synth_cicids, load_or_synth

# ---- Esquema esperado (21 columnas per RESEARCH §5 _FEATURE_COLS) ----
_EXPECTED_COLS = (
    "Flow ID",
    "Source IP",
    "Source Port",
    "Destination IP",
    "Destination Port",
    "Protocol",
    "Timestamp",
    "Flow Duration",
    "Total Fwd Packets",
    "Total Backward Packets",
    "Total Length of Fwd Packets",
    "Total Length of Bwd Packets",
    "Fwd Packet Length Mean",
    "Bwd Packet Length Mean",
    "Flow Bytes/s",
    "Flow Packets/s",
    "Flow IAT Mean",
    "Flow IAT Std",
    "Fwd Header Length",
    "Fwd Header Length.1",
    "Label",
)


def test_load_or_synth_no_csv_returns_synth_mode(tmp_path: Path) -> None:
    """Directorio vacío (sin CSVs) → modo synth + >=5000 filas."""
    df, mode = load_or_synth(tmp_path, n_rows=5000, seed=42)
    assert mode == "synth"
    assert len(df) >= 5000  # fixture inyecta ~200 duplicados extra


def test_load_or_synth_with_csv_returns_real_mode(tmp_path: Path) -> None:
    """Directorio con 1 CSV mini → modo real + contenido del CSV."""
    mini = pd.DataFrame({"a": [1, 2, 3, 4, 5], "b": [10, 20, 30, 40, 50], "c": [0, 0, 0, 0, 0]})
    mini.to_csv(tmp_path / "mini.csv", index=False)
    df, mode = load_or_synth(tmp_path, n_rows=5000, seed=42)
    assert mode == "real"
    assert len(df) == 5
    assert list(df.columns) == ["a", "b", "c"]


def test_load_or_synth_nonexistent_dir_returns_synth(tmp_path: Path) -> None:
    """Directorio NO existe → modo synth sin lanzar excepción."""
    nonexistent = tmp_path / "does_not_exist"
    assert not nonexistent.exists()
    df, mode = load_or_synth(nonexistent, n_rows=5000, seed=42)
    assert mode == "synth"
    assert len(df) >= 5000


def test_synth_is_reproducible_with_seed() -> None:
    """Dos llamadas con el mismo seed producen DataFrames idénticos (D-06)."""
    df_a = _synth_cicids(n_rows=1000, seed=42)
    df_b = _synth_cicids(n_rows=1000, seed=42)
    assert df_a.equals(df_b)


def test_synth_has_expected_schema() -> None:
    """Fixture sintético expone las 21 columnas canónicas del esquema CICIDS2017."""
    df = _synth_cicids(n_rows=1000, seed=42)
    assert set(_EXPECTED_COLS).issubset(set(df.columns))


def test_synth_injects_inf_values() -> None:
    """El fixture inyecta np.inf en 'Flow Bytes/s' para simular Duration=0."""
    df = _synth_cicids(n_rows=5000, seed=42)
    assert np.isinf(df["Flow Bytes/s"]).any()


def test_synth_injects_nan_values() -> None:
    """El fixture inyecta np.nan en 'Flow Bytes/s' para simular lecturas fallidas."""
    df = _synth_cicids(n_rows=5000, seed=42)
    assert df["Flow Bytes/s"].isna().any()


def test_synth_injects_duplicates() -> None:
    """El fixture añade ~200 filas duplicadas (5% de 5000) — mayor que 100."""
    df = _synth_cicids(n_rows=5000, seed=42)
    assert df.duplicated().sum() > 100


def test_synth_has_label_inconsistency() -> None:
    """El fixture convierte ~10% de BENIGN en 'Benign' (inconsistencia deliberada)."""
    df = _synth_cicids(n_rows=5000, seed=42)
    unique_labels = set(df["Label"].unique())
    assert "BENIGN" in unique_labels
    assert "Benign" in unique_labels


def test_load_real_tries_utf8_then_latin1_fallback(tmp_path: Path) -> None:
    """`_load_real` intenta UTF-8 y hace fallback a latin-1 si falla."""
    # Byte 0xe9 es 'é' en CP-1252/latin-1 pero inválido en UTF-8 strict
    # (nótese: una sola secuencia 0xe9 aislada NO es UTF-8 válido).
    csv_path = tmp_path / "latin.csv"
    csv_path.write_bytes("col1\nvalue_\xe9\n".encode("cp1252"))
    df = _load_real([csv_path])
    assert len(df) == 1
    assert "col1" in df.columns


def test_load_real_raises_when_no_csvs_in_list() -> None:
    """`_load_real([])` debe lanzar FileNotFoundError (lista vacía no es válida)."""
    with pytest.raises(FileNotFoundError):
        _load_real([])
