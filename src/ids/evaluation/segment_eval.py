"""Evaluación segmentada por `segment ∈ {LAN, WLAN}` (MODEL-EVAL-05).

Gráfico académico que sustenta la contribución diferencial del paper:
modelo entrenado con CICIDS2017 (LAN) evaluado sobre capturas propias
(WLAN) para cuantificar el trade-off cross-subnet.

Retorna DataFrame (no dict) para integración directa con
`st.dataframe` en Phase 7 dashboard y `plotly.express.bar` en el
notebook 05-02.

pandas es dep core del proyecto (pin 2.2.3) → import top-level es
aceptable. sklearn se importa lazy dentro de `evaluate_classifier`.
"""
from __future__ import annotations

from typing import Sequence

import pandas as pd


def evaluate_by_segment(
    y_true: Sequence,
    y_pred: Sequence,
    segments: Sequence[str],
) -> pd.DataFrame:
    """Agrupa (y_true, y_pred) por segmento y retorna DataFrame con métricas.

    Args:
        y_true: labels verdaderas.
        y_pred: predicciones (misma longitud que y_true).
        segments: valores en {'LAN', 'WLAN'} (u otros) — misma longitud.

    Returns:
        DataFrame indexado por segmento con columnas
        `['precision', 'recall', 'f1', 'fpr', 'n']`. `n` es el número de
        filas en el segmento.

    Raises:
        ValueError: si los tres arrays tienen longitudes distintas.
    """
    from ids.evaluation.metrics import evaluate_classifier

    if not (len(y_true) == len(y_pred) == len(segments)):
        raise ValueError(
            f"Longitudes distintas: y_true={len(y_true)}, y_pred={len(y_pred)}, "
            f"segments={len(segments)}"
        )

    df_in = pd.DataFrame(
        {
            "y_true": list(y_true),
            "y_pred": list(y_pred),
            "segment": list(segments),
        }
    )

    rows = []
    for seg, group in df_in.groupby("segment"):
        metrics = evaluate_classifier(
            group["y_true"].tolist(), group["y_pred"].tolist()
        )
        metrics["n"] = int(len(group))
        metrics["segment"] = seg
        rows.append(metrics)

    return pd.DataFrame(rows).set_index("segment")[
        ["precision", "recall", "f1", "fpr", "n"]
    ]
