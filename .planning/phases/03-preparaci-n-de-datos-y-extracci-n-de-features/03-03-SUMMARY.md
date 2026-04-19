---
phase: 03-preparaci-n-de-datos-y-extracci-n-de-features
plan: 03
subsystem: integration-test
tags: [python, pytest, integration-test, e2e, imblearn, pipeline, smote, joblib, stratified-split, cross-platform, anti-regression, wave2]

# Dependency graph
requires:
  - phase: 03
    plan: 01
    provides: "ids.preprocess public API (build_preprocess_pipeline, stratified_split, save_pipeline, load_pipeline)"
  - phase: 03
    plan: 02
    provides: "ids.features.add_segment (DATA-05) — función pura `Literal['LAN','WLAN']` sobre DataFrame"
  - phase: 01
    plan: 01
    provides: "ids.config.SEED=42 centralizado (SETUP-05)"
provides:
  - "Test de integración end-to-end `tests/test_pipeline_e2e.py` (2 tests, 155 líneas) que compone los dos submódulos paralelos de Wave 1 en el flujo completo CRISP-DM Fase 3"
  - "Anti-regression gate: cualquier cambio futuro a `build_preprocess_pipeline`, `stratified_split`, `save_pipeline`, `load_pipeline` o `add_segment` que rompa el contrato entre los dos submódulos será detectado inmediatamente por pytest"
  - "Documentación inline del quirk `imblearn.Pipeline`: `pipe.transform()` NO está expuesto cuando el último paso es un resampler (SMOTE) — la forma canónica es `pipe[:-1].transform(X_test)` (slice excluye el resampler, recorre solo ColumnTransformer). Patrón heredable a Phase 4 (RF/XGB scoring sobre test set) y Phase 6 (inferencia API)."
  - "Fixture sintético reutilizable `_make_synthetic_dataset(n=500)` — 3 features numéricas + Label imbalanced 80/20 BENIGN/DoS con `np.random.default_rng(SEED)` (determinista bit-a-bit)"
affects:
  - "Phase 4 (training): evidencia demostrada de que `build_preprocess_pipeline` es reusable en training notebooks sin refactor; el patrón `pipe[:-1].transform(X_test)` queda establecido para scorear RF/XGB/AE sobre holdout"
  - "Phase 5 (DOC-02 Limitaciones): el notebook `02_preparation.ipynb` diferido al lab UD queda con contrato probado — el notebook es thin wrapper sobre las APIs ya testeadas"
  - "Phase 6 (inference API endpoint `/classify`): el código de inferencia llamará `bundle['pipeline'][:-1].transform(X)` (mismo patrón del test e2e) para scorear sin resampling"

# Tech tracking
tech-stack:
  added:
    - "Ninguna dependencia nueva — pandas 2.2.3, numpy 2.4.4, scikit-learn 1.8.0, imblearn 0.14.1, joblib 1.5.3 ya pineados"
  patterns:
    - "E2E test sobre fixture sintético in-memory (patrón Phase 2 loader `load_or_synth` `synth` path) — ejecución <1s sin I/O de disco para el dataset (solo tmp_path para el bundle)"
    - "`np.random.default_rng(SEED)` para reproducibilidad bit-a-bit — semilla heredada de `ids.config.SEED`, coherente con split + SMOTE"
    - "Diferimiento de notebook + .pkl al lab UD coherente con Phase 2 02-02 (gate NBTEST=1) y Phase 1 01-01 (gate `pip install -e .` end-to-end) — el test aquí demuestra que el contrato se cumple; la materialización física sobre dataset LYCOS-IDS2017 sucede en el venv Windows del lab"
    - "imblearn slicing `pipe[:-1].transform(X_test)` — la forma canónica de transformar datos sin invocar el resampler (SMOTE) cuando es último paso; `pipe.transform()` NO está expuesto y lanza AttributeError"
    - "OneHotEncoder con `handle_unknown='ignore'` + fixture monocategórico (solo 'LAN') emite 1 columna OHE (no 2) — `segment_WLAN` se materializaría solo si fit ve ambas categorías; documentado en assert de shape"

key-files:
  created:
    - "tests/test_pipeline_e2e.py (155 líneas): 2 tests — `test_pipeline_e2e` (flujo completo add_segment→split→pipeline→SMOTE→save/load→transform con 7 asserts) + `test_e2e_add_segment_survives_split_and_pipeline` (sanidad segment preservado tras split + distribución Label 320/80 preservada por stratify + fit_resample + save round-trip)"
  modified: []

