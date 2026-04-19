"""XGBoost trainer (MODEL-TRAIN-02, Plan 04-02).

Simétrico a `train_rf`: compone `build_preprocess_pipeline(...)` de Phase 3
con `XGBClassifier` en un único `imblearn.pipeline.Pipeline`. El orden de
pasos es crítico (gate Phase 3 03-01):

    [('preprocessor', ColumnTransformer), ('smote', SMOTE), ('clf', XGBClassifier)]

Nota crítica — encoding de labels:
    XGBClassifier (desde 1.6.x) SOLO acepta labels numéricas y deprecó el
    auto-encoder interno. Cuando `y` contiene strings (p.ej. 'BENIGN'/'DoS'),
    `train_xgb` aplica `LabelEncoder().fit_transform(y)` ANTES de invocar
    `.fit(...)`. El LabelEncoder queda expuesto como atributo
    `pipe.label_encoder_` en el pipeline retornado, para que el consumidor
    (notebook 04-04 o Phase 5) lo empaquete en `ModelBundle['label_encoder']`
    y pueda invertir las predicciones numéricas a strings en Phase 6 inferencia.

Hyperparameters por defecto:
- `n_estimators=100`, `random_state=SEED`, `tree_method='hist'`
  (el más rápido en CPU grande; compatible con Windows lab UD)
- `eval_metric='mlogloss'` (multiclass log-loss; XGBoost auto-ajusta a
  'logloss' para problemas binarios)
- `n_jobs=-1` para paralelismo máximo en training

Semántica `imblearn.Pipeline`:
- En CV: SMOTE se aplica solo a training folds (Phase 3 03-01 gate heredado)
- En scoring holdout: patrón `pipe[:-2].transform(X)` + `clf.predict(...)`
  idéntico a `train_rf` (Phase 3 03-03 pattern)
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from imblearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

from ids.config import SEED
from ids.models.cross_val import run_stratified_cv
from ids.preprocess import build_preprocess_pipeline


def train_xgb(
    X: pd.DataFrame,
    y: "pd.Series | np.ndarray",
    numeric_features: list[str],
    categorical_features: list[str] | None = None,
    n_estimators: int = 100,
    cv_splits: int = 5,
) -> tuple[Pipeline, np.ndarray]:
    """Entrena XGBoost dentro de `imblearn.Pipeline(preprocess + smote + clf)`.

    Args:
        X: DataFrame con numeric + categorical features.
        y: labels string o numéricas. Si son strings (dtype object/unicode),
            se encodean internamente con `LabelEncoder` y el encoder queda
            accesible como `pipe.label_encoder_` en el pipeline retornado.
        numeric_features: columnas post-`drop_leakage_features`.
        categorical_features: default `['segment']` (DATA-05).
        n_estimators: cantidad de boosters (default 100; tests usan 5).
        cv_splits: k de StratifiedKFold (default 5 — MODEL-TRAIN-02).

    Returns:
        `(fitted_pipeline, cv_scores_ndarray)` análogo a `train_rf`. El
        pipeline expone `pipe.label_encoder_` si las labels originales eran
        strings — esto permite al consumidor re-empaquetar en `ModelBundle`:

            pipe, scores = train_xgb(X, y, numeric, cat)
            bundle = {
                ...,
                "label_encoder": getattr(pipe, "label_encoder_", None),
                ...,
            }
    """
    # Lazy import — mantiene el módulo importable en dev host sin xgboost,
    # análogo al patrón `scripts/verify_capture._load_scapy()` de 01-04 y
    # `extract_flows_from_pcap` NFStream lazy-load de 03-02.
    from xgboost import XGBClassifier

    # XGBoost 3.x requiere labels numéricas.
    y_arr = np.asarray(y)
    label_encoder: LabelEncoder | None = None
    if y_arr.dtype.kind in {"U", "O"}:  # unicode / object (strings)
        label_encoder = LabelEncoder()
        y_encoded = label_encoder.fit_transform(y_arr)
    else:
        y_encoded = y_arr

    preprocess: Pipeline = build_preprocess_pipeline(
        numeric_features=numeric_features,
        categorical_features=categorical_features,
    )
    clf = XGBClassifier(
        n_estimators=n_estimators,
        random_state=SEED,
        tree_method="hist",
        eval_metric="mlogloss",
        n_jobs=-1,
    )
    full_pipe: Pipeline = Pipeline(
        steps=list(preprocess.steps) + [("clf", clf)]
    )

    # Cross-validation PRIMERO (cross_val_score clona el pipe por fold)
    cv_scores = run_stratified_cv(
        full_pipe, X, y_encoded, k=cv_splits, scoring="f1_macro"
    )

    # Fit final sobre TODO (X, y_encoded)
    full_pipe.fit(X, y_encoded)

    # Expone el encoder para que el consumidor lo empaquete en ModelBundle
    if label_encoder is not None:
        setattr(full_pipe, "label_encoder_", label_encoder)

    return full_pipe, cv_scores
