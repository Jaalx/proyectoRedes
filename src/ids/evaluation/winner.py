"""Selección del ganador — Paper §VI-E: "mayor F1 con menor FPR".

Implementación: lexicographic sort con F1 descendente como criterio
primario y FPR ascendente como tiebreaker.

Puro stdlib (sin sklearn/scipy) — el ranking es aritmética trivial sobre
dicts. No necesita lazy import ni marker pytest.

Consumidores:
- `notebooks/04_evaluation.ipynb` (Plan 05-02) — al final del notebook
- `scripts/export_winner.py` (Plan 05-03) — para generar `data/models/winner.pkl`
"""
from __future__ import annotations

from typing import Sequence


def select_winner(models_metrics: Sequence[dict]) -> str:
    """Selecciona el modelo con mayor F1; desempata con menor FPR.

    Criterio paper §VI-E: "mayor F1 con menor FPR" — interpretado como
    orden lexicográfico (F1 descendente, FPR ascendente).

    Args:
        models_metrics: secuencia de dicts. Cada dict debe contener al
            menos las keys {'model_type', 'f1', 'fpr'}. Otras keys
            (accuracy, precision, recall, cv_mean_f1, ...) se preservan
            pero se ignoran en el ranking.

    Returns:
        `model_type` del ganador como string (p.ej. 'rf', 'xgb',
        'autoencoder').

    Raises:
        ValueError: si la lista es vacía o algún dict carece de keys
            requeridas (fail-loud consistente con el patrón Phase 3
            `load_pipeline` que valida las 4 keys del bundle).
    """
    if not models_metrics:
        raise ValueError("models_metrics vacío — no hay candidatos.")

    required = {"model_type", "f1", "fpr"}
    for m in models_metrics:
        missing = required - set(m.keys())
        if missing:
            raise ValueError(
                f"Metric dict incompleto — faltan keys: {sorted(missing)}. "
                f"Got: {sorted(m.keys())}"
            )

    # Lex sort: mayor F1 gana (negamos para sort ascendente);
    # menor FPR desempata (ya ascendente). El primer elemento tras sort
    # es el ganador.
    ranked = sorted(models_metrics, key=lambda m: (-m["f1"], m["fpr"]))
    return str(ranked[0]["model_type"])