key-decisions:
  - "N=500 en fixture sintético — mínimo que satisface SMOTE `k_neighbors=5` con clase minoritaria (n_dos=100 >> 5); ejecución <1s; suficiente para verificar balance post-fit_resample sin overhead"
  - "2 tests (no 1 solo) — el principal valida las 4 APIs de preprocess + add_segment en una sola trayectoria; el secundario aisla la propiedad de preservación de segment y distribución de labels tras split, facilita debug si regresión"
  - "Slicing `pipe[:-1].transform(X_test)` en vez de `pipe.transform(X_test)` o `pipe.named_steps['preprocessor'].transform(X_test)` — el slicing es la API canónica de sklearn.pipeline (reusada por imblearn) y es agnóstica al nombre del último step (robusto a renombres); documentado inline para ser reusado por Phase 4 y 6"
  - "Fixture monocategórico segment='LAN' (no 'LAN'+'WLAN' mezclados) — el dataset real CICIDS2017 es todo LAN; WLAN llega desde `extract_flows_from_pcap` sobre capturas propias en Phase 5; testear ambos mezclados en e2e enmascararía el patrón real de uso (OHE con `handle_unknown='ignore'` y 1 sola categoría fitteada + 0s para unseen en inferencia)"
  - "Assert de `X_test_transformed.shape[1] == 4` (3 num + 1 OHE), NO == 5 — refleja la realidad del fixture monocategórico; 5 columnas aparecería solo si el fit hubiera visto 'WLAN' también (patrón Phase 5 cross-dataset)"
  - "Notebook `02_preparation.ipynb` + artefacto `data/models/preprocess.pkl` explícitamente diferidos al lab UD — coherente con patrón Phase 2 02-02 (`01_eda.ipynb` real-execution bajo gate NBTEST=1). El contrato del pipeline está probado aquí composicionalmente; el notebook será thin wrapper lineal sobre las 4+1 APIs"
  - "Commit sin `--no-verify` (single plan en Wave 2, no hay paralelismo con overlap) — contraste con 03-01/03-02 que sí usaron `--no-verify` para permitir merges paralelos"
  - "Runtime verificado en Python 3.12.12 (venv `/tmp/ids-venv-eda` con sklearn 1.8.0 + imblearn 0.14.1 + joblib 1.5.3) — el pin `requires-python=\">=3.11,<3.12\"` sigue siendo el contrato; código usa `from __future__ import annotations` + sintaxis 3.9+ forward-compat"

requirements-completed:
  - MODEL-PREP-03

# Metrics
metrics:
  duration: "~3 min"
  completed: "2026-04-19"
  tasks: 1
  files_created: 1
  tests_added: 2
  commits:
    - "9b4c1bd: feat(03-03) GREEN gate (e2e integration test)"
---

# Phase 03 Plan 03: Test de integración e2e — composición ids.preprocess + ids.features (MODEL-PREP-03 anti-regression) Summary

**One-liner:** Test de integración `tests/test_pipeline_e2e.py` (2 tests, 155 líneas) que compone los dos submódulos paralelos de Wave 1 (`ids.preprocess` de 03-01 + `ids.features.add_segment` de 03-02) en el flujo CRISP-DM Fase 3 completo — add_segment → stratified_split → build_preprocess_pipeline → fit_resample → save_pipeline → load_pipeline → transform — sobre fixture sintético in-memory con `np.random.default_rng(SEED)`; 121 passed + 3 skipped en la suite completa, cero regresión sobre Phase 1+2 y Plans 03-01/03-02.

## Objective Achieved

- Construido el test e2e que valida la composabilidad de los dos submódulos de Wave 1 — primera vez que ambos se usan juntos en una sola trayectoria
- Asserts duros sobre: SMOTE balancea train (conteos iguales), test set intacto (len==100, no tocado por SMOTE), bundle joblib round-trip preserva las 4 keys `{pipeline, sklearn_version, feature_names, saved_at}`, `feature_names` conserva orden
- Documentado el quirk crítico de imblearn: `pipe.transform(X)` NO está disponible cuando SMOTE es el último step; la forma canónica es `pipe[:-1].transform(X_test)` (slicing). Este patrón será reusado por Phase 4 training (scorear RF/XGB/AE sobre test set sin SMOTE) y Phase 6 inference API (transformar `X` del request JSON antes de `model.predict`)
- Cero cambios en `requirements.txt` / `pyproject.toml` (stack locked desde Phase 1)

## Implementation Details

### `tests/test_pipeline_e2e.py` (155 líneas)

