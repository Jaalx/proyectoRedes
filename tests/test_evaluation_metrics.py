"""RED tests for ids.evaluation.metrics (MODEL-EVAL-01).

Contratos esperados (Plan 05-01):
- `compute_fpr(tn, fp) -> float` con edge case sin negatives → 0.0 (no NaN).
- `evaluate_classifier(y_true, y_pred) -> dict` con keys
  {precision, recall, f1, accuracy, fpr}, FPR verificable contra confusion matrix.

Fixtures sintéticos inline; sin dataset real. Los tests sklearn-dependent
usan `@skip_if_no_sklearn` (marker compartido en tests/conftest.py).
"""
from __future__ import annotations

import pytest

from tests.conftest import skip_if_no_sklearn

# Importación que dispara ModuleNotFoundError en RED:
from ids.evaluation.metrics import compute_fpr, evaluate_classifier


def test_compute_fpr_basic():
    """FPR = FP / (FP + TN). Edge case sin negatives → 0.0 (no NaN)."""
    assert compute_fpr(tn=80, fp=20) == pytest.approx(0.2)
    assert compute_fpr(tn=100, fp=0) == 0.0
    # Edge case: no negatives, definido como 0.0 (no NaN) — decisión paper.
    assert compute_fpr(tn=0, fp=0) == 0.0


def test_compute_fpr_all_false_positives():
    """Todos los negativos son FP → FPR = 1.0."""
    assert compute_fpr(tn=0, fp=50) == pytest.approx(1.0)


@skip_if_no_sklearn
def test_evaluate_classifier_returns_five_keys():
    """y_true=[0,0,0,1,1,1,1]; y_pred=[0,1,0,1,0,1,1] → TN=2,FP=1,FN=1,TP=3.

    FPR = 1/(1+2) = 0.333...
    Precision = 3/4 = 0.75; Recall = 3/4 = 0.75; F1 = 0.75; Accuracy = 5/7.
    """
    y_true = [0, 0, 0, 1, 1, 1, 1]
    y_pred = [0, 1, 0, 1, 0, 1, 1]
    metrics = evaluate_classifier(y_true, y_pred)

    assert set(metrics.keys()) >= {"precision", "recall", "f1", "accuracy", "fpr"}
    assert metrics["fpr"] == pytest.approx(1 / 3, rel=1e-3)
    assert metrics["accuracy"] == pytest.approx(5 / 7, rel=1e-3)
    assert metrics["precision"] == pytest.approx(0.75, rel=1e-3)
    assert metrics["recall"] == pytest.approx(0.75, rel=1e-3)
    assert metrics["f1"] == pytest.approx(0.75, rel=1e-3)


@skip_if_no_sklearn
def test_evaluate_classifier_perfect_predictions():
    """Predicciones perfectas → precision=recall=f1=accuracy=1.0, fpr=0.0."""
    y = [0, 0, 1, 1, 0, 1]
    metrics = evaluate_classifier(y, y)
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 1.0
    assert metrics["accuracy"] == 1.0
    assert metrics["fpr"] == 0.0
