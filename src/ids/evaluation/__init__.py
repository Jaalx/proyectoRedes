"""Submódulo evaluation (CRISP-DM Fase 5).

Helpers puros para evaluación de modelos y selección del ganador.
Consumido por `notebooks/04_evaluation.ipynb` (Plan 05-02) y por scripts
de export del ganador (Plan 05-03).

Contratos (tests en tests/test_evaluation_*.py):
- `evaluate_classifier(y_true, y_pred) -> dict`
- `compute_fpr(tn, fp) -> float`
- `confusion_matrix_stats(y_true, y_pred) -> dict`
- `select_winner(models_metrics) -> str`
- `compare_f1_paired_ttest(f1_a, f1_b) -> (t, p)`
- `evaluate_by_segment(y_true, y_pred, segments) -> DataFrame`
- `evaluate_cross_dataset(model, X, y, baseline) -> dict`

Decisión arquitectónica: sklearn/scipy se importan LAZY dentro de cada
función (no a nivel top-level) → `import ids.evaluation` no crashea en
dev host sin sklearn instalado. Patrón heredado de Phase 3
`ids.features.flow_extractor` (lazy NFStream) y Phase 4 `ids.models.bundle`
(lazy keras.load_model).
"""
from ids.evaluation.cross_dataset import evaluate_cross_dataset
from ids.evaluation.metrics import (
    compute_fpr,
    confusion_matrix_stats,
    evaluate_classifier,
)
from ids.evaluation.segment_eval import evaluate_by_segment
from ids.evaluation.statistical import compare_f1_paired_ttest
from ids.evaluation.winner import select_winner

__all__ = [
    "compare_f1_paired_ttest",
    "compute_fpr",
    "confusion_matrix_stats",
    "evaluate_by_segment",
    "evaluate_classifier",
    "evaluate_cross_dataset",
    "select_winner",
]
