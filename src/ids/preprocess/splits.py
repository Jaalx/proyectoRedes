"""Split estratificado pre-resampling (MODEL-PREP-01).

Gate: este split SIEMPRE sucede ANTES de `imblearn.Pipeline.fit_resample`.
El test set NUNCA ve SMOTE (PITFALLS §1 — leakage catastrófico si se invierte
el orden; métricas infladas artificialmente).

random_state=SEED (42) → reproducibilidad bit-a-bit (SETUP-05, centralizado
en `ids.config.SEED`). `stratify=y` → preserva proporción de clases en ambos
splits — crítico en CICIDS2017 donde BENIGN es ~80% y clases como
Infiltration caen por debajo del 0.01%.
"""
from __future__ import annotations

from typing import Tuple

import pandas as pd
from sklearn.model_selection import train_test_split

from ids.config import SEED


def stratified_split(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.2,
    seed: int = SEED,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Split 80/20 estratificado ANTES de cualquier resampling.

    Args:
        X: DataFrame de features (incluye columna 'segment' categorical).
        y: Series de labels (class target).
        test_size: fracción para test set (default 0.2 = 20%).
        seed: semilla determinista (default ids.config.SEED=42, SETUP-05).

    Returns:
        `(X_train, X_test, y_train, y_test)` — mismo orden que
        `sklearn.model_selection.train_test_split`.
    """
    return train_test_split(
        X,
        y,
        test_size=test_size,
        stratify=y,
        random_state=seed,
        shuffle=True,
    )
