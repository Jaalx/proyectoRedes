"""Random Forest trainer (MODEL-TRAIN-01, Plan 04-02).

Compone el preprocess pipeline de Phase 3 (`ColumnTransformer MinMax+OHE` +
`SMOTE`) con `RandomForestClassifier` en un único `imblearn.pipeline.Pipeline`.
El orden de pasos es crítico (gate Phase 3 03-01):

    [('preprocessor', ColumnTransformer), ('smote', SMOTE), ('clf', RandomForest)]

Semántica `imblearn.Pipeline`:
- En `fit(X, y)`: preprocessor.fit_transform → SMOTE.fit_resample → clf.fit
- En CV (`cross_val_score`): SMOTE se aplica SOLO a training folds; test folds
  nunca ven datos resampleados (blindaje contra PITFALLS §1, Phase 3 03-01 gate
  heredado). `sklearn.pipeline.Pipeline` bypassa silenciosamente el resampler y
  infla las métricas de CV — por eso Phase 3 enforcea `imblearn.Pipeline`.
- En scoring sobre holdout: `pipe.transform(X)` lanza AttributeError porque
  SMOTE no expone transform. La forma canónica establecida en Phase 3 03-03
  (`tests/test_pipeline_e2e.py`) es:

      X_transformed = pipe[:-2].transform(X)          # solo preprocessor
      preds = pipe.named_steps['clf'].predict(X_transformed)

Este patrón `pipe[:-2]` se hereda a Phase 5 (evaluación sobre holdout) y
Phase 6 (inferencia API `/classify`).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from imblearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier

from ids.config import SEED
from ids.models.cross_val import run_stratified_cv
from ids.preprocess import build_preprocess_pipeline


def train_rf(
    X: pd.DataFrame,
    y: "pd.Series | np.ndarray",
    numeric_features: list[str],
    categorical_features: list[str] | None = None,
    n_estimators: int = 100,
    cv_splits: int = 5,
) -> tuple[Pipeline, np.ndarray]:
    """Entrena un RandomForest dentro de `imblearn.Pipeline(preprocess + smote + clf)`.

    Args:
        X: DataFrame con `numeric_features` + `categorical_features` (default
            ['segment'] si None).
        y: labels (Series o ndarray). String labels OK — RandomForest las
            maneja nativamente.
        numeric_features: columnas numéricas post-`drop_leakage_features`.
        categorical_features: default `['segment']` (DATA-05).
        n_estimators: cantidad de árboles (default 100; los tests usan 5).
        cv_splits: k de StratifiedKFold (default 5 — MODEL-TRAIN-01).

    Returns:
        `(fitted_pipeline, cv_scores_ndarray)` donde `cv_scores` tiene shape
        `(cv_splits,)` y scoring `f1_macro`. El pipeline queda fitteado sobre
        todo (X, y) al final (listo para serialización en bundle).
    """
    preprocess: Pipeline = build_preprocess_pipeline(
        numeric_features=numeric_features,
        categorical_features=categorical_features,
    )
    clf = RandomForestClassifier(
        n_estimators=n_estimators,
        random_state=SEED,
        n_jobs=-1,
    )
    full_pipe: Pipeline = Pipeline(
        steps=list(preprocess.steps) + [("clf", clf)]
    )

    # Cross-validation PRIMERO — cross_val_score clona el pipe por fold;
    # imblearn.Pipeline garantiza que SMOTE se aplica solo al training fold.
    cv_scores = run_stratified_cv(
        full_pipe, X, y, k=cv_splits, scoring="f1_macro"
    )

    # Fit final sobre TODO (X, y) — este es el pipeline que se serializa.
    full_pipe.fit(X, y)

    return full_pipe, cv_scores
