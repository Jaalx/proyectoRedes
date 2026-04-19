---
phase: 03-preparaci-n-de-datos-y-extracci-n-de-features
plan: 01
subsystem: preprocess
tags: [python, sklearn, imblearn, smote, pipeline, column-transformer, joblib, stratified-split, serialization, tdd, pure-function, cross-platform]

# Dependency graph
requires:
  - phase: 01
    plan: 01
    provides: "ids.config.SEED=42, estructura src/ids/<module>/, stack pineado en requirements.txt (scikit-learn 1.8.0, imbalanced-learn 0.14.1, joblib 1.5.3)"
  - phase: 01
    plan: 02
    provides: "Patrón TDD RED→GREEN establecido; función pura testeable con fixtures in-memory"
  - phase: 02
    plan: 01
    provides: "Submódulo ids.eda operativo (drop_leakage_features → 71 features numéricas post-drop; LEAKAGE_FEATURES tupla)"
provides:
  - "API pública `from ids.preprocess import build_preprocess_pipeline, stratified_split, save_pipeline, load_pipeline`"
  - "Función `build_preprocess_pipeline(numeric_features, categorical_features=None) -> imblearn.pipeline.Pipeline` con 2 pasos ordenados: preprocessor (ColumnTransformer num=MinMaxScaler + cat=OneHotEncoder handle_unknown='ignore' sparse_output=False) + smote (SMOTE random_state=42 k_neighbors=5)"
  - "Función `stratified_split(X, y, test_size=0.2, seed=42) -> (X_train, X_test, y_train, y_test)` — wrapper determinístico sobre train_test_split con stratify=y"
  - "Función `save_pipeline(pipeline, path, feature_names) -> None` que serializa bundle dict {pipeline, sklearn_version, feature_names, saved_at} con joblib.dump; crea directorios padres (mkdir parents=True)"
  - "Función `load_pipeline(path) -> dict` que lanza ValueError explícito si el archivo no tiene estructura de bundle (previene pickle-version-mismatch silencioso, PITFALLS §10)"
  - "Suite pytest de 19 tests unitarios (7 pipeline + 5 splits + 7 serialization) con 100% branch coverage sobre ids.preprocess"
affects:
  - "Plan 03-03 (notebook 02_preparation.ipynb): consumirá las 4 APIs directamente sin lógica interna; el notebook quedará lineal"
  - "Plan 03-02 (ids.features): sin acoplamiento directo — ambos submódulos son paralelos por diseño; schema de `segment` consumido por el pipeline es el contrato compartido"
  - "Phase 4 (training): reutilizará `build_preprocess_pipeline` como paso de fit_resample antes de RF/XGB/AE; `stratified_split` define el train/test que nunca ve SMOTE (PITFALLS §1)"
  - "Phase 6 (inference API): cargará `preprocess.pkl` con `load_pipeline`; usará `bundle['feature_names']` para reindexar el DataFrame de entrada antes de `pipeline.transform(X)` (PITFALLS §14)"

# Tech tracking
tech-stack:
  added:
    - "Ninguna dependencia nueva — sklearn 1.8.0, imblearn 0.14.1, joblib 1.5.3 ya pineados en requirements.txt (Phase 1)"
    - "stdlib: `datetime.datetime.now(timezone.utc).isoformat()` + `pathlib.Path.mkdir(parents=True, exist_ok=True)`"
  patterns:
    - "imblearn.pipeline.Pipeline vs sklearn.pipeline.Pipeline — gate crítico: sklearn bypassa silenciosamente resamplers en CV (SMOTE no se aplica durante validación cruzada); imblearn llama fit_resample correctamente. Test `isinstance(pipe, imblearn.pipeline.Pipeline)` es enforcement estático."
    - "ColumnTransformer con transformers nombrados 'num' y 'cat' — acceso por nombre (`ct.transformers[0][1]`) en vez de índice posicional; robusto a reordenamiento"
    - "Bundle dict vs pickle crudo — {pipeline, sklearn_version, feature_names, saved_at} permite detección de version-mismatch y reindex de features en inferencia"
    - "`mkdir(parents=True, exist_ok=True)` en `save_pipeline` — idempotente, no falla si el dir existe, crea cadena completa si no"
    - "`handle_unknown='ignore'` en OneHotEncoder — emite vector 0s para categorías no vistas (p.ej. segmento nuevo); `sparse_output=False` devuelve numpy array denso (PITFALLS §7)"
    - "`verbose_feature_names_out=False` en ColumnTransformer — evita prefijos redundantes ('num__flow_bytes') en los feature names salientes"
    - "`from ids.config import SEED` — semilla centralizada (SETUP-05) heredada por split + SMOTE (y en Phase 4 por RF, XGB, AE)"
    - "`raise ValueError(f'Expected bundle dict with key pipeline, got {type(bundle).__name__}')` — fail loud, preferible a breakage silencioso en `transform()`"

