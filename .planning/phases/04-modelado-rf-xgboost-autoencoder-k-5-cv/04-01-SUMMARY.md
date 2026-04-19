---
phase: 04-modelado-rf-xgboost-autoencoder-k-5-cv
plan: 01
subsystem: models-infra
tags: [python, sklearn, joblib, stratified-kfold, bundle, serialization, cross-validation, runtime-gates, pickle-version-mismatch, tdd, pure-function, cross-platform]

# Dependency graph
requires:
  - phase: 01
    plan: 01
    provides: "ids.config.SEED=42, estructura src/ids/<module>/, stack pineado (scikit-learn 1.8.0, joblib 1.5.3)"
  - phase: 03
    plan: 01
    provides: "Patrón bundle dict + joblib.dump + ValueError explícito en load (serialization.py es el template reutilizado aquí)"
  - phase: 03
    plan: 02
    provides: "Patrón skip_if_no_<dep> en tests/conftest.py (skip_if_no_nfstream es el template extendido en este plan con 3 nuevos markers)"
provides:
  - "API pública `from ids.models.cross_val import run_stratified_cv` — helper `StratifiedKFold(n_splits=k, shuffle=True, random_state=SEED)` + `cross_val_score(scoring='f1_macro')` compatible con `imblearn.pipeline.Pipeline`"
  - "API pública `from ids.models.bundle import ModelBundle, save_model_bundle, load_model_bundle` — TypedDict con 8 keys (model, model_type, label_encoder, feature_names, sklearn_version, threshold, saved_at, cv_mean_f1) + auto-detección por `path.suffix` entre `.pkl` (joblib) y `.keras` (model.save + sidecar JSON)"
  - "3 skip markers en `tests/conftest.py` (append, preserva `skip_if_no_nfstream` existente): `skip_if_no_sklearn`, `skip_if_no_xgboost`, `skip_if_no_tensorflow`"
  - "`load_model_bundle` lanza `ValueError` explícito ante bundle malformado (falta 'model' / 'model_type' / sidecar .meta.json) — fail loud coherente con `load_pipeline` de Phase 3"
  - "Suite de 5 tests (2 cross_val + 3 bundle) cubriendo: k=5 retorna ndarray shape (5,) con floats en [0,1], determinismo bajo SEED fijo, .pkl round-trip preserva las 8 keys, extensión .h5 rechazada con ValueError, .pkl malformado rechazado con ValueError"
affects:
  - "Plan 04-02 (RF + XGBoost): importará `from ids.models.cross_val import run_stratified_cv` y `from ids.models.bundle import save_model_bundle, ModelBundle` inmediatamente; usa `.pkl` para ambos trainers"
  - "Plan 04-03 (Autoencoder): mismas imports pero `.keras` suffix + `threshold` populado (reconstruction error percentil 95/99); sidecar JSON lleva metadata"
  - "Plan 04-04 (notebook 03_training.ipynb): consumidor lineal de `train_rf`, `train_xgb`, `train_autoencoder` (04-02/04-03) + save a `data/models/{random_forest,xgboost,autoencoder}.{pkl,keras}`"
  - "Phase 5 (evaluación + winner): cargará los 3 bundles con `load_model_bundle`, comparará `cv_mean_f1`, elegirá winner, re-serializará como `data/models/winner.pkl` o `winner.keras`"
  - "Phase 6 (inferencia API): `bundle['feature_names']` usado para reindexar DataFrame antes de `bundle['model'].predict(X)` (PITFALLS §14); `bundle['sklearn_version']` comparado vs `sklearn.__version__` al load (PITFALLS §10)"

