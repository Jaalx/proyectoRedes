"""Tests para train_xgb (MODEL-TRAIN-02, 04-02).

TODOS los tests gated con `@skip_if_no_xgboost` (xgboost 3.2.0 requiere libomp;
probable que falte en dev host macOS arm64 sin `brew install libomp`). En lab UD
Windows con pin de requirements.txt, todos corren verdes.

Simétrico a `tests/test_models_rf.py`: fixture sintético N=500, n_estimators=5
para ejecución <3s, patrón `pipe[:-2].transform(X)` + `clf.predict(...)` heredado
de Phase 3 03-03.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from tests.conftest import skip_if_no_sklearn, skip_if_no_xgboost


def _make_dataset(n: int = 500, seed: int = 42) -> tuple[pd.DataFrame, pd.Series]:
    """Mismo fixture sintético de test_models_rf.py (duplicado deliberado para aislar)."""
    rng = np.random.default_rng(seed)
    X = pd.DataFrame(
        {
            "feat_a": rng.standard_normal(n),
            "feat_b": rng.uniform(0, 100, n),
            "feat_c": rng.integers(0, 10, n).astype(float),
            "segment": np.array(["LAN"] * n),
        }
    )
    y = pd.Series(np.where(rng.random(n) < 0.8, "BENIGN", "DoS"), name="Label")
    return X, y


NUMERIC = ["feat_a", "feat_b", "feat_c"]
CATEGORICAL = ["segment"]


@skip_if_no_sklearn
@skip_if_no_xgboost
def test_train_xgb_returns_fitted_pipeline_and_scores():
    """train_xgb retorna (fitted_pipe, cv_scores) con shape (5,) floats en [0, 1]."""
    from imblearn.pipeline import Pipeline

    from ids.models.xgb import train_xgb

    X, y = _make_dataset()
    pipe, scores = train_xgb(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)

    assert isinstance(pipe, Pipeline)
    assert isinstance(scores, np.ndarray)
    assert scores.shape == (5,)
    assert scores.dtype.kind == "f"
    assert np.all((scores >= 0.0) & (scores <= 1.0))


@skip_if_no_sklearn
@skip_if_no_xgboost
def test_train_xgb_pipeline_contains_smote_before_clf():
    """Orden: preprocessor → smote → clf (XGBClassifier)."""
    from imblearn.over_sampling import SMOTE
    from xgboost import XGBClassifier

    from ids.models.xgb import train_xgb

    X, y = _make_dataset()
    pipe, _ = train_xgb(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)

    step_names = [name for name, _ in pipe.steps]
    assert step_names == ["preprocessor", "smote", "clf"]
    assert isinstance(pipe.named_steps["smote"], SMOTE)
    assert isinstance(pipe.named_steps["clf"], XGBClassifier)


@skip_if_no_sklearn
@skip_if_no_xgboost
def test_train_xgb_is_reproducible():
    """Dos llamadas con la misma data → cv_scores idénticos (SEED=42 propagado)."""
    from ids.models.xgb import train_xgb

    X, y = _make_dataset()
    _, a = train_xgb(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)
    _, b = train_xgb(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)
    np.testing.assert_array_almost_equal(a, b, decimal=10)


@skip_if_no_sklearn
@skip_if_no_xgboost
def test_train_xgb_pipeline_predicts_on_holdout_via_slicing():
    """XGBClassifier requiere labels numéricas (encodedas internamente por
    train_xgb). El patrón pipe[:-2].transform(X) + clf.predict(...) funciona
    igual que con RF — las predicciones devuelven numeric labels (no strings)."""
    from ids.models.xgb import train_xgb

    X, y = _make_dataset()
    pipe, _ = train_xgb(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)

    X_transformed = pipe[:-2].transform(X)
    preds = pipe.named_steps["clf"].predict(X_transformed)
    assert len(preds) == len(X)
    # Predictions son numéricas (LabelEncoded 0/1 para binary); el consumidor
    # recupera strings via `pipe.label_encoder_.inverse_transform(preds)`.
    unique_preds = set(np.asarray(preds).tolist())
    assert len(unique_preds) <= 2  # binary problem


@skip_if_no_sklearn
@skip_if_no_xgboost
def test_train_xgb_bundle_roundtrip(tmp_path):
    """Bundle round-trip preserva el pipeline entrenado + produce las mismas predicciones."""
    from sklearn.preprocessing import LabelEncoder

    from ids.models.bundle import load_model_bundle, save_model_bundle
    from ids.models.xgb import train_xgb

    X, y = _make_dataset()
    le = LabelEncoder().fit(y)
    pipe, scores = train_xgb(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)
    preds_before = pipe.named_steps["clf"].predict(pipe[:-2].transform(X.head(50)))

    bundle = {
        "model": pipe,
        "model_type": "xgb",
        "label_encoder": le,
        "feature_names": list(X.columns),
        "sklearn_version": "1.8.0",
        "threshold": None,
        "saved_at": "2026-04-19T00:00:00+00:00",
        "cv_mean_f1": float(scores.mean()),
    }
    path = tmp_path / "xgboost.pkl"
    save_model_bundle(bundle, path)
    loaded = load_model_bundle(path)

    assert loaded["model_type"] == "xgb"
    assert loaded["feature_names"] == list(X.columns)
    pipe_loaded = loaded["model"]
    preds_after = pipe_loaded.named_steps["clf"].predict(
        pipe_loaded[:-2].transform(X.head(50))
    )
    np.testing.assert_array_equal(preds_before, preds_after)
