"""RED tests for ids.evaluation.segment_eval (MODEL-EVAL-05).

Desglose por `segment ∈ {LAN, WLAN}` — contribución académica del paper.

Gated con @skip_if_no_sklearn porque `evaluate_by_segment` llama internamente
a `evaluate_classifier` (que usa sklearn.metrics).
"""
from __future__ import annotations

import pytest

from tests.conftest import skip_if_no_sklearn

# Importación que dispara ModuleNotFoundError en RED:
from ids.evaluation.segment_eval import evaluate_by_segment


@skip_if_no_sklearn
def test_evaluate_by_segment_two_segments():
    """2 segmentos presentes; LAN perfecto, WLAN con 1 FN (recall=0.5)."""
    segments = ["LAN", "LAN", "WLAN", "WLAN"]
    y_true = [0, 1, 0, 1]
    y_pred = [0, 1, 0, 0]
    df = evaluate_by_segment(y_true, y_pred, segments)

    assert sorted(df.index.tolist()) == ["LAN", "WLAN"]
    assert {"precision", "recall", "f1", "fpr", "n"}.issubset(df.columns)
    # LAN: (0,0) TN + (1,1) TP → perfect binary F1=1.0
    assert df.loc["LAN", "f1"] == pytest.approx(1.0)
    assert df.loc["LAN", "n"] == 2
    # WLAN: (0,0) TN + (1,0) FN → recall=0/1=0.0
    assert df.loc["WLAN", "recall"] == pytest.approx(0.0)
    assert df.loc["WLAN", "n"] == 2


@skip_if_no_sklearn
def test_evaluate_by_segment_single_segment():
    """Un solo segmento presente → DataFrame de 1 fila."""
    segments = ["LAN", "LAN", "LAN", "LAN"]
    y_true = [0, 1, 0, 1]
    y_pred = [0, 1, 0, 1]
    df = evaluate_by_segment(y_true, y_pred, segments)
    assert len(df) == 1
    assert df.index.tolist() == ["LAN"]
    assert df.loc["LAN", "f1"] == pytest.approx(1.0)
    assert df.loc["LAN", "n"] == 4


@skip_if_no_sklearn
def test_evaluate_by_segment_benign_only_segment_graceful():
    """Segmento con solo clase benigna (sin positivos) → no crash.

    sklearn con `zero_division=0` retorna 0.0 para precision/recall/f1
    cuando no hay positivos en el segmento; el test valida que no haya
    NaN/exception.
    """
    segments = ["LAN", "LAN", "WLAN", "WLAN"]
    y_true = [0, 0, 0, 1]
    y_pred = [0, 0, 0, 1]
    df = evaluate_by_segment(y_true, y_pred, segments)
    # LAN: solo benignos correctos → no positivos; f1 definido como 0.0 por zero_division
    assert "LAN" in df.index
    assert "WLAN" in df.index
    # No crash, no NaN en columnas numéricas críticas
    assert not df["f1"].isna().any()


@skip_if_no_sklearn
def test_evaluate_by_segment_length_mismatch_raises():
    """Longitudes distintas entre y_true/y_pred/segments — fail loud."""
    with pytest.raises(ValueError):
        evaluate_by_segment([0, 1], [0, 1], ["LAN"])
