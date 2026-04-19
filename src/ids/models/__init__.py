"""Submódulo models (CRISP-DM Fase 4).

Contiene 3 trainers + infra compartida:

    from ids.models.cross_val import run_stratified_cv
    from ids.models.bundle import (
        ModelBundle, save_model_bundle, load_model_bundle,
    )
    from ids.models.rf import train_rf            # Plan 04-02
    from ids.models.xgb import train_xgb          # Plan 04-02
    from ids.models.autoencoder import train_autoencoder  # Plan 04-03

Decisión arquitectónica: los consumidores importan DIRECTAMENTE desde
cada submódulo (no hay re-export agregador en `__init__.py`). Esto
permite que 04-02 y 04-03 corran en paralelo sin conflicto sobre este
archivo — cada uno toca solo su propio `rf.py` / `xgb.py` / `autoencoder.py`.

Bundle spec (MODEL-TRAIN-04):
    Los 3 trainers serializan a `data/models/{random_forest,xgboost,
    autoencoder}.{pkl,keras}` con el mismo ModelBundle TypedDict
    definido en `ids.models.bundle`. Esto previene pickle-version-mismatch
    silencioso (PITFALLS §10) y habilita reindex de features en Phase 6
    inferencia (PITFALLS §14).
"""
