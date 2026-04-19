"""Evaluación cross-dataset: degradación sobre capturas propias (MODEL-EVAL-06).

Reporta métricas sobre X_wlan vs baseline LAN. NO oculta degradación —
es parte honesta de la sustentación (DOC-02 limitación #5). El signo
de `degradation[key] = baseline[key] - wlan[key]`:
- positivo → hay degradación en el segmento WLAN vs LAN
- negativo → el modelo mejora en WLAN (raro pero posible con fixtures triviales)

sklearn se importa lazy via `evaluate_classifier` — `import ids.evaluation.cross_dataset`
funciona en dev host sin sklearn.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence


def evaluate_cross_dataset(
    model: Any,
    X_wlan: Any,
    y_wlan: Sequence,
    baseline_metrics: Mapping[str, float],
) -> dict:
    """Evalúa `model.predict(X_wlan)` vs `y_wlan` y compara con baseline.

    Args:
        model: estimator con método `.predict(X)`. Acepta imblearn.Pipeline
            (RF/XGB bundle), Keras Sequential (autoencoder — caller debe
            envolverlo en un clasificador), o dummy model con predict()
            callable para tests.
        X_wlan: features del test set WLAN (DataFrame o ndarray).
        y_wlan: labels verdaderas WLAN (iterable).
        baseline_metrics: dict con métricas baseline (LAN holdout); debe
            incluir al menos {'precision', 'recall', 'f1', 'fpr'}.

    Returns:
        Dict con 3 keys:
            - 'metrics': dict retornado por `evaluate_classifier` sobre WLAN
            - 'baseline': `dict(baseline_metrics)` pasado as-is (inspección auditable)
            - 'degradation': dict con `baseline[k] - wlan_metrics[k]` para cada
              métrica común. Positivo = degradación; negativo = mejora.
    """
    from ids.evaluation.metrics import evaluate_classifier

    y_pred = model.predict(X_wlan)
    wlan_metrics = evaluate_classifier(list(y_wlan), list(y_pred))

    degradation: dict[str, float] = {}
    for key in ("precision", "recall", "f1", "accuracy", "fpr"):
        if key in wlan_metrics and key in baseline_metrics:
            degradation[key] = float(baseline_metrics[key]) - float(wlan_metrics[key])

    return {
        "metrics": wlan_metrics,
        "baseline": dict(baseline_metrics),
        "degradation": degradation,
    }
