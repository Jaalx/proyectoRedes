# Phase 4: Modelado — RF + XGBoost + Autoencoder (k=5 CV) - Context

**Gathered:** 2026-04-19
**Status:** Ready for planning
**Mode:** Auto-generated (autonomous chain, skip_discuss)

<domain>
## Phase Boundary

CRISP-DM Fase 4 — entrenamiento de los 3 algoritmos comprometidos (Paper §VI-D):
1. **Random Forest** dentro de `imblearn.Pipeline` con `StratifiedKFold(n_splits=5, random_state=42)`
2. **XGBoost** idem — mismo pipeline, mismo k=5 CV
3. **Autoencoder (Keras 3 + TF 2.21)** sobre tráfico benigno exclusivamente; split interno train/val/test 70/15/15; threshold = percentil 95/99 de error de reconstrucción en VAL (no test)

Los 3 artefactos serializados con bundle metadata (`LabelEncoder`, `feature_names`, `sklearn_version`) para prevenir pickle version mismatch (PITFALLS §10).

**No entrega:** evaluación/selección del ganador (Phase 5), API (Phase 6), dashboard (Phase 7).

**Gate runtime:** El entrenamiento requiere el dataset LYCOS-IDS2017 descargado (operator gate de Phase 1). Como las fases previas, este phase entrega CÓDIGO + tests con fixture sintético; la corrida real sobre dataset grande queda deferida al lab UD.
</domain>

<decisions>
## Implementation Decisions — Claude's Discretion

### Submódulo `src/ids/models/`

```
src/ids/models/
    __init__.py              # Re-exporta: train_rf, train_xgb, train_autoencoder, save_model_bundle, load_model_bundle, ModelBundle
    rf.py                    # train_rf(X, y, cv_splits=5) → (model, cv_scores)
    xgb.py                   # train_xgb(X, y, cv_splits=5) → (model, cv_scores)
    autoencoder.py           # train_autoencoder(X_benign, val_split=0.15, threshold_percentile=95) → (model, threshold)
    cross_val.py             # run_stratified_cv(estimator, X, y, k=5) → ndarray de scores
    bundle.py                # save_model_bundle(obj, path, metadata), load_model_bundle(path) → ModelBundle
```

### Pipelines concretos

**RF y XGB:**
- Reutilizan `build_preprocess_pipeline()` de Phase 3 pero intercambian el paso final: en vez de SMOTE, añaden el clasificador al final del imblearn Pipeline. Patrón:
  ```python
  from imblearn.pipeline import Pipeline
  full = Pipeline(preprocess.steps + [("clf", RandomForestClassifier(n_estimators=100, random_state=42))])
  ```
- SMOTE sigue dentro del pipeline antes del classifier (se activa solo en fit, no en predict — el behavior de imblearn.Pipeline).

**Autoencoder:**
- Arquitectura 4 capas densas: input → 64 → 32 → 64 → output (reconstruction). Activation ReLU internal, linear en output.
- Entrenamiento sobre BENIGN rows únicamente. Early stopping con `val_loss`.
- Threshold = percentile 95 de reconstruction_error en val split.
- Serialización: `model.save(path.with_suffix('.keras'))` + sidecar JSON con threshold.

### Serialización bundle (previene PITFALLS §10)

```python
ModelBundle = TypedDict({
    "model": Any,                  # sklearn estimator o Keras model
    "model_type": Literal["rf", "xgb", "autoencoder"],
    "label_encoder": LabelEncoder, # solo RF/XGB
    "feature_names": list[str],
    "sklearn_version": str,        # o "keras_version" si es AE
    "threshold": float | None,     # solo AE
    "saved_at": str,
    "cv_mean_f1": float | None,    # resumen del CV k=5
})
```

Save: joblib para RF/XGB; `model.save()` para Keras (`.keras` format, NO .h5).
Load: auto-detecta tipo por extensión.

### Runtime gates

1. `@skip_if_no_sklearn` — protege test si sklearn no instalado en dev host
2. `@skip_if_no_xgboost` — idem para xgboost (deps C)
3. `@skip_if_no_tensorflow` — idem para keras/tf (lib ~500 MB, probable que falte)
4. `@skip_if_no_dataset` — protege tests que requieren LYCOS-IDS2017 descargado

Los tests unitarios usan fixture sintético de Phase 2 (`load_or_synth`) para entrenar modelos pequeños rápidos (n=500) y verificar que el contrato se cumple. Los notebooks son los que correrían contra el dataset real.

### Notebooks

- `notebooks/03_training.ipynb` — carga LYCOS, aplica preprocess (Phase 3), llama `train_rf`, `train_xgb`, `train_autoencoder`, serializa los 3 bundles a `data/models/{random_forest,xgboost,autoencoder}.{pkl,keras}`, imprime resumen de CV scores.
- Igual que Phase 2, ejecución real diferida al lab; estructura + código verificado estáticamente + gate `NBTEST=1`.

### Tests

- `tests/test_models_rf.py` — 5 tests (train retorna pipeline, cv_scores shape k=5, random_state fijo, save/load round-trip, predict sobre synthetic)
- `tests/test_models_xgb.py` — mismos 5 tests
- `tests/test_models_autoencoder.py` — 4 tests (train solo con BENIGN, threshold p95/p99, reconstruction_error shape, serialize .keras)
- `tests/test_models_bundle.py` — 3 tests (bundle round-trip, invalid extension raises, metadata present)
- `tests/test_models_cv.py` — 2 tests (k=5 retorna 5 scores, stratified preserva proporción)

### Paper compliance

- Paper §VI-D menciona los 3 algoritmos como committed → los 3 deben existir
- Paper §VI-F habla de Autoencoder sobre benign only → implementación respeta eso
- Paper Tabla V (F1 by model) → cv scores se exportan en bundle para Phase 5

### Cross-platform

- Windows (lab UD Python 3.11) + Mac (dev Python 3.14)
- pathlib.Path everywhere
- Keras `.keras` format (cross-platform, no .h5 que requiere h5py)
- joblib usa protocolo binario portable

</decisions>

<canonical_refs>
- `.planning/REQUIREMENTS.md` (MODEL-TRAIN-01..04)
- `.planning/ROADMAP.md` §Phase 4
- PITFALLS.md §10 (pickle version), §15 (AE threshold)
- src/ids/preprocess/* (Phase 3 API)
- src/ids/eda/* (load_or_synth para fixtures)
- src/ids/features/* (Phase 3 features API)
- Paper IEEE §VI-D, §VI-F
</canonical_refs>

<specifics>
- Seed=42 en TODO: split, SMOTE, RF, XGB, AE
- cv_mean_f1 ≥ 0.85 es heurística de "entrenamiento exitoso"; documentar en tests
- En Phase 5 se exportará `winner.pkl` — el bundle de Phase 4 ya debe tener la estructura que Phase 5 usará para comparar
</specifics>

<deferred>
- Hyperparameter tuning (GridSearch, RandomSearch) → queda fuera del scope; usar defaults razonables
- LSTM (mencionado en paper como future work) → NO se implementa, va en DOC-02 Phase 5 como limitación
- Ensemble (stacking) → fuera del scope
</deferred>

---

*Phase: 04-modelado-rf-xgboost-autoencoder-k-5-cv*
