"""RED tests for ids.evaluation.cross_dataset (MODEL-EVAL-06).

Reporta degradación de métricas sobre capturas propias WLAN vs baseline LAN.
Parte honesta de la sustentación: no oculta la degradación — la cuantifica.

Gated con @skip_if_no_sklearn porque `evaluate_cross_dataset` llama
internamente a `evaluate_classifier`.
"""
from __future__ import annotations

import pytest

from tests.conftest import skip_if_no_sklearn

# Importación que dispara ModuleNotFoundError en RED:
from ids.evaluation.cross_dataset import evaluate_cross_dataset


class _DummyZeroModel:
    """Modelo dummy que siempre predice 0 (benigno)."""

    def predict(self, X):
        return [0] * len(X)


class _DummyPerfectModel:
    """Modelo dummy que simula predicciones perfectas — devuelve y_true."""

    def __init__(self, y_true):
        self._y = list(y_true)

    def predict(self, X):
        return list(self._y)


@skip_if_no_sklearn
def test_evaluate_cross_dataset_reports_degradation_keys():
    """Resultado contiene keys {metrics, degradation, baseline}."""
    model = _DummyZeroModel()
    X_wlan = [[0.0]] * 10
    y_wlan = [0] * 7 + [1] * 3  # 7 benign + 3 attack
    baseline = {
        "precision": 0.95,
        "recall": 0.95,
        "f1": 0.95,
        "accuracy": 0.95,
        "fpr": 0.02,
    }
    result = evaluate_cross_dataset(model, X_wlan, y_wlan, baseline)

    assert set(result.keys()) >= {"metrics", "degradation", "baseline"}
    # Degradación en f1: baseline - wlan_metrics
    assert result["degradation"]["f1"] == pytest.approx(
        baseline["f1"] - result["metrics"]["f1"]
    )


@skip_if_no_sklearn
def test_evaluate_cross_dataset_perfect_predictions_no_degradation():
    """Predicciones perfectas → degradation['f1'] ≤ 0 (no degradación o mejora)."""
    y_wlan = [0, 0, 1, 1, 0, 1]
    model = _DummyPerfectModel(y_wlan)
    X_wlan = [[0.0]] * len(y_wlan)
    baseline = {
        "precision": 0.95,
        "recall": 0.95,
        "f1": 0.95,
        "accuracy": 0.95,
        "fpr": 0.02,
    }
    result = evaluate_cross_dataset(model, X_wlan, y_wlan, baseline)
    # Modelo perfecto: metrics["f1"] = 1.0, baseline 0.95 → degradation = -0.05 ≤ 0
    assert result["degradation"]["f1"] <= 0
    assert result["metrics"]["f1"] == pytest.approx(1.0)


@skip_if_no_sklearn
def test_evaluate_cross_dataset_baseline_passed_through():
    """El baseline se devuelve as-is (inspección auditable)."""
    model = _DummyZeroModel()
    X_wlan = [[0.0]] * 5
    y_wlan = [0, 0, 1, 0, 1]
    baseline = {"precision": 0.9, "recall": 0.9, "f1": 0.9, "accuracy": 0.9, "fpr": 0.05}
    result = evaluate_cross_dataset(model, X_wlan, y_wlan, baseline)
    assert result["baseline"] == baseline