**Helper `_make_synthetic_dataset(n=500)`:**
- `np.random.default_rng(SEED)` — reproducibilidad bit-a-bit
- 3 features numéricas (`feat_a` normal, `feat_b` uniforme 0-100, `feat_c` entero 0-10) + `Label` 80% BENIGN + 20% DoS
- N=500 satisface SMOTE `k_neighbors=5` con clase minoritaria DoS (n_dos=100 >> 5)

**Test 1 — `test_pipeline_e2e`:**
1. `_make_synthetic_dataset(n=500)` + `add_segment(df, "LAN")` (DATA-05)
2. `stratified_split(X, y, test_size=0.2, seed=SEED)` → `len(X_test) == 100`, `len(X_train) == 400`
3. `build_preprocess_pipeline(numeric=["feat_a","feat_b","feat_c"], categorical=["segment"])`
4. `pipe.fit_resample(X_train, y_train)` → SMOTE balancea: `(y_res=="BENIGN").sum() == (y_res=="DoS").sum()` (320 cada uno → 640 rows post-resample)
5. `len(X_test) == 100` post fit_resample (guard contra pitfall §1 — test set intacto)
6. `save_pipeline(pipe, tmp_path/"preprocess.pkl", feature_names=list(X_train.columns))` + `out.exists()`
7. `bundle = load_pipeline(out)` → las 4 keys presentes + `feature_names` orden preservado
8. `bundle["pipeline"][:-1].transform(X_test)` → shape `(100, 4)` (3 num MinMax + 1 OHE `segment_LAN`)

**Test 2 — `test_e2e_add_segment_survives_split_and_pipeline`:**
1. Verifica `segment` en ambos splits (`X_train` + `X_test`) con valor constante "LAN"
2. Verifica distribución `Label` preservada por `stratify=y` en train: 320 BENIGN + 80 DoS (pre-resampling)
3. `fit_resample` + `save_pipeline` sobre `tmp_path/"sanity_check.pkl"` → `out.exists()`

### Rule 1 Deviation Documentada

La receta prescriptiva del plan (sección `<action>` de Task 1 + RESEARCH §E2E Integration) usaba:

```python
X_test_transformed = bundle["pipeline"].transform(X_test)
```

Esta llamada **falla con `AttributeError: This 'Pipeline' has no attribute 'transform'`** porque `imblearn.pipeline.Pipeline` NO expone `transform` cuando el último paso es un resampler (SMOTE). El decorator `@_available_if` de sklearn bloquea el método para preservar la semántica: los resamplers solo se aplican durante `fit_resample`, no durante transformación.

**Fix aplicado:** `bundle["pipeline"][:-1].transform(X_test)` — slicing del pipeline excluyendo el último paso (SMOTE). Esto:
- Recorre solo el `preprocessor` (ColumnTransformer num=MinMaxScaler + cat=OneHotEncoder)
- Es agnóstico al nombre del último step (robusto a renombres)
- Es el patrón canónico que usará Phase 4 para scorear RF/XGB/AE sobre test set y Phase 6 para inferir sobre payloads del endpoint `/classify`

Documentado con comentario inline de 4 líneas para que cualquier lector (y Phase 4) herede el patrón.

## Task Commits

| Task | Gate | Commit | Message |
|------|------|--------|---------|
| 1 | GREEN | `9b4c1bd` | `feat(03-03): add e2e integration test for Phase 3 pipeline (MODEL-PREP-03)` |

Nota: este plan NO siguió el ratio RED→GREEN clásico porque la "implementación" bajo test (los submódulos `ids.preprocess` + `ids.features`) ya existe desde 03-01/03-02 — el test fue escrito en una sola pasada contra APIs ya verdes. El commit se prefijó `feat(03-03)` (no `test(03-03)`) siguiendo la indicación literal del plan.

## Files Created

| Path | Lines | Provides |
|------|-------|----------|
| `tests/test_pipeline_e2e.py` | 155 | 2 tests e2e + 1 helper sintético |

## Files Modified

Ninguno — `requirements.txt`, `pyproject.toml`, código fuente `src/ids/` intactos.

## Decisions Made

Las decisiones se reflejan en `key-decisions:` del frontmatter. Resumen de alto nivel:

