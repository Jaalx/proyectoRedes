"""RED tests for ids.evaluation.winner (MODEL-EVAL-03).

Criterio paper §VI-E: "mayor F1 con menor FPR" — lexicographic sort con
F1 descendente (prioridad 1) y FPR ascendente (desempate).

Puro stdlib; no requiere sklearn. Sin marker.
"""
from __future__ import annotations

import pytest

# Importación que dispara ModuleNotFoundError en RED:
from ids.evaluation.winner import select_winner


def test_select_winner_higher_f1_wins():
    """Paper §VI-E: mayor F1 gana, incluso si su FPR es mayor. Prioridad lex."""
    metrics = [
        {"model_type": "rf", "f1": 0.92, "fpr": 0.03},
        {"model_type": "xgb", "f1": 0.94, "fpr": 0.05},
    ]
    assert select_winner(metrics) == "xgb"


def test_select_winner_f1_tie_broken_by_lower_fpr():
    """Empate en F1 → gana el de menor FPR."""
    metrics = [
        {"model_type": "rf", "f1": 0.90, "fpr": 0.02},
        {"model_type": "xgb", "f1": 0.90, "fpr": 0.04},
    ]
    assert select_winner(metrics) == "rf"


def test_select_winner_three_way_with_tie():
    """Tres candidatos; gana el que tiene mayor F1; XGB y AE empatan en F1
    pero XGB tiene menor FPR → XGB ganaría si no hubiera un RF con F1 mayor."""
    metrics = [
        {"model_type": "rf", "f1": 0.95, "fpr": 0.06},
        {"model_type": "xgb", "f1": 0.93, "fpr": 0.02},
        {"model_type": "autoencoder", "f1": 0.93, "fpr": 0.09},
    ]
    assert select_winner(metrics) == "rf"


def test_select_winner_empty_list_raises():
    """Lista vacía — fail loud con ValueError."""
    with pytest.raises(ValueError):
        select_winner([])


def test_select_winner_missing_key_raises():
    """Dict sin key 'f1' — fail loud."""
    with pytest.raises(ValueError):
        select_winner([{"model_type": "rf", "fpr": 0.03}])