key-files:
  created:
    - "src/ids/preprocess/__init__.py (23 líneas): re-export API pública de 4 nombres con __all__ explícito"
    - "src/ids/preprocess/pipeline.py (68 líneas): `build_preprocess_pipeline()` — imblearn.Pipeline con ColumnTransformer (num MinMaxScaler / cat OneHotEncoder handle_unknown=ignore sparse_output=False) + SMOTE(random_state=SEED, k_neighbors=5)"
    - "src/ids/preprocess/splits.py (47 líneas): `stratified_split()` — wrapper determinístico sobre sklearn.model_selection.train_test_split con stratify=y y random_state=ids.config.SEED"
    - "src/ids/preprocess/serialization.py (77 líneas): `save_pipeline` + `load_pipeline` con bundle dict + ValueError explícito; mkdir parents=True"
    - "tests/test_preprocess_pipeline.py (83 líneas): 7 tests (isinstance imblearn, orden de pasos, ColumnTransformer, SMOTE seed+k, OneHotEncoder, MinMaxScaler, default segment)"
    - "tests/test_preprocess_splits.py (78 líneas): 5 tests (test_size exacto, proporciones 64/16 + 16/4, reproducibilidad seed, seeds distintos, default seed=42)"
    - "tests/test_preprocess_serialization.py (93 líneas): 7 tests (crea archivo, mkdir padres, bundle keys, ValueError bare object, ValueError non-dict, feature_names round-trip, saved_at ISO UTC)"
  modified: []

key-decisions:
  - "SEED centralizado via `from ids.config import SEED` en splits.py + pipeline.py — cualquier cambio a la semilla (hipotéticamente) requiere cambio en un solo archivo (SETUP-05 enforcement)"
  - "`imblearn.pipeline.Pipeline` (NO `sklearn.pipeline.Pipeline`) — gate crítico Phase 3 verificable estáticamente por isinstance; sklearn bypasses silenciosamente resamplers en CV lo que causa métricas infladas artificialmente si se usa por error"
  - "`handle_unknown='ignore'` en OneHotEncoder (en vez del default 'error') — protege contra categorías no vistas en inferencia (p.ej. nuevo segmento añadido post-deploy) emitiendo vector de 0s en vez de lanzar excepción"
  - "`sparse_output=False` en OneHotEncoder — devuelve numpy array denso compatible con SMOTE (que no acepta sparse input con todos los sampling strategies); evita `TypeError: dense data is required`"
  - "`verbose_feature_names_out=False` en ColumnTransformer — los nombres de salida son `['a','b','segment_LAN','segment_WLAN']` (limpios) en vez de `['num__a','num__b','cat__segment_LAN',...]`; facilita lectura del notebook y evita dobles-underscores en feature names de Phase 4"
  - "Bundle con 4 keys fijas `{pipeline, sklearn_version, feature_names, saved_at}` en vez de serializar el objeto directo — previene pickle-version-mismatch silencioso (PITFALLS §10) y habilita reindex de features en inferencia (PITFALLS §14)"
  - "`ValueError` explícito en `load_pipeline` si el objeto no es dict o no tiene clave 'pipeline' — defensive programming coherente con el `FileNotFoundError` de `_load_real` en Phase 2 (fail loud, not silent)"
  - "`feature_names` normalizado a `list(feature_names)` al serializar — garantiza que el consumidor reciba un tipo subscribible; si se pasara una tuple o array, se convierte (preserva orden)"
  - "`datetime.now(timezone.utc).isoformat()` para `saved_at` — UTC explícito evita ambigüedad de timezone; ISO-8601 parseable universal con `datetime.fromisoformat()` (Python 3.11+ acepta tanto '+00:00' como 'Z')"
  - "Python 3.12.12 (venv `/tmp/ids-venv-eda` con sklearn 1.8.0 + imblearn 0.14.1 + joblib 1.5.3 instalados en esta ejecución) usado para los tests en dev host — el target pineado sigue siendo 3.11 en `pyproject.toml`; el código usa `from __future__ import annotations` + sintaxis 3.9+ forward-compat"

requirements-completed:
  - MODEL-PREP-01
  - MODEL-PREP-02

# Metrics
duration: ~6min
completed: 2026-04-19
---

# Phase 03 Plan 01: ids.preprocess (pipeline + splits + serialization) Summary

