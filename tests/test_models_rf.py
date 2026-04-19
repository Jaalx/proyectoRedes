"""Tests para train_rf (MODEL-TRAIN-01, 04-02).

Fixture sintético N=500, 3 numéricas + segment='LAN' + Label 80% BENIGN / 20% DoS.
n_estimators=5 para que cada test corra <3s. SEED=42 para reproducibilidad.

Patrón slicing heredado de Phase 3 03-03 (`tests/test_pipeline_e2e.py`): el
scoring sobre holdout usa `pipe[:-2].transform(X)` + `pipe.named_steps['clf']
.predict(...)` para excluir SMOTE (step 2) del flujo de inferencia.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from tests.conftest import skip_if_no_sklearn


def _make_dataset(n: int = 500, seed: int = 42) -> tuple[pd.DataFrame, pd.Series]:
    """Fixture compartido con 04-03 pero inlined para evitar coupling de tests."""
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
def test_train_rf_returns_fitted_pipeline_and_scores():
    """train_rf retorna (fitted_pipe, cv_scores) con shape (5,) floats en [0, 1]."""
    from imblearn.pipeline import Pipeline

    from ids.models.rf import train_rf

    X, y = _make_dataset()
    pipe, scores = train_rf(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)

    assert isinstance(pipe, Pipeline)
    assert isinstance(scores, np.ndarray)
    assert scores.shape == (5,)
    assert scores.dtype.kind == "f"
    assert np.all((scores >= 0.0) & (scores <= 1.0))
    # pipe ya está fitteado (train_rf invoca .fit(X, y) al final)
    assert hasattr(pipe, "named_steps")


@skip_if_no_sklearn
def test_train_rf_pipeline_contains_smote_before_clf():
    """Orden: preprocessor (ColumnTransformer) → smote (SMOTE) → clf (RandomForestClassifier)."""
    from imblearn.over_sampling import SMOTE
    from sklearn.ensemble import RandomForestClassifier

    from ids.models.rf import train_rf

    X, y = _make_dataset()
    pipe, _ = train_rf(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)

    step_names = [name for name, _ in pipe.steps]
    assert step_names == ["preprocessor", "smote", "clf"]
    assert isinstance(pipe.named_steps["smote"], SMOTE)
    assert isinstance(pipe.named_steps["clf"], RandomForestClassifier)


@skip_if_no_sklearn
def test_train_rf_is_reproducible():
    """Dos llamadas con la misma data → cv_scores idénticos (SEED=42 propagado)."""
    from ids.models.rf import train_rf

    X, y = _make_dataset()
    _, scores_a = train_rf(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)
    _, scores_b = train_rf(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)
    np.testing.assert_array_almost_equal(scores_a, scores_b, decimal=10)


@skip_if_no_sklearn
def test_train_rf_pipeline_predicts_on_holdout_via_slicing():
    """Heredado de Phase 3 03-03: `pipe[:-2].transform(X)` excluye SMOTE + clf;
    `pipe.named_steps['clf'].predict(...)` es el patrón canónico de scoring holdout.

    CRÍTICO: `pipe.transform(X)` lanza AttributeError porque SMOTE (step 2) no
    expone transform; `pipe[:-1].transform(X)` también falla porque SMOTE sigue
    siendo último paso del slice. La forma canónica es slicear hasta el índice
    ANTES de SMOTE (`pipe[:-2]` = solo preprocessor) y luego llamar al clf
    directamente sobre las features ya transformadas.
    """
    from ids.models.rf import train_rf

    X, y = _make_dataset()
    pipe, _ = train_rf(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)

    X_transformed = pipe[:-2].transform(X)
    preds = pipe.named_steps["clf"].predict(X_transformed)
    assert len(preds) == len(X)
    assert set(preds).issubset({"BENIGN", "DoS"})


@skip_if_no_sklearn
def test_train_rf_bundle_roundtrip(tmp_path):
    """Bundle round-trip preserva el pipeline entrenado + produce las mismas predicciones."""
    from sklearn.preprocessing import LabelEncoder

    from ids.models.bundle import load_model_bundle, save_model_bundle
    from ids.models.rf import train_rf

    X, y = _make_dataset()
    le = LabelEncoder().fit(y)
    pipe, scores = train_rf(X, y, NUMERIC, CATEGORICAL, n_estimators=5, cv_splits=5)

    # Predicciones pre-save (sobre un subset de 50 filas)
    preds_before = pipe.named_steps["clf"].predict(pipe[:-2].transform(X.head(50)))

    bundle = {
        "model": pipe,
        "model_type": "rf",
        "label_encoder": le,
        "feature_names": list(X.columns),
        "sklearn_version": "1.8.0",
        "threshold": None,
        "saved_at": "2026-04-19T00:00:00+00:00",
        "cv_mean_f1": float(scores.mean()),
    }
    path = tmp_path / "random_forest.pkl"
    save_model_bundle(bundle, path)
    loaded = load_model_bundle(path)

    assert loaded["model_type"] == "rf"
    assert loaded["feature_names"] == list(X.columns)
    assert abs(loaded["cv_mean_f1"] - float(scores.mean())) < 1e-10

    # Predicciones post-load deben coincidir (determinismo del estimator entrenado)
    pipe_loaded = loaded["model"]
    preds_after = pipe_loaded.named_steps["clf"].predict(
        pipe_loaded[:-2].transform(X.head(50))
    )
    np.testing.assert_array_equal(preds_before, preds_after)