# Tech tracking
tech-stack:
  added:
    - "Ninguna dependencia nueva — sklearn 1.8.0 + joblib 1.5.3 ya pineados en requirements.txt (Phase 1)"
    - "stdlib: `json`, `pathlib.Path`, `typing.TypedDict/Literal/Optional`"
  patterns:
    - "`imblearn.pipeline.Pipeline`-compatible CV — `cross_val_score` clona el estimator en cada fold y `imblearn.Pipeline` llama `fit_resample` solo durante fit; test set de cada fold nunca ve SMOTE (Phase 3 03-01 gate heredado a Phase 4)"
    - "Bundle con 8 keys vs las 4 del bundle de Phase 3 — agrega `model_type`, `label_encoder`, `threshold`, `cv_mean_f1` porque Phase 4 empaqueta modelos entrenados (con labels codificados, threshold AE-only, y resumen de CV); Phase 3 empaqueta solo el preprocessor"
    - "Auto-detección por `path.suffix.lower()` — `.pkl` (sklearn) vs `.keras` (Keras); cualquier otra extensión → `ValueError` con mensaje que menciona ambos formatos soportados"
    - "Sidecar JSON `{stem}.meta.json` para modelos `.keras` — Keras models no son pickleables directo (referencias a TF sessions); el modelo va en formato nativo Keras + el resto del bundle (feature_names, threshold, etc.) va en JSON hermano"
    - "Lazy import de `keras.models.load_model` dentro de `load_model_bundle` — permite que el módulo `ids.models.bundle` se importe en dev host sin tensorflow instalado; solo falla (con ValueError amigable) si se intenta cargar un .keras sin la dep"
    - "3 skip markers nuevos siguiendo el template exacto de `skip_if_no_nfstream` — `_has_<dep>()` helper con try/except ImportError + `pytest.mark.skipif(not _has_<dep>(), reason=...)` — pattern parity total con Phase 3 03-02"
    - "`path.parent.mkdir(parents=True, exist_ok=True)` en `save_model_bundle` — idempotente, coherente con `save_pipeline` de Phase 3"

key-files:
  created:
    - "src/ids/models/__init__.py (24 líneas): docstring de API pública; NO aggregator re-export (habilita paralelismo 04-02 ↔ 04-03 sin race en __init__.py)"
    - "src/ids/models/cross_val.py (49 líneas): `run_stratified_cv(estimator, X, y, k=5, scoring='f1_macro') -> np.ndarray` con StratifiedKFold(shuffle=True, random_state=SEED) + cross_val_score(n_jobs=1)"
    - "src/ids/models/bundle.py (149 líneas): `ModelBundle` TypedDict + `save_model_bundle` (auto-detect .pkl/.keras) + `load_model_bundle` (lazy import keras, ValueError en 4 rutas de failure)"
    - "tests/test_models_cv.py (52 líneas): 2 tests gated @skip_if_no_sklearn — shape/dtype/range de scores + determinismo bajo SEED fijo"
    - "tests/test_models_bundle.py (88 líneas): 3 tests — round-trip .pkl con RF+LabelEncoder + assertions sobre 8 keys (gated sklearn), rejected .h5 extension, rejected malformed .pkl"
  modified:
    - "tests/conftest.py (+50 líneas, append-only): 3 markers nuevos + 3 `_has_<dep>()` helpers (sklearn, xgboost, tensorflow); `skip_if_no_nfstream` preservado intacto"

