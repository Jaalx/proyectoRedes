"""Paired t-test sobre F1 de los 5 folds — defensa estadística del ganador.

`compare_f1_paired_ttest(f1_a, f1_b)` usa `scipy.stats.ttest_rel` que
trata cada fold como un par emparejado (same split, different model).
Retorna `(t_stat, p_value)`; `p < 0.05` sugiere diferencia
estadísticamente significativa — defensa típica en sustentación
académica.

Lazy import de scipy.stats dentro de la función — permite
`import ids.evaluation.statistical` en dev host sin scipy. scipy es
dep transitiva de sklearn 1.8 (pin en requirements.txt) → en el venv del
proyecto siempre estará disponible.
"""
from __future__ import annotations

from typing import Sequence


def compare_f1_paired_ttest(
    f1_folds_a: Sequence[float],
    f1_folds_b: Sequence[float],
) -> tuple[float, float]:
    """Paired t-test entre F1 por fold de dos modelos.

    Args:
        f1_folds_a: F1 scores del modelo A (uno por fold, típicamente k=5).
        f1_folds_b: F1 scores del modelo B (mismo k, pareado por fold).

    Returns:
        `(t_statistic, p_value)`. p < 0.05 → rechazar H0 de medias
        idénticas; el modelo con mayor F1 promedio gana con soporte
        estadístico.

    Raises:
        ValueError: si los vectores tienen longitud distinta o menos de
            2 folds (paired t-test no tiene sentido con 1 par).
    """
    from scipy.stats import ttest_rel  # lazy import

    if len(f1_folds_a) != len(f1_folds_b):
        raise ValueError(
            f"Vectors de longitud distinta: "
            f"len(f1_folds_a)={len(f1_folds_a)} vs len(f1_folds_b)={len(f1_folds_b)}"
        )
    if len(f1_folds_a) < 2:
        raise ValueError(
            f"Se requieren al menos 2 folds para paired t-test; got {len(f1_folds_a)}."
        )

    a = list(f1_folds_a)
    b = list(f1_folds_b)

    # Edge case: vectores idénticos → diferencias todas 0 → scipy.ttest_rel
    # retorna NaN (división 0/0 en std of differences). Matemáticamente la
    # hipótesis nula "medias iguales" NO se rechaza → retornamos explícitamente
    # (0.0, 1.0) para que el consumidor no tenga que filtrar NaN. Esto evita
    # que `p < 0.05` en el notebook 05-02 se evalúe como False sobre un NaN
    # silenciosamente (sería un bug de interpretación académica).
    if all(x == y for x, y in zip(a, b)):
        return 0.0, 1.0

    result = ttest_rel(a, b)
    return float(result.statistic), float(result.pvalue)