1. **N=500 en fixture** — mínimo para SMOTE k_neighbors=5 con clase minoritaria 100, ejecución <1s
2. **2 tests (no 1)** — principal valida flujo completo; secundario aisla sanidad segment para facilitar debug
3. **`pipe[:-1].transform(X_test)` canónico** — slicing robusto a renombres + reusable Phase 4/6
4. **Fixture monocategórico LAN** — refleja realidad CICIDS2017 + patrón `handle_unknown='ignore'` inferencia
5. **Shape assert `== 4`** (3 num + 1 OHE), NO `== 5` — realidad del fit monocategórico
6. **Notebook + .pkl diferidos al lab UD** — coherente con Phase 2 02-02; contrato probado aquí
7. **Commit sin `--no-verify`** — single plan Wave 2, no hay paralelismo con overlap
8. **Runtime Python 3.12** — dev host forward-compat; lab UD será 3.11

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `imblearn.Pipeline.transform` no disponible cuando último step es SMOTE**
- **Found during:** Task 1 primera ejecución de `pytest tests/test_pipeline_e2e.py`
- **Issue:** La receta literal del plan (también presente en RESEARCH §E2E Integration) usaba `bundle["pipeline"].transform(X_test)`, que lanza `AttributeError: This 'Pipeline' has no attribute 'transform'`. Es un quirk conocido de `imblearn.pipeline.Pipeline`: los resamplers (SMOTE) al ser último paso cierran el método `transform` porque semánticamente resamplers solo se aplican en `fit_resample`, no en transformación.
- **Fix:** Cambiado a `bundle["pipeline"][:-1].transform(X_test)` — slicing del pipeline para excluir el resampler. Recorre solo el ColumnTransformer.
- **Impacto:** Corrige la receta del plan Y establece el patrón canónico que Phase 4 (scoring test set) y Phase 6 (inferencia API) deberán usar. Documentado inline con 4 líneas de comentario.
- **Files modified:** `tests/test_pipeline_e2e.py`
- **Commit:** `9b4c1bd`

**2. [Rule 1 - Bug] OHE con fixture monocategórico produce 1 columna, no 2**
- **Found during:** Task 1 segunda ejecución tras el fix #1
- **Issue:** Assert inicial `X_test_transformed.shape[1] == 5` fallaba con `assert 4 == 5`. Lógica errónea: OneHotEncoder fitteado sobre una sola categoría ('LAN', porque el fixture solo añade LAN) emite 1 columna OHE (`segment_LAN`), no 2 (`segment_LAN` + `segment_WLAN`).
- **Fix:** Assert corregido a `shape[1] == 4` (3 num + 1 OHE) con comentario explicando que esto refleja el patrón real CICIDS2017 (solo LAN) y que si un WLAN llegara en inferencia, `handle_unknown='ignore'` emitiría vector 0s.
- **Files modified:** `tests/test_pipeline_e2e.py`
- **Commit:** `9b4c1bd` (parte del mismo commit single-task)

Ambos fixes mejoran la precisión semántica del test frente a la intención original del plan y están documentados inline para evitar regresiones futuras.

## Authentication Gates

Ninguno — plan 100% autónomo sobre tests locales y APIs ya instaladas.

## Cross-platform Verification

- `grep -n "os.path.join" tests/test_pipeline_e2e.py` → 0 matches (exit 1)
- Todo el código usa `pathlib.Path` y `tmp_path` (pytest builtin) — compatible macOS + Linux + Windows
- Fixture sintético pure pandas/numpy — sin I/O de disco excepto `tmp_path` para el bundle

## Known Stubs

Ninguno. Los 2 tests son trayectorias completas e2e; cero placeholders, cero TODOs en el archivo.

## TDD Gate Compliance

| Gate | Status | Notas |
|------|--------|-------|
| RED | N/A | La "implementación" bajo test (`ids.preprocess` + `ids.features`) ya existe desde 03-01/03-02. Escribir un RED artificial (test que importa módulo inexistente) no aportaría valor — sería teatro TDD. |
| GREEN | ✅ `9b4c1bd` | Test e2e escrito contra APIs existentes; 2 passed en primera iteración válida (tras fixes Rule 1 del quirk imblearn + OHE monocategórico) |
| REFACTOR | N/A | El código es literal de la espec + 2 fixes Rule 1; sin duplicación, sin lógica a consolidar |

El plan explícitamente usó `tdd="true"` pero indicó commit format `feat(03-03)` (no `test(03-03)`), coherente con el caso de "test que valida APIs ya GREEN". Esto es normal en tests de integración e2e — el gate TDD protege implementación a ser escrita, no composición de módulos ya verdes.

## Issues / Deferred Items

**Diferidos al lab UD (coherentes con patrón Phase 2 02-02 y Phase 1 01-01):**

| Categoría | Item | Razón |
|-----------|------|-------|
| Notebook execution | `jupyter nbconvert --execute notebooks/02_preparation.ipynb` | Requiere dataset LYCOS-IDS2017 (1.5 GB) descargado en `data/raw/cicids2017/`; el notebook será thin wrapper sobre las APIs ya testeadas aquí |
| Artefacto físico | `data/models/preprocess.pkl` sobre dataset real | Se genera al ejecutar el notebook con datos completos en venv Windows Python 3.11; el contrato `save_pipeline` está probado aquí |

