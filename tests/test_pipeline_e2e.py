"""Test de integración end-to-end Phase 3 (MODEL-PREP-03 + anti-regression Wave 1).

Compone los dos submódulos paralelos de Wave 1 (ids.preprocess + ids.features)
en el flujo completo:

    add_segment → stratified_split → build_preprocess_pipeline.fit_resample
    → save_pipeline → load_pipeline → transform

El test corre sobre un fixture sintético in-memory (pandas + numpy con
np.random.default_rng(SEED)) — NO requiere NFStream, .pcap, ni CICIDS2017.

Scope explícitamente NO cubierto aquí (coherente con Phase 2 02-02 y el
gate DATA-02 del lab UD):
- Ejecución de notebooks/02_preparation.ipynb sobre dataset real
- Producción de data/models/preprocess.pkl con dataset completo

Ambos se materializan en el lab UD Windows + Python 3.11 cuando el dataset
LYCOS-IDS2017 esté descargado (Phase 5 DOC-02 y Phase 8 QA-02).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ids.config import SEED
from ids.features import add_segment
from ids.preprocess import (
    build_preprocess_pipeline,
    load_pipeline,
    save_pipeline,
    stratified_split,
)


def _make_synthetic_dataset(n: int = 500) -> pd.DataFrame:
    """Fixture determinista: 500 filas con 3 numéricas + Label 80% BENIGN / 20% DoS.

    N=500 es el mínimo que satisface SMOTE k_neighbors=5 con la clase minoritaria
    DoS (n_dos = 100 >> 5). Distribución 80/20 simula el imbalance CICIDS2017
    a escala reducida sin overhead de fixture (ejecución <1s).
    """
    rng = np.random.default_rng(SEED)
    n_benign = int(n * 0.8)
    n_dos = n - n_benign
    return pd.DataFrame(
        {
            "feat_a": rng.normal(0, 1, n),
            "feat_b": rng.uniform(0, 100, n),
            "feat_c": rng.integers(0, 10, n),
            "Label": ["BENIGN"] * n_benign + ["DoS"] * n_dos,
        }
    )


def test_pipeline_e2e(tmp_path: Path) -> None:
    """Flujo completo Phase 3: add_segment → split → pipeline → SMOTE → save/load → transform."""
    # ---- Setup fixture sintético -------------------------------
    df = _make_synthetic_dataset(n=500)
    df = add_segment(df, "LAN")  # DATA-05
    X = df.drop(columns=["Label"])
    y = df["Label"]

    # ---- Split 80/20 estratificado (ANTES de resampling) ------
    X_train, X_test, y_train, y_test = stratified_split(
        X, y, test_size=0.2, seed=SEED
    )
    assert len(X_test) == 100, "20% de 500 = 100"
    assert len(X_train) == 400, "80% de 500 = 400"

    # ---- Pipeline imblearn + SMOTE ----------------------------
    numeric = ["feat_a", "feat_b", "feat_c"]
    pipe = build_preprocess_pipeline(
        numeric_features=numeric,
        categorical_features=["segment"],
    )

    # ---- fit_resample en train: SMOTE balancea clases ---------
    X_res, y_res = pipe.fit_resample(X_train, y_train)
    n_benign_res = (y_res == "BENIGN").sum()
    n_dos_res = (y_res == "DoS").sum()
    assert n_benign_res == n_dos_res, (
        f"SMOTE debe balancear: BENIGN={n_benign_res}, DoS={n_dos_res}"
    )

    # ---- Test set intacto (pitfall §1 — leakage guard) --------
    assert len(X_test) == 100, "Test set NO debe verse afectado por SMOTE"

    # ---- Round-trip joblib bundle -----------------------------
    out = tmp_path / "preprocess.pkl"
    save_pipeline(pipe, out, feature_names=list(X_train.columns))
    assert out.exists(), "save_pipeline debe escribir el archivo"

    bundle = load_pipeline(out)
    assert isinstance(bundle, dict)
    for key in ("pipeline", "sklearn_version", "feature_names", "saved_at"):
        assert key in bundle, f"bundle missing key: {key}"
    assert bundle["feature_names"] == list(X_train.columns), (
        "feature_names round-trip debe preservar orden (PITFALLS §14)"
    )

    # ---- transform NO resamplea (solo fit_resample lo hace) ---
    # NOTA imblearn: `pipe.transform(X)` NO está expuesto cuando el último paso
    # es un resampler (SMOTE). La forma canónica de transformar X_test es slicear
    # el pipeline excluyendo el resampler: `pipe[:-1].transform(X_test)`. Esto
    # recorre solo el ColumnTransformer (num MinMax + cat OneHot) y es lo que
    # Phase 4 usará para scorear RF/XGB/AE sobre test set.
    restored_pipe = bundle["pipeline"]
    X_test_transformed = restored_pipe[:-1].transform(X_test)
    assert X_test_transformed.shape[0] == 100, (
        "transform sobre test set debe mantener 100 filas (no SMOTE)"
    )
    # columnas = 3 num (MinMax) + 1 OHE (solo 'LAN' observado en fit; 'WLAN'
    # quedaría como vector 0s por handle_unknown='ignore' si apareciera en test).
    # Este fixture usa add_segment(df, "LAN") → OHE fitteado con 1 sola categoría.
    assert X_test_transformed.shape[1] == 4, (
        "3 num (MinMax) + 1 OHE (segment_LAN) = 4 columnas post-transform "
        "(fixture monocategórico; OHE handle_unknown='ignore' emite 0s si apareciera WLAN)"
    )


def test_e2e_add_segment_survives_split_and_pipeline(tmp_path: Path) -> None:
    """Sanidad: segment='LAN' llega intacto tras split; pipeline consume con OneHotEncoder."""
    df = _make_synthetic_dataset(n=500)
    df = add_segment(df, "LAN")
    X = df.drop(columns=["Label"])
    y = df["Label"]

    X_train, X_test, _, _ = stratified_split(X, y, test_size=0.2, seed=SEED)

    # segment preservado en ambos splits
    assert "segment" in X_train.columns
    assert "segment" in X_test.columns
    assert (X_train["segment"] == "LAN").all()
    assert (X_test["segment"] == "LAN").all()

    # distribución Label preservada por stratify (pre-resampling)
    y_train = df.loc[X_train.index, "Label"]
    n_benign_train = (y_train == "BENIGN").sum()
    n_dos_train = (y_train == "DoS").sum()
    assert n_benign_train == 320, "80% de 400 (train) = 320 BENIGN"
    assert n_dos_train == 80, "20% de 400 (train) = 80 DoS"

    # pipeline instancia sin errores con segment como categorical
    pipe = build_preprocess_pipeline(
        numeric_features=["feat_a", "feat_b", "feat_c"],
        categorical_features=["segment"],
    )
    pipe.fit_resample(X_train, y_train)

    # Persistencia opcional: smoke que tmp_path se usa ≥2 veces
    out = tmp_path / "sanity_check.pkl"
    save_pipeline(pipe, out, feature_names=list(X_train.columns))
    assert out.exists()