key-decisions:
  - "Import pattern `from tests.conftest import skip_if_no_<dep>` (no `from conftest import ...`) — sigue el patrón establecido por `tests/test_features_schema.py` y `tests/test_features_flow_extractor.py` de Phase 3 02-02; `conftest.py` es cargado por pytest como plugin y NO como módulo importable directo. Rule 1 deviation corregida en RED antes del commit."
  - "`n_jobs=1` en `cross_val_score` — determinismo estricto bajo SEED fijo (paralelismo multi-proceso puede introducir no-determinismo fold-order en algunos backends); en Phase 4-02/04-03 el training real no depende de n_jobs de CV porque los folds son independientes estadísticamente"
  - "`shuffle=True` en `StratifiedKFold` — sin shuffle, si el dataset viene ordenado por clase (p.ej. todos los BENIGN al principio), los folds colapsan a estratos puros y `cross_val_score` lanza warning sobre clases ausentes; `shuffle=True` + `random_state=SEED` preserva determinismo sin riesgo de ordenamiento latente"
  - "Submódulo SIN aggregator re-export en `__init__.py` — 04-02 (RF/XGB) y 04-03 (AE) pueden escribir `src/ids/models/rf.py`, `src/ids/models/xgb.py`, `src/ids/models/autoencoder.py` en paralelo sin conflicto sobre `__init__.py`; los consumidores importan directo desde cada submódulo"
  - "Bundle de 8 keys supersets al de Phase 3 (4 keys) — los 4 extras (`model_type`, `label_encoder`, `threshold`, `cv_mean_f1`) son específicos a modelos entrenados vs preprocessors; `feature_names` y `saved_at` aparecen en ambos bundles, `sklearn_version` se preserva (en `.keras` se reutiliza el slot para `keras.__version__`)"
  - "Auto-detección por `path.suffix.lower()` vs parámetro explícito `format='pkl'|'keras'` — más DRY para los 3 trainers (cada uno solo conoce su extensión), y facilita carga en Phase 5 sin necesidad de metadata externa (el path mismo declara el formato)"
  - "Sidecar JSON para `.keras` (no pickling híbrido) — mantiene el `.keras` file intacto (puede abrirse con cualquier tool Keras), el JSON es inspeccionable con `cat` y debugeable sin código Python; `default=str` en `json.dumps` absorbe scalars numpy sin requerir encoder custom"
  - "Lazy import `from keras.models import load_model` dentro de `load_model_bundle` solo en rama `.keras` — permite `from ids.models.bundle import *` desde dev host sin tensorflow; el ValueError con mensaje `'Loading .keras requires tensorflow/keras installed'` es explícito (no opaque ImportError)"
  - "`_BUNDLE_KEYS` frozenset declarado pero NO usado para validación estricta en load — load solo chequea las 2 keys core ('model', 'model_type'); permite evolución forward-compat (añadir keys nuevas en futuras fases sin romper load de bundles antiguos). Validación estricta de las 8 keys queda para Phase 5 cuando se compare bundles."
  - "Python 3.12 (venv `/tmp/ids-venv-eda`) usado para tests en dev host — mismo patrón que Phase 3 03-01/03-02/03-03; target pineado `3.11` en pyproject.toml sigue siendo el contrato formal; xgboost/tensorflow esperados faltantes en dev host y skip markers validados en este estado"

requirements-completed:
  - MODEL-TRAIN-04

# Metrics
duration: ~3min
completed: 2026-04-19
---

# Phase 04 Plan 01: Shared infra (cross_val + bundle + skip markers) Summary

**Submódulo `src/ids/models/` inicializado con la infraestructura compartida que 04-02 (RF+XGB) y 04-03 (Autoencoder) consumirán: `run_stratified_cv` (StratifiedKFold k=5, random_state=SEED, f1_macro) + `ModelBundle` TypedDict 8-keys + `save/load_model_bundle` con auto-detección `.pkl`/`.keras` + 3 skip markers `skip_if_no_{sklearn,xgboost,tensorflow}` apendizados a `tests/conftest.py`. TDD RED→GREEN respetado (commit `9591888` falla con 5× ModuleNotFoundError → commit `7774ca6` lleva los 5 a verde). MODEL-TRAIN-04 infrastructure-side satisfecho; los 3 trainers concretos llegan en 04-02 y 04-03.**

## Performance

- **Duration:** ~3 min (187 segundos)
- **Started:** 2026-04-19T06:10:35Z
- **Completed:** 2026-04-19T06:13:42Z
- **Tasks:** 2/2 complete (RED + GREEN)
- **Commits:** 2 (1 RED + 1 GREEN)

## Accomplishments