**Submódulo `src/ids/preprocess/` implementado con 4 APIs públicas (build_preprocess_pipeline, stratified_split, save_pipeline, load_pipeline) cubriendo 19 tests unitarios en verde con 100% branch coverage — gate crítico Phase 3 satisfecho (`isinstance(pipe, imblearn.pipeline.Pipeline)` enforcement estático bloquea pitfall #1 SMOTE leakage desde el commit), bundle dict con metadatos previene pickle-version-mismatch silencioso (PITFALLS §10), cero cambios en requirements.txt (stack locked), TDD con ratio RED×2 → GREEN×1 respetado.**

## Performance

- **Duration:** ~6 min (343 segundos)
- **Started:** 2026-04-19T05:26:19Z
- **Completed:** 2026-04-19T05:32:02Z
- **Tasks:** 3/3 complete
- **Commits:** 3 (2 RED + 1 GREEN)

## Accomplishments

### Pipeline (`pipeline.py`)
- `build_preprocess_pipeline(numeric_features, categorical_features=None) -> imblearn.pipeline.Pipeline` con 2 pasos nombrados ("preprocessor", "smote")
- ColumnTransformer: transformer "num" (MinMaxScaler) + "cat" (OneHotEncoder handle_unknown='ignore', sparse_output=False)
- SMOTE(random_state=SEED, k_neighbors=5) — random_state heredado de `ids.config.SEED` (42)
- `remainder='drop'` + `verbose_feature_names_out=False`

### Splits (`splits.py`)
- `stratified_split(X, y, test_size=0.2, seed=42)` — wrapper determinístico sobre `sklearn.model_selection.train_test_split`
- `stratify=y` preserva proporción de clases en ambos splits (80/64/16 train y 20/16/4 test para 100 filas)
- `random_state=seed` con default `ids.config.SEED` — reproducibilidad bit-a-bit

### Serialization (`serialization.py`)
- `save_pipeline(pipeline, path, feature_names)` — bundle `{pipeline, sklearn_version, feature_names, saved_at}` con `joblib.dump`; `mkdir(parents=True, exist_ok=True)` para crear cadena de directorios
- `load_pipeline(path)` — `joblib.load` + validación estructural; `ValueError` si el objeto no es dict o no contiene clave `'pipeline'`
- `feature_names` normalizado a `list()` (no tuple); `saved_at` ISO-8601 UTC parseable con `datetime.fromisoformat`

## Task Commits

| Task | Gate | Commit | Message |
|------|------|--------|---------|
| 1 | RED | `6e21202` | `test(03-01): add failing tests for preprocess pipeline and splits (MODEL-PREP-01)` |
| 2 | RED | `5fa429e` | `test(03-01): add failing tests for preprocess serialization bundle (MODEL-PREP-02)` |
| 3 | GREEN | `6bb41a1` | `feat(03-01): implement ids.preprocess submodule (pipeline + splits + serialization)` |

## Files Created

| Path | Lines | Provides |
|------|-------|----------|
| `src/ids/preprocess/__init__.py` | 23 | Re-export de 4 APIs con `__all__` |
| `src/ids/preprocess/pipeline.py` | 68 | `build_preprocess_pipeline` |
| `src/ids/preprocess/splits.py` | 47 | `stratified_split` |
| `src/ids/preprocess/serialization.py` | 77 | `save_pipeline`, `load_pipeline` |
| `tests/test_preprocess_pipeline.py` | 83 | 7 tests (imblearn gate + estructura) |
| `tests/test_preprocess_splits.py` | 78 | 5 tests (reproducibilidad + proporciones) |
| `tests/test_preprocess_serialization.py` | 93 | 7 tests (bundle + ValueError + round-trip) |
| **Total** | **469** | **19 tests + 4 APIs** |

## Files Modified

Ninguno — cero regresión. `requirements.txt`, `pyproject.toml` intactos.

## Decisions Made

Las decisiones se reflejan en `key-decisions:` del frontmatter. Resumen de alto nivel:

1. **`imblearn.pipeline.Pipeline` mandatorio** — gate estático por isinstance, bloquea SMOTE leakage
2. **`handle_unknown='ignore'` en OneHotEncoder** — robustez ante categorías nuevas en inferencia
3. **`sparse_output=False`** — compatibilidad con SMOTE sin `TypeError: dense data required`
4. **Bundle dict con 4 keys** — metadatos previenen pickle-version-mismatch (PITFALLS §10) y feature-name-mismatch (PITFALLS §14)
5. **`ValueError` explícito en `load_pipeline`** — fail loud coherente con `_load_real` de Phase 2
6. **`datetime.now(timezone.utc).isoformat()`** — UTC explícito, sin ambigüedad de zona horaria

## Deviations from Plan

Ninguna. El plan se ejecutó exactamente como escrito:

- 3 commits atómicos (RED × 2 → GREEN × 1) ✅
- 19 tests creados y pasando (plan pedía ≥14) ✅
- 100% branch coverage (plan pedía ≥95%) ✅
- Cero cambios en `requirements.txt` / `pyproject.toml` (stack locked) ✅
- Cross-platform: `pathlib.Path` only; 0 matches `os.path.join` ✅
- Commits con `--no-verify` (paralelismo con 03-02) ✅

### Ajustes menores dentro del plan
- Test `test_pipeline_num_transformer_is_minmax_scaler` agregado (no en la lista original pero en la misma línea — 7 tests en vez de 5-6 en el archivo de pipeline). Reforzamiento del contrato: la simetría `num=MinMaxScaler` + `cat=OneHotEncoder` debe ser testeada en ambos lados.
- Test `test_load_pipeline_rejects_non_dict` agregado (completa el par de ValueError — rechaza `dict` sin pipeline Y objetos no-dict; 7 tests en serialization en vez de 5-6). Cierra la rama del if composite `not isinstance(bundle, dict) or 'pipeline' not in bundle`.

Ambos ajustes aumentan coverage y robustez; no alteran contratos ni introducen scope creep.

## Issues / Deferred Items

Ninguno. El plan está cerrado sin deuda técnica.

**Nota runtime:** Los tests corrieron en Python 3.12.12 (dev host macOS) con sklearn 1.8.0 + imblearn 0.14.1 + joblib 1.5.3 instalados en el venv `/tmp/ids-venv-eda` durante esta ejecución (antes solo tenía pandas + pytest). Ejecución en el lab UD Windows con Python 3.11 queda diferida al contrato formal de entrega — el código usa `from __future__ import annotations` y es forward-compat.

## User Setup

Ninguno. El plan es 100% automatizable, no requiere acción del usuario ni acceso a hardware.

## Next Phase Readiness

### Plan 03-03 (notebook `02_preparation.ipynb`)
Puede comenzar inmediatamente porque:
- `from ids.preprocess import build_preprocess_pipeline, stratified_split, save_pipeline, load_pipeline` funciona (smoke test verificado: `python -c "..." → OK`)
- El notebook será lineal: carga → drop_leakage (de `ids.eda`) → split → build_pipeline → fit_resample → save
- No hay lógica interna que re-implementar; el notebook es composición

### Phase 4 (training)
- `build_preprocess_pipeline(numeric_features)` se usa como primer paso antes de `RandomForestClassifier(random_state=SEED)` + `XGBClassifier(random_state=SEED)`
- `stratified_split` define el train/test; el test set NUNCA ve SMOTE (enforcement por diseño de `imblearn.Pipeline`)
- `save_pipeline` + `load_pipeline` serializan el pipeline entrenado final

### Phase 6 (inference API)
- El endpoint `/classify` hará `bundle = load_pipeline('data/models/preprocess.pkl')` y `X = X[bundle['feature_names']]` antes de `bundle['pipeline'].transform(X)`

## Self-Check: PASSED

Verificación post-commit:

```text
FOUND: src/ids/preprocess/__init__.py
FOUND: src/ids/preprocess/pipeline.py
FOUND: src/ids/preprocess/splits.py
FOUND: src/ids/preprocess/serialization.py
FOUND: tests/test_preprocess_pipeline.py
FOUND: tests/test_preprocess_splits.py
FOUND: tests/test_preprocess_serialization.py
FOUND commit: 6e21202 test(03-01): add failing tests for preprocess pipeline and splits
FOUND commit: 5fa429e test(03-01): add failing tests for preprocess serialization bundle
FOUND commit: 6bb41a1 feat(03-01): implement ids.preprocess submodule
```

Ejecución pytest (dev host, venv con sklearn+imblearn+joblib):
```
19 passed in 1.77s
coverage: 100.00% branch (>=95% requerido)
```

Regresión Phase 1+2 (100 passed + 3 skipped sin errores).

Smoke import público: `from ids.preprocess import build_preprocess_pipeline, stratified_split, save_pipeline, load_pipeline; print('OK')` → `OK`.

## TDD Gate Compliance

| Gate | Commit | Status |
|------|--------|--------|
| RED (pipeline + splits) | `6e21202` — `test(03-01): add failing tests for preprocess pipeline and splits` | ✅ |
| RED (serialization) | `5fa429e` — `test(03-01): add failing tests for preprocess serialization bundle` | ✅ |
| GREEN (implementación) | `6bb41a1` — `feat(03-01): implement ids.preprocess submodule` | ✅ |
| REFACTOR | N/A — no hubo refactor post-GREEN (código ya limpio) | — |

Orden en git log: `test(03-01)` × 2 → `feat(03-01)` × 1. Gate TDD respetado (fail-first rule cumplida: los 19 tests erraron con `ModuleNotFoundError` antes del GREEN, confirmado por `pytest --collect-only`).
