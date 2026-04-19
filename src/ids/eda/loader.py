"""Loader para CICIDS2017 con gate real-vs-synth (MODEL-EDA-03).

Implementa el contrato de `02-CONTEXT.md` §Gate crítico: el notebook
`01_eda.ipynb` (Plan 02-02) debe poder correr tanto en el lab UD (con el
dataset LYCOS-IDS2017 de ~1.5 GB descargado) como en el dev host de Claude
(macOS sin dataset) sin cambios de código.

API pública:
    load_or_synth(data_dir, n_rows, seed) -> (DataFrame, "real" | "synth")
        Si `data_dir` existe y contiene >=1 CSV → carga los CSVs (modo "real").
        Si no → genera un fixture sintético con bugs inyectados (modo "synth").

API interna (expuesta solo para tests):
    _load_real(csvs) -> DataFrame   — concat con fallback UTF-8 → latin-1
    _synth_cicids(n_rows, seed) -> DataFrame — fixture determinista 21-col

Diseño:
- `pathlib.Path` en toda la firma; nunca string concatenation.
- `np.random.default_rng(seed)` para determinismo (NO `np.random.seed`).
- Encoding cascade: `utf-8-sig` (consume BOM) → `latin-1` (CP-1252 fallback).
- `df.columns.str.strip()` para eliminar whitespace en headers (bug documentado
  en RESEARCH §Pitfall 2).
"""
from __future__ import annotations

from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

