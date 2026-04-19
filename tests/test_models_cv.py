"""Tests de cross-validation helper (MODEL-TRAIN-01/02 soporte, 04-01).

Usa RandomForestClassifier como estimator dummy (sklearn always-on). XGBoost
y TensorFlow NO se importan aquí — son problema de 04-02/04-03.
"""
from __future__ import annotations

import numpy as np
import pytest
from tests.conftest import skip_if_no_sklearn


@skip_if_no_sklearn
def test_run_stratified_cv_returns_k_scores():
    """k=5 retorna ndarray shape (5,) con floats en [0, 1]."""
    from sklearn.ensemble import RandomForestClassifier

    from ids.models.cross_val import run_stratified_cv

    rng = np.random.default_rng(42)
    n = 200
    X = rng.standard_normal((n, 5))
    y = np.where(rng.random(n) < 0.5, "BENIGN", "DoS")
    est = RandomForestClassifier(n_estimators=10, random_state=42)

    scores = run_stratified_cv(est, X, y, k=5)

    assert isinstance(scores, np.ndarray)
    assert scores.shape == (5,)
    assert scores.dtype.kind == "f"
    assert np.all((scores >= 0.0) & (scores <= 1.0))


@skip_if_no_sklearn
def test_run_stratified_cv_is_deterministic():
    """Dos llamadas con el mismo estimator + misma data → scores idénticos
    (garantiza StratifiedKFold(random_state=SEED) fijo)."""
    from sklearn.ensemble import RandomForestClassifier

    from ids.models.cross_val import run_stratified_cv

    rng = np.random.default_rng(42)
    X = rng.standard_normal((200, 5))
    y = np.where(rng.random(200) < 0.5, "BENIGN", "DoS")

    def _score():
        est = RandomForestClassifier(n_estimators=10, random_state=42)
        return run_stratified_cv(est, X, y, k=5)

    a = _score()
    b = _score()
    np.testing.assert_array_almost_equal(a, b, decimal=10)