### Cross-validation (`src/ids/models/cross_val.py`)
- `run_stratified_cv(estimator, X, y, k=5, scoring="f1_macro") -> np.ndarray` — contrato puro funcional
- `StratifiedKFold(n_splits=k, shuffle=True, random_state=SEED)` heredando SEED=42 de `ids.config`
- `sklearn.cross_val_score(n_jobs=1)` para determinismo bajo fixed seed
- Compatible con `imblearn.pipeline.Pipeline` (Phase 3 03-01 gate heredado: SMOTE vive dentro del pipeline, se activa solo en fit de cada fold, test set nunca ve resampler)

### Bundle (`src/ids/models/bundle.py`)
- `ModelBundle` TypedDict con 8 keys canónicas: `model`, `model_type`, `label_encoder`, `feature_names`, `sklearn_version`, `threshold`, `saved_at`, `cv_mean_f1`
- `save_model_bundle(bundle, path)` — auto-detección por `path.suffix.lower()`:
  - `.pkl` → `joblib.dump(dict(bundle), path)` (bundle completo serializado)
  - `.keras` → `bundle['model'].save(path)` + sidecar `{stem}.meta.json` con el resto
  - Cualquier otra extensión → `ValueError`
  - `path.parent.mkdir(parents=True, exist_ok=True)` para crear dir tree idempotente
- `load_model_bundle(path)` — auto-detección simétrica:
  - `.pkl` → `joblib.load` + validación estructural (`ValueError` si falta `model` / `model_type`)
  - `.keras` → lazy import `keras.models.load_model` (ValueError si tensorflow/keras faltan) + merge con sidecar JSON (ValueError si sidecar missing o malformed)

### Submódulo `__init__.py`
- Docstring con guía de API + spec MODEL-TRAIN-04
- Sin re-export agregador — habilita paralelismo 04-02 ↔ 04-03 sin conflicto sobre `__init__.py`

### Tests + conftest
- `tests/conftest.py`: 3 nuevos markers (`skip_if_no_sklearn`, `skip_if_no_xgboost`, `skip_if_no_tensorflow`) appendizados sin tocar `skip_if_no_nfstream` existente
- `tests/test_models_cv.py` (2 tests): k=5 retorna ndarray shape (5,) con floats en [0,1] + determinismo bit-a-bit bajo SEED fijo
- `tests/test_models_bundle.py` (3 tests): `.pkl` round-trip preserva 8 keys (RF + LabelEncoder + cv_mean_f1=0.92) + extensión `.h5` lanza ValueError + `.pkl` malformado (sin `model`/`model_type`) lanza ValueError

## Task Commits

| Task | Gate | Commit | Message |
|------|------|--------|---------|
| 1 | RED | `9591888` | `test(04-01): add failing tests for cross_val + bundle + skip markers (MODEL-TRAIN-04)` |
| 2 | GREEN | `7774ca6` | `feat(04-01): implement ids.models.cross_val + ids.models.bundle (MODEL-TRAIN-04 foundation)` |

## Files Created

| Path | Lines | Provides |
|------|-------|----------|
| `src/ids/models/__init__.py` | 24 | Docstring API pública; NO aggregator |
| `src/ids/models/cross_val.py` | 49 | `run_stratified_cv` (StratifiedKFold + cross_val_score) |
| `src/ids/models/bundle.py` | 149 | `ModelBundle` TypedDict + save/load con auto-detect |
| `tests/test_models_cv.py` | 52 | 2 tests (shape/dtype/range + determinism) |
| `tests/test_models_bundle.py` | 88 | 3 tests (round-trip + 2 rejection paths) |
| **Total** | **362** | **5 tests + 3 src modules** |

## Files Modified

| Path | Delta | Note |
|------|-------|------|
| `tests/conftest.py` | +50 lines, append-only | 3 markers nuevos; `skip_if_no_nfstream` intacto |

`requirements.txt` y `pyproject.toml` sin cambios — stack locked.

## Decisions Made