Los 5 success criteria de Phase 3 del ROADMAP quedan cubiertos como sigue:

| Criterio | Cobertura |
|----------|-----------|
| #1 (`nbconvert --execute` + `isinstance imblearn`) | Contrato probado en `test_preprocess_pipeline.py` (03-01) + composición en `test_pipeline_e2e.py` (este plan) |
| #2 (split ANTES de SMOTE) | `stratified_split` + `imblearn.Pipeline.fit_resample` separados en `test_pipeline_e2e`; orden verificable por inspección |
| #3 (`joblib.load` sin errores) | Round-trip `save_pipeline → load_pipeline` validado en `test_preprocess_serialization.py` (03-01) + en `test_pipeline_e2e.py` |
| #4 (schema parity NFStream↔CICIDS2017) | `test_features_schema.py::test_schema_parity_nfstream_output` (03-02, gated `@skip_if_no_nfstream`) |
| #5 (`segment` re-cargable desde parquet) | `add_segment` probado en 03-02 + preservación tras split en `test_pipeline_e2e.py`; materialización parquet es responsabilidad del notebook diferido |

## User Setup

Ninguno. Plan 100% automatizable, no requiere hardware ni acciones del usuario.

## Next Phase Readiness

### Phase 4 (Modelado)
Puede comenzar inmediatamente. El test e2e demuestra que:
- `build_preprocess_pipeline()` se compone correctamente con training downstream (`X_res, y_res = pipe.fit_resample(X_train, y_train)` lista para `RandomForestClassifier(random_state=SEED).fit(X_res, y_res)`)
- `pipe[:-1].transform(X_test)` es el patrón para scorear holdout (Phase 4 success criterion #2 — tabla 3×5 de F1 por fold)
- `save_pipeline` + `load_pipeline` bundle sobrevive serialization (Phase 4 MODEL-TRAIN-04 — serializar RF/XGB/AE con `{model, label_encoder, feature_names, sklearn_version}` análogo)

### Phase 5 (DOC-02 Limitaciones)
- `notebooks/02_preparation.ipynb` se genera en el lab UD como thin wrapper sobre las 4+1 APIs aquí probadas
- La lista de 25 features `_FILL_ZERO_COLUMNS` de 03-02 es material directo para DOC-02

### Phase 6 (Inference API)
- El endpoint `/classify` llamará `bundle = load_pipeline('data/models/preprocess.pkl')` → `X = X[bundle['feature_names']]` → `X_transformed = bundle['pipeline'][:-1].transform(X)` → `model.predict(X_transformed)`. El patrón está establecido aquí.

## Self-Check: PASSED

**Files created (found):**
```text
FOUND: tests/test_pipeline_e2e.py
```

**Commits found in git log:**
```text
FOUND: 9b4c1bd feat(03-03): add e2e integration test for Phase 3 pipeline (MODEL-PREP-03)
```

**Runtime verification (venv `/tmp/ids-venv-eda`, Python 3.12.12):**
```text
pytest tests/test_pipeline_e2e.py -v → 2 passed in 1.63s
pytest tests/ -q → 121 passed, 3 skipped in 2.29s  (sin regresión Phase 1+2 ni 03-01/03-02)
```

**Static verification (automated block del plan):**
```text
VERIFY BLOCK EXIT 0: all greps passed
  - grep "^def test_pipeline_e2e" → match
  - grep "from ids.preprocess import" → match
  - grep "build_preprocess_pipeline/stratified_split/save_pipeline/load_pipeline" → match
  - grep "from ids.features import add_segment" → match
  - grep "from ids.config import SEED" → match
  - grep "fit_resample/transform/np.random.default_rng" → match
```

**Cross-platform:** `grep -n "os.path.join" tests/test_pipeline_e2e.py` → 0 matches (exit 1).

**Stack-lock:** `git diff requirements.txt pyproject.toml` → vacío.

**Coverage global:** 82% (pre-existente desde 03-02; el 18% restante es `src/ids/features/schema.py` y `flow_extractor.py` que requieren nfstream — gated `@skip_if_no_nfstream` en dev host; gate formal corre en venv lab UD Python 3.11 con nfstream instalado, mismo patrón Phase 2 NBTEST=1). NO es regresión introducida por 03-03: `pytest tests/ --ignore=tests/test_pipeline_e2e.py --cov=ids` retorna los mismos 82%.
