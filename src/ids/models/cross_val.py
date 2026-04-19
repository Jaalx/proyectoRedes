"""Cross-validation helper (MODEL-TRAIN-01/02 soporte, 04-01).

`StratifiedKFold(n_splits=k, random_state=SEED, shuffle=True)` preserva la
proporción de clases en cada fold — crítico para CICIDS2017 fuertemente
desbalanceado (~83% BENIGN). Scoring `f1_macro` (no f1 binario) trata
todas las clases por igual y no enmascara mala performance sobre clases
minoritarias de ataque.

Compatible con `imblearn.pipeline.Pipeline` porque `cross_val_score`
de sklearn clona el estimator en cada fold y llama `fit_resample` cuando
el pipeline lo expone — ese es precisamente el motivo del wrapper
imblearn.Pipeline (sklearn.pipeline.Pipeline bypassa silencioso resamplers
en CV, Phase 3 03-01 gate).
"""
from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.model_selection import StratifiedKFold, cross_val_score

from ids.config import SEED


def run_stratified_cv(
    estimator: Any,
    X: Any,
    y: Any,
    k: int = 5,
    scoring: str = "f1_macro",
) -> np.ndarray:
    """Corre k-fold stratified CV y retorna el score por fold.

    Args:
        estimator: cualquier sklearn estimator con `fit`/`predict`. Acepta
            `imblearn.pipeline.Pipeline` (sklearn clona + imblearn hace
            fit_resample internamente).
        X: features (ndarray o DataFrame). Debe ser consistente con y
            en primera dimensión.
        y: labels (ndarray o Series). Usado para estratificación.
        k: número de folds (default 5 — Phase 4 success criteria #2).
        scoring: scoring string de sklearn (default `f1_macro`).

    Returns:
        `np.ndarray` de shape `(k,)` con los scores float de cada fold.
    """
    cv = StratifiedKFold(n_splits=k, shuffle=True, random_state=SEED)
    scores = cross_val_score(estimator, X, y, cv=cv, scoring=scoring, n_jobs=1)
    return np.asarray(scores, dtype=float)
