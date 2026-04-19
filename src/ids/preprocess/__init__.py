"""Submódulo preprocess (CRISP-DM Fase 3).

Helpers testeables consumidos por `notebooks/02_preparation.ipynb` (Plan 03-03)
y por Phase 4 (training). API pública re-exportada desde pipeline, splits y
serialization. Blindaje contra pitfalls letales §1 (SMOTE leakage) y §2
(scaler leakage) vía imblearn.Pipeline + ColumnTransformer.

Contratos fuertes (tests en tests/test_preprocess_*.py):
- `build_preprocess_pipeline(numeric, categorical) -> imblearn.Pipeline`
- `stratified_split(X, y, test_size=0.2, seed=42) -> (X_tr, X_te, y_tr, y_te)`
- `save_pipeline(pipe, path, feature_names) -> None`
- `load_pipeline(path) -> dict` (keys: pipeline/sklearn_version/feature_names/saved_at)
"""
from ids.preprocess.pipeline import build_preprocess_pipeline
from ids.preprocess.serialization import load_pipeline, save_pipeline
from ids.preprocess.splits import stratified_split

__all__ = [
    "build_preprocess_pipeline",
    "load_pipeline",
    "save_pipeline",
    "stratified_split",
]