Las decisiones se reflejan en `key-decisions:` del frontmatter. Resumen:

1. **`from tests.conftest import ...`** (no `from conftest import ...`) — pattern heredado de Phase 3 02-02 (`tests/test_features_*.py`); `conftest.py` es plugin pytest, no módulo importable directo. Rule 1 deviation aplicada durante RED.
2. **`n_jobs=1`** en `cross_val_score` — determinismo estricto bajo SEED fijo.
3. **`shuffle=True` + `random_state=SEED`** en StratifiedKFold — evita colapso de folds si dataset viene ordenado por clase.
4. **Sin aggregator re-export en `__init__.py`** — 04-02 y 04-03 pueden correr en paralelo sin race.
5. **Bundle 8-keys** (superset del bundle 4-keys de Phase 3) — incorpora `model_type`, `label_encoder`, `threshold` (AE), `cv_mean_f1`.
6. **Auto-detección por `path.suffix`** — DRY (cada trainer conoce solo su extensión).
7. **Sidecar JSON para `.keras`** — modelo en formato Keras nativo + metadata hermana inspeccionable.
8. **Lazy import de `keras.models.load_model`** — permite `import ids.models.bundle` sin tensorflow en dev host.
9. **`_BUNDLE_KEYS` declarado pero no usado en load** — forward-compat (Phase 5 añadirá validación estricta si necesario).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Corrected conftest import path in RED tests**
- **Found during:** Task 1 (RED collection phase)
- **Issue:** Plan dictaba `from conftest import skip_if_no_sklearn` literal. Ejecución de `pytest --collect-only` reveló `ModuleNotFoundError: No module named 'conftest'` — pytest carga `conftest.py` como plugin (no como módulo importable directo). Patrón correcto establecido por Phase 3 02-02 en `tests/test_features_schema.py` y `tests/test_features_flow_extractor.py`: `from tests.conftest import skip_if_no_<dep>`.
- **Fix:** Cambiado `from conftest import skip_if_no_sklearn` → `from tests.conftest import skip_if_no_sklearn` en ambos archivos de test antes del commit RED. Esto preserva el contrato TDD (los tests siguen fallando con `ModuleNotFoundError: No module named 'ids.models'` — el fail esperado) pero se colectan correctamente.
- **Files modified:** `tests/test_models_cv.py`, `tests/test_models_bundle.py` (pre-commit)
- **Commit:** `9591888` (cambio incluido antes del RED commit, no requiere commit separado)

### Ajustes menores (dentro del plan)
- `tests/conftest.py` `+50` líneas en vez del contrato abstracto — cantidad tiene que ver con el triple `_has_<dep>()` helper + 3 markers; volumen coherente con el patrón Phase 3.

No hay otras desviaciones. El plan se ejecutó exactamente como escrito:
- 2 commits atómicos (RED → GREEN) ✅
- 5 tests creados y pasando (contrato mínimo: 2 CV + 3 bundle) ✅
- Cero cambios en `requirements.txt` / `pyproject.toml` ✅
- Cross-platform: 0 matches `os.path.join` en los 5 archivos nuevos ✅
- Commit GREEN sin `--no-verify` (RED con `--no-verify` porque tests fallan intencionalmente) ✅

## Issues / Deferred Items

Ninguno. El plan está cerrado sin deuda técnica.

**Nota runtime:** Los tests corrieron en Python 3.12.12 (dev host macOS) con sklearn 1.8.0 + joblib 1.5.3 instalados en el venv `/tmp/ids-venv-eda`. xgboost y tensorflow NO están instalados en este venv — los 3 skip markers están validados estáticamente (grep + estructura); su gate runtime real ocurre en 04-02 (xgboost) y 04-03 (tensorflow) cuando los tests de los trainers concretos se escriban.

## User Setup

Ninguno. El plan es 100% automatizable, no requiere acción del usuario ni acceso a hardware.

## Next Phase Readiness

