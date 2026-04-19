"""Métricas de evaluación con FPR manual (MODEL-EVAL-01).

Paper §VI-E exige reportar FPR junto a Precision/Recall/F1. sklearn no
expone FPR directo en `classification_report`; lo computamos manualmente
desde la confusion matrix para verificabilidad y auditoría.

Fórmula canónica: FPR = FP / (FP + TN)
Edge case: sin negatives (FP+TN==0) → FPR = 0.0 (no NaN — decisión paper).

Lazy import de sklearn dentro de las funciones — permite
`import ids.evaluation.metrics` en dev host sin sklearn; el import solo
se dispara cuando se llama efectivamente `evaluate_classifier` o
`confusion_matrix_stats`.
"""
from __future__ import annotations

from typing import Any


def compute_fpr(tn: int, fp: int) -> float:
    """FPR = FP / (FP + TN). Edge case sin negatives → 0.0.

    Stdlib-only (sin sklearn): útil como helper puro que puede usarse
    fuera de `evaluate_classifier` (p.ej. con confusion matrix ya
    computada externamente).

    Args:
        tn: true negatives.
        fp: false positives.

    Returns:
        FPR ∈ [0.0, 1.0]. Si FP+TN == 0 (no negatives en dataset),
        retorna 0.0 en vez de NaN (decisión del paper — hace el reporte
        estable y serializable a JSON sin custom encoder).
    """
    total_negatives = fp + tn
    if total_negatives == 0:
        return 0.0
    return fp / total_negatives


def confusion_matrix_stats(y_true, y_pred) -> dict[str, Any]:
    """Retorna dict con TN, FP, FN, TP desde sklearn.metrics.confusion_matrix.

    Para clasificación binaria ravelled. Para multiclass, retorna la
    confusion matrix raw (ndarray) bajo la key 'confusion_matrix' — el
    caller decide cómo agregarla (micro vs macro vs one-vs-rest).

    Args:
        y_true: labels verdaderas.
        y_pred: predicciones.

    Returns:
        Dict con keys {'tn','fp','fn','tp'} si el problema es binario;
        {'confusion_matrix': ndarray} si es multiclass.
    """
    from sklearn.metrics import confusion_matrix  # lazy import

    cm = confusion_matrix(y_true, y_pred)
    if cm.shape == (2, 2):
        tn, fp, fn, tp = cm.ravel()
        return {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}
    # Multiclass — devolver cm raw para que el caller decida agregación.
    return {"confusion_matrix": cm}


def evaluate_classifier(y_true, y_pred) -> dict[str, float]:
    """Compute Precision, Recall, F1, Accuracy, FPR. MODEL-EVAL-01.

    Retorna dict con keys: precision, recall, f1, accuracy, fpr.
    FPR computado via `compute_fpr` sobre la confusion matrix — verificable
    manualmente (paper §VI-E).

    Para problemas binarios (cm 2x2): usa `average='binary'` de sklearn
    y FPR directa desde los 4 cuadrantes.

    Para problemas multiclass: usa `average='macro'` en sklearn y FPR
    macro-averaged (promedio de FPR one-vs-rest por clase). Nota: el
    problema canónico de Phase 5 es binario (benigno vs anómalo) pero
    soportamos multiclass por robustez para consumidores futuros.

    Args:
        y_true: labels verdaderas (iterable).
        y_pred: predicciones (iterable, misma longitud).

    Returns:
        Dict con 5 keys: precision, recall, f1, accuracy, fpr. Todos
        `float` ∈ [0.0, 1.0].
    """
    from sklearn.metrics import (
        accuracy_score,
        confusion_matrix,
        f1_score,
        precision_score,
        recall_score,
    )

    cm = confusion_matrix(y_true, y_pred)
    if cm.shape == (2, 2):
        tn, fp, _fn, _tp = cm.ravel()
        fpr = compute_fpr(int(tn), int(fp))
        average = "binary"
    else:
        # Multiclass macro-FPR: promedio de FPR one-vs-rest por clase.
        fprs = []
        for i in range(cm.shape[0]):
            tp = cm[i, i]
            fp_i = cm[:, i].sum() - tp
            fn_i = cm[i, :].sum() - tp
            tn_i = cm.sum() - tp - fp_i - fn_i
            fprs.append(compute_fpr(int(tn_i), int(fp_i)))
        fpr = sum(fprs) / len(fprs) if fprs else 0.0
        average = "macro"

    return {
        "precision": float(
            precision_score(y_true, y_pred, average=average, zero_division=0)
        ),
        "recall": float(
            recall_score(y_true, y_pred, average=average, zero_division=0)
        ),
        "f1": float(f1_score(y_true, y_pred, average=average, zero_division=0)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "fpr": float(fpr),
    }