# ---- Esquema del fixture sintético (21 columnas canónicas de CICIDS2017) --
#
# Cubre las categorías semánticas importantes para EDA:
# - 5-tuple + Protocol + Timestamp → data leakage (se dropean en Phase 3)
# - Flow Duration → 0 produce Inf en Flow Bytes/s (bug CICFlowMeter)
# - Flow Bytes/s, Flow Packets/s → columnas donde inyectamos Inf + NaN
# - Fwd Header Length + Fwd Header Length.1 → columna duplicada por bug
# - Label → clase (stratified per _CLASS_PROBS)
_FEATURE_COLS: tuple[str, ...] = (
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

# Distribución estratificada (aprox. espejo del real: BENIGN domina).
# RESEARCH §4: BENIGN ~83.34%; aquí usamos 80% para sumar 100% con 4 ataques.
_CLASS_PROBS: dict[str, float] = {
    "BENIGN": 0.80,
    "DoS Hulk": 0.10,
    "PortScan": 0.06,
    "DDoS": 0.03,
    "FTP-Patator": 0.01,
}


def load_or_synth(
    data_dir: Path,
    n_rows: int = 5000,
    seed: int = 42,
) -> tuple[pd.DataFrame, Literal["real", "synth"]]:
    """Carga el dataset real si está disponible; sino genera fixture sintético.

    Gate binario:
    - Si `data_dir` existe Y contiene >=1 archivo `*.csv` → modo "real":
      concatena todos los CSVs usando `_load_real`.
    - En cualquier otro caso (dir no existe o vacío) → modo "synth":
      genera fixture con `_synth_cicids`.

    El notebook 02-02 usa el segundo elemento del tuple para renderizar un
    banner markdown indicando el modo activo.

    Args:
        data_dir: directorio donde buscar CSVs (típicamente `DATA_CICIDS`).
        n_rows: filas base del fixture sintético (se le suman ~200 duplicados).
        seed: semilla para `np.random.default_rng` — determinismo.

    Returns:
        `(df, mode)` donde mode ∈ {"real", "synth"}.
    """
    csvs: list[Path] = (
        sorted(data_dir.glob("*.csv")) if data_dir.exists() else []
    )
    if csvs:
        return _load_real(csvs), "real"
    return _synth_cicids(n_rows=n_rows, seed=seed), "synth"


def _load_real(csvs: list[Path]) -> pd.DataFrame:
    """Carga uno o más CSVs de CICIDS2017/LYCOS y concatena en un DataFrame.

    Contrato:
    - `csvs` no puede estar vacía → `FileNotFoundError`.
    - Para cada archivo intenta `utf-8-sig` (absorbe BOM) y hace fallback a
      `latin-1` si hay `UnicodeDecodeError`.
    - Elimina whitespace en los nombres de columna tras la lectura.
    - Usa `low_memory=False` para evitar warnings de dtype mixto sobre los
      CSVs grandes de LYCOS (~200 MB por archivo).

    Args:
        csvs: lista de rutas absolutas a archivos `*.csv`.

    Returns:
        DataFrame concatenado con `ignore_index=True`.

    Raises:
        FileNotFoundError: si `csvs` es vacía.
    """
    if not csvs:
        raise FileNotFoundError(
            "Lista de CSVs vacía: no hay archivos para cargar."
        )

    frames: list[pd.DataFrame] = []
    for path in csvs:
        try:
            frame = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
        except UnicodeDecodeError:
            frame = pd.read_csv(path, encoding="latin-1", low_memory=False)
        frames.append(frame)

    out = pd.concat(frames, ignore_index=True)
    # Bug documentado: algunos mirrors pipeline-producidos de CICIDS2017
    # tienen whitespace en headers (p.ej. " Flow Duration"). Lo normalizamos.
    out.columns = out.columns.str.strip()
    return out


def _synth_cicids(n_rows: int = 5000, seed: int = 42) -> pd.DataFrame:
    """Genera un fixture sintético determinista con bugs inyectados.

    Propiedades garantizadas (testeadas en `tests/test_eda_loader.py`):
    - Reproducibilidad: dos llamadas con el mismo seed → DataFrames iguales
    - Esquema: las 21 columnas de `_FEATURE_COLS` presentes
    - Bug 1 (Inf): 50 filas con `np.inf` en `Flow Bytes/s`
    - Bug 2 (NaN): 30 filas con `np.nan` en `Flow Bytes/s`
    - Bug 3 (duplicados): 200 filas repetidas (df final = n_rows + 200)
    - Bug 4 (label inconsistency): 10% de `BENIGN` convertidas a `"Benign"`
    - Distribución estratificada: ~80% BENIGN, resto según `_CLASS_PROBS`

    Args:
        n_rows: filas base (antes de duplicar).
        seed: semilla para `default_rng`.

    Returns:
        DataFrame con `n_rows + 200` filas y 21 columnas.
    """
    rng = np.random.default_rng(seed)

    # 1) Labels estratificadas (forma del desbalance real)
    labels = rng.choice(
        list(_CLASS_PROBS.keys()),
        size=n_rows,
        p=list(_CLASS_PROBS.values()),
    )

    # 2) Features numéricas: lognormal simula cola larga de tráfico real
    data: dict[str, object] = {
        "Flow ID": [f"flow_{i:06d}" for i in range(n_rows)],
        "Source IP": rng.choice(["192.168.10.50", "192.168.10.51"], size=n_rows),
        "Source Port": rng.integers(1024, 65535, size=n_rows),
        "Destination IP": rng.choice(["192.168.10.25", "192.168.10.3"], size=n_rows),
        "Destination Port": rng.choice([80, 443, 22, 21, 8080], size=n_rows),
        "Protocol": rng.choice([6, 17], size=n_rows),  # TCP / UDP
        "Timestamp": pd.date_range("2017-07-03 09:00", periods=n_rows, freq="s"),
        "Flow Duration": rng.integers(0, 1_000_000, size=n_rows),
        "Total Fwd Packets": rng.integers(1, 100, size=n_rows),
        "Total Backward Packets": rng.integers(0, 100, size=n_rows),
        "Total Length of Fwd Packets": rng.lognormal(8, 2, size=n_rows).astype(int),
        "Total Length of Bwd Packets": rng.lognormal(8, 2, size=n_rows).astype(int),
        "Fwd Packet Length Mean": rng.lognormal(5, 1, size=n_rows),
        "Bwd Packet Length Mean": rng.lognormal(5, 1, size=n_rows),
        "Flow Bytes/s": rng.lognormal(10, 3, size=n_rows),
        "Flow Packets/s": rng.lognormal(3, 2, size=n_rows),
        "Flow IAT Mean": rng.lognormal(7, 2, size=n_rows),
        "Flow IAT Std": rng.lognormal(6, 2, size=n_rows),
        "Fwd Header Length": rng.integers(20, 60, size=n_rows),
        "Fwd Header Length.1": rng.integers(20, 60, size=n_rows),
        "Label": labels,
    }
    df = pd.DataFrame(data, columns=list(_FEATURE_COLS))

    # 3) INYECTAR BUGS DELIBERADOS para que el notebook los detecte:

    # 3a) 50 filas con Inf en Flow Bytes/s (división por Duration=0)
    inf_idx = rng.choice(n_rows, size=50, replace=False)
    df.loc[inf_idx, "Flow Bytes/s"] = np.inf

    # 3b) 30 filas con NaN en Flow Bytes/s (lectura fallida del CICFlowMeter)
    nan_idx = rng.choice(n_rows, size=30, replace=False)
    df.loc[nan_idx, "Flow Bytes/s"] = np.nan

    # 3c) 200 filas duplicadas (5% del total aprox — espejo del real)
    dup_src = rng.choice(n_rows, size=200, replace=False)
    dup_rows = df.iloc[dup_src].copy()
    df = pd.concat([df, dup_rows], ignore_index=True)

    # 3d) Etiquetas inconsistentes BENIGN vs Benign en ~10% de las BENIGN
    benign_mask = df["Label"] == "BENIGN"
    benign_idx = df.loc[benign_mask].sample(frac=0.1, random_state=seed).index
    df.loc[benign_idx, "Label"] = "Benign"

    return df