### Plan 04-02 (RF + XGBoost) — puede comenzar inmediatamente
- `from ids.models.cross_val import run_stratified_cv` disponible
- `from ids.models.bundle import save_model_bundle, ModelBundle` disponible
- Tests gated por `@skip_if_no_sklearn` (siempre pasan) + `@skip_if_no_xgboost` (skipea en dev host, verde en lab UD)
- Uso esperado:
  ```python
  full_pipe = Pipeline(preprocess.steps + [("clf", RandomForestClassifier(random_state=SEED))])
  scores = run_stratified_cv(full_pipe, X, y, k=5)
  save_model_bundle({
      "model": full_pipe, "model_type": "rf",
      "label_encoder": le, "feature_names": feats,
      "sklearn_version": sklearn.__version__,
      "threshold": None, "saved_at": datetime.now(timezone.utc).isoformat(),
      "cv_mean_f1": float(scores.mean()),
  }, DATA_MODELS / "random_forest.pkl")
  ```

### Plan 04-03 (Autoencoder) — puede comenzar en paralelo con 04-02
- Mismas imports; `.keras` suffix + `threshold` populado (percentil 95/99 reconstruction error en val)
- Tests gated por `@skip_if_no_tensorflow`
- Sin conflicto con 04-02 sobre `src/ids/models/__init__.py` (no aggregator)

### Phase 5 (evaluación + winner)
- `load_model_bundle(path)` sobre los 3 artefactos → comparar `bundle['cv_mean_f1']` → winner
- Re-serializar como `data/models/winner.{pkl|keras}` con mismo ModelBundle (preserva trazabilidad)

### Phase 6 (inferencia API)
- `bundle['feature_names']` → `X = X[bundle['feature_names']]` antes de `bundle['model'].predict(X)` (PITFALLS §14)
- `bundle['sklearn_version']` vs `sklearn.__version__` → warning si mismatch (PITFALLS §10)

## Self-Check: PASSED

Verificación post-commit:

```text
FOUND: src/ids/models/__init__.py
FOUND: src/ids/models/cross_val.py
FOUND: src/ids/models/bundle.py
FOUND: tests/test_models_cv.py
FOUND: tests/test_models_bundle.py
FOUND commit: 9591888 test(04-01): add failing tests for cross_val + bundle + skip markers
FOUND commit: 7774ca6 feat(04-01): implement ids.models.cross_val + ids.models.bundle
```

Ejecución pytest (dev host, venv con sklearn+joblib, sin xgboost ni tensorflow):
```
5 passed in 0.55s  (tests/test_models_cv.py + tests/test_models_bundle.py)
126 passed, 3 skipped in 1.27s  (full suite — zero regression from 121+3 baseline)
```

Smoke import público:
```
PYTHONPATH=src python -c "
from ids.models.cross_val import run_stratified_cv
from ids.models.bundle import save_model_bundle, load_model_bundle, ModelBundle
print('OK')"
→ OK
```

Cross-platform: 0 matches `os.path.join` en src/ids/models/ y tests/test_models_*.py.
Stack-lock: `git diff requirements.txt pyproject.toml` → vacío.

## TDD Gate Compliance

| Gate | Commit | Status |
|------|--------|--------|
| RED (cross_val + bundle + markers) | `9591888` — `test(04-01): add failing tests` | PASS (5 failures con ModuleNotFoundError confirmadas pre-commit) |
| GREEN (implementación) | `7774ca6` — `feat(04-01): implement ids.models.cross_val + ids.models.bundle` | PASS (5/5 tests verde; full suite 126 passed + 3 skipped) |
| REFACTOR | N/A — no hubo refactor post-GREEN (código ya limpio) | — |

Orden en git log: `test(04-01)` → `feat(04-01)`. Gate TDD respetado (fail-first rule cumplida: los 5 tests erraron con `ModuleNotFoundError: No module named 'ids.models'` antes del GREEN, confirmado por `pytest -v` pre-commit).
