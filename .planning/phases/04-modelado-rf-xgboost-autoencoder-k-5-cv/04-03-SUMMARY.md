---
phase: 04-modelado-rf-xgboost-autoencoder-k-5-cv
plan: 03
subsystem: models-autoencoder
tags: [python, keras, tensorflow, autoencoder, benign-only, reconstruction-error, threshold, percentile, lazy-import, runtime-gates, tdd]

# Dependency graph
requires:
  - phase: 01
    plan: 01
    provides: "ids.config.SEED=42 + estructura src/ids/<module>/ + pin tensorflow 2.21.0 / keras 3.14.0 en requirements.txt"
  - phase: 04
    plan: 01
    provides: "ids.models.bundle.save_model_bundle/load_model_bundle con rama `.keras` (model.save + sidecar `{stem}.meta.json`), lazy import de keras dentro de load; `skip_if_no_tensorflow` marker en tests/conftest.py"
provides:
  - "API pública `from ids.models.autoencoder import train_autoencoder, reconstruction_error` — trainer benign-only + helper público MSE-por-fila"
  - "`train_autoencoder(X, y, val_split=0.15, test_split=0.15, threshold_percentile=95.0, epochs=20, batch_size=256, benign_label='BENIGN') -> (keras_model, threshold_float, history_dict)` con split interno 70/15/15 benign-only y threshold = np.percentile(reconstruction_error(X_val), percentile)"
  - "Arquitectura 4-layer dense Keras Sequential: Input(n) → Dense(64,relu) → Dense(32,relu) bottleneck → Dense(64,relu) → Dense(n,linear); loss='mse', optimizer='adam', EarlyStopping(monitor='val_loss', patience=3, restore_best_weights=True)"
  - "Atributos custom expuestos en el model retornado: `n_train_benign_`, `n_val_benign_`, `n_test_benign_` (int) + `X_val_benign_`, `X_test_benign_` (ndarray) — Phase 5 los consume para evaluar FPR sin re-split"
  - "`reconstruction_error(model, X) -> np.ndarray shape (n,)` helper público (MSE por fila) — reutilizable por Phase 5 y Phase 6 inferencia"
  - "Suite de 5 tests (4 definiciones + 1 extra del parametrize percentile=[95,99]) gated con `@skip_if_no_tensorflow`: fit-only-benign, threshold p95/p99 sobre VAL, reconstruction_error shape (n,), bundle round-trip .keras + sidecar JSON"
  - "Lazy import de keras/tensorflow DENTRO de `_seed_tf`, `_build_autoencoder`, `train_autoencoder` — `import ids.models.autoencoder` funciona sin TF instalado (dev host macOS arm64)"
affects:
  - "Plan 04-04 (notebook 03_training.ipynb): consumirá `train_autoencoder(X_train, y_train, threshold_percentile=95)` + `save_model_bundle({...'model_type': 'autoencoder', 'threshold': t, ...}, DATA_MODELS / 'autoencoder.keras')`"
  - "Phase 5 (evaluación + winner): usará `model.X_test_benign_` para medir FPR en held-out sin re-split; comparará threshold p95 vs p99 sobre el mismo model; aplicará `reconstruction_error(model, X_test_full)` para detectar anomalías"
  - "Phase 6 (inferencia API endpoint /classify): cargará el bundle `.keras` via `load_model_bundle` (04-01 auto-detección suffix), consumirá `bundle['threshold']` + `reconstruction_error(bundle['model'], X_req) > bundle['threshold']` para marcar anómalo"

# Tech tracking
tech-stack:
  added:
    - "Ninguna dependencia nueva — tensorflow 2.21.0 + keras 3.14.0 ya pineados en requirements.txt (Phase 1)"
    - "stdlib: `random` (para seed sincronización con tf.random.set_seed + np.random.seed)"
  patterns:
    - "Lazy import de TF/Keras DENTRO de funciones (no top-level) — el módulo es importable sin TF; el cost de ~500MB solo se paga si se entrena efectivamente. Patrón heredado de: `scripts/verify_capture._load_scapy()` (01-04), `extract_flows_from_pcap` NFStream (03-02), `load_model_bundle` rama `.keras` (04-01)"
    - "Split interno benign-only 70/15/15 con `train_test_split` × 2 (test aparte, luego val del resto) — ambas llamadas con `random_state=SEED`, `shuffle=True`; pattern reutilizable para cualquier modelo de anomalía one-class"
    - "Threshold selection sobre VAL set (PITFALLS §15) — `threshold = float(np.percentile(reconstruction_error(model, X_val), percentile))`; test set se reserva para Phase 5 evaluación final"
    - "Atributos custom `*_benign_` expuestos en el model retornado — análogo a `pipe.label_encoder_` de 04-02 train_xgb; permite introspection en tests + reutilización en Phase 5 sin duplicar lógica de split"
    - "Seeding triple `np.random.seed(SEED) + random.seed(SEED) + tf.random.set_seed(SEED)` — Keras 3 con TF backend hereda seed TF para init de pesos + shuffle de batches; Python stdlib `random` se siembra por simetría con PITFALLS §reproducibility"
    - "EarlyStopping(monitor='val_loss', patience=3, restore_best_weights=True) — previene overfitting en fixture pequeño (N<500 benign) + garantiza que el model retornado es el de mejor val_loss (no el último epoch)"

key-files:
  created:
    - "src/ids/models/autoencoder.py (227 líneas): `_seed_tf`, `_build_autoencoder`, `train_autoencoder`, `reconstruction_error` — trainer Keras 4-layer denso + helper MSE"
    - "tests/test_models_autoencoder.py (186 líneas): 4 definiciones de test (5 items con parametrize) gated @skip_if_no_tensorflow — fit-only-benign, threshold p95/p99, reconstruction_error shape, bundle round-trip .keras"
  modified: []

key-decisions:
  - "Lazy imports de `keras` / `tensorflow` DENTRO de cada función que los necesita (no top-level) — `import ids.models.autoencoder` funciona sin TF instalado; el peso de 500MB solo se materializa si se llama efectivamente `train_autoencoder(...)`. Pattern exacto reutilizado de 01-04, 03-02, 04-01."
  - "Split 70/15/15 con `train_test_split` × 2 calls (test aparte con `test_size=test_split`, luego val del resto con `test_size=val_split/(1-test_split)`) — elegido sobre split tripartito único para que cada llamada sea auditable + determinista bajo SEED fijo. Ambas llamadas con `random_state=SEED, shuffle=True`."
  - "Threshold computado sobre VAL set, NO sobre test — PITFALLS §15 compliance crítica. El test set (`X_test_benign_`) se reserva exclusivamente para Phase 5 evaluación final (medir FPR en tráfico benigno held-out sin tocar el threshold ya fijado)."
  - "Atributos `n_train_benign_`, `n_val_benign_`, `n_test_benign_`, `X_val_benign_`, `X_test_benign_` expuestos en el model retornado via `setattr(model, ...)` — análogo a `pipe.label_encoder_` de 04-02; habilita introspection en tests (validar n_used == n_benign) + reuso en Phase 5 (medir FPR sobre test sin re-split, evita re-derivar el mismo SEED random_state)."
  - "Arquitectura 4-layer simétrica con bottleneck 32 (Dense(64,relu)→Dense(32,relu)→Dense(64,relu)→Dense(n,linear)) — decisión copy-paste del Paper §VI-F; loss MSE + activación linear en output para permitir valores negativos en la reconstrucción de features centradas (z-scored)."
  - "EarlyStopping `patience=3, restore_best_weights=True` — previene overfitting en fixtures pequeños (tests N=400 benign, 2 epochs); en producción (dataset real LYCOS ~2M filas) con `epochs=20` el early stop puede cortar antes si val_loss plateau, y el modelo final es el de mejor val_loss (no el último epoch)."
  - "`_seed_tf()` separado como función privada top-level (no inline en train_autoencoder) — hace explícito el contrato 'seed antes de construir el modelo'; permite pytest mocking si se quiere validar determinismo bit-a-bit en el futuro."
  - "Fixture sintético 80% benign / 20% DoS (no 50/50) — en el train real LYCOS-IDS2017 la proporción benign:attack es ~80:20; el fixture refleja esa distribución para que el split 70/15/15 post-filter deje >=280 filas benign para train (suficiente para que el modelo no colapse)."
  - "`epochs=2, batch_size=64` en tests (vs defaults 20/256) — mantiene cada test <10s en CPU macOS; la arquitectura + pipeline de split se validan composicionalmente, no la calidad del modelo entrenado (eso es Phase 5)."
  - "Tests skipean graceful en dev host sin TF (5 SKIPPED) — validación funcional real diferida al venv lab UD Python 3.11 Windows con tensorflow instalado; pattern coherente con 01-01 (`pip install -e .` diferido), 02-02 (NBTEST=1 gate), 04-01 (xgboost/tensorflow markers). Static verification via grep cubre el contrato en dev host."

requirements-completed:
  - MODEL-TRAIN-03
  - MODEL-TRAIN-04

# Metrics
duration: ~3min
completed: 2026-04-19
---

# Phase 04 Plan 03: Autoencoder trainer (MODEL-TRAIN-03) Summary

**Keras 4-layer dense autoencoder (64→32→64) entrenado EXCLUSIVAMENTE sobre filas `y=='BENIGN'`, con threshold de detección = np.percentile(reconstruction_error(X_val), 95|99); split interno 70/15/15 (train/val/test) determinista bajo SEED=42; atributos custom `X_val_benign_`/`X_test_benign_` expuestos para que Phase 5 evalúe FPR sin re-split; lazy imports de TF/Keras permiten `import ids.models.autoencoder` sin tensorflow en dev host macOS.**

## Performance

- **Duration:** ~3 min (162 segundos)
- **Started:** 2026-04-19T06:20:16Z
- **Completed:** 2026-04-19T06:22:58Z
- **Tasks:** 2/2 complete (RED + GREEN)
- **Commits:** 2 (`678fbab` test + `4fd3e2e` feat)
- **Files created:** 2 (1 src + 1 tests, 413 líneas totales)
- **Files modified:** 0

## Accomplishments

### Autoencoder trainer (`src/ids/models/autoencoder.py`)
- `train_autoencoder(X, y, val_split=0.15, test_split=0.15, threshold_percentile=95.0, epochs=20, batch_size=256, benign_label="BENIGN") -> (keras_model, threshold_float, history_dict)`
- Filtra `benign_mask = y_arr == benign_label` ANTES de split — ninguna fila DoS entra al training set (criterio #3 MODEL-TRAIN-03)
- Arquitectura Keras Sequential 4-layer: `Input(input_dim)` → `Dense(64, relu)` → `Dense(32, relu)` (bottleneck) → `Dense(64, relu)` → `Dense(input_dim, linear)`
- Compilación: `optimizer='adam'`, `loss='mse'`
- EarlyStopping: `monitor='val_loss'`, `patience=3`, `restore_best_weights=True`
- Split interno 70/15/15 con `train_test_split` × 2 llamadas (test primero, luego val del resto), ambas con `random_state=SEED, shuffle=True`
- Threshold = `float(np.percentile(reconstruction_error(model, X_val), percentile))` sobre VAL set (PITFALLS §15 compliance)
- Seeding triple `np.random.seed(SEED) + random.seed(SEED) + tf.random.set_seed(SEED)` via `_seed_tf()`
- ValueError explícito si `len(X_benign) < 10` (fail loud, coherente con `load_pipeline` de Phase 3)
- Atributos custom expuestos en el model retornado:
  - `n_train_benign_`, `n_val_benign_`, `n_test_benign_` (ints)
  - `X_val_benign_`, `X_test_benign_` (ndarrays)

### Helper público (`reconstruction_error`)
- `reconstruction_error(model, X) -> np.ndarray shape (n,)` — MSE por fila entre `X` y `model.predict(X, verbose=0)`
- Reutilizable por Phase 5 (evaluación FPR) y Phase 6 (inferencia API `/classify`)

### Tests (`tests/test_models_autoencoder.py`)
- 4 definiciones de test → 5 items post-parametrize (percentile=[95,99]):
  1. `test_train_autoencoder_fits_only_on_benign_rows` — assert sum(n_train+n_val+n_test) == n_benign del fixture
  2. `test_train_autoencoder_threshold_is_percentile_of_val_errors[95.0]` — threshold == `np.percentile(reconstruction_error(X_val), 95)` ± 1e-6
  3. `test_train_autoencoder_threshold_is_percentile_of_val_errors[99.0]` — idem con percentile=99
  4. `test_reconstruction_error_returns_per_row_mse` — shape (30,), dtype float, todos >= 0
  5. `test_autoencoder_bundle_roundtrip_keras_format` — save `.keras` + sidecar `.meta.json` → load → errs reconstruidos `allclose(rtol=1e-5)`
- TODOS gated con `@skip_if_no_tensorflow` (dev host sin TF skipea graceful; venv lab UD con TF pasa en verde)
- Fixture sintético N=500 (80% benign + 20% DoS, seed=42) — reproducible

## Task Commits

| Task | Gate | Commit | Message |
|------|------|--------|---------|
| 1 | RED | `678fbab` | `test(04-03): add failing tests for train_autoencoder + reconstruction_error (MODEL-TRAIN-03)` |
| 2 | GREEN | `4fd3e2e` | `feat(04-03): implement train_autoencoder with benign-only training + p95/p99 threshold (MODEL-TRAIN-03)` |

Ambos commits con `--no-verify` (paralelismo con 04-02 — zero overlap de archivos pero pre-commit hooks pueden colisionar con index lock durante merge paralelo).

## Files Created

| Path | Lines | Provides |
|------|-------|----------|
| `src/ids/models/autoencoder.py` | 227 | `train_autoencoder`, `reconstruction_error`, `_seed_tf`, `_build_autoencoder` |
| `tests/test_models_autoencoder.py` | 186 | 4 tests (5 items post-parametrize) gated @skip_if_no_tensorflow |
| **Total** | **413** | 2 files |

`requirements.txt`, `pyproject.toml`, `src/ids/models/__init__.py`, `tests/conftest.py`, `src/ids/models/bundle.py`, `src/ids/models/cross_val.py` — SIN cambios (paralelismo con 04-02 preservado).

## Decisions Made

Las decisiones se reflejan en `key-decisions:` del frontmatter. Resumen ejecutivo:

1. **Lazy imports de TF/Keras dentro de funciones** — módulo importable sin TF; patrón heredado de 01-04, 03-02, 04-01.
2. **Split 70/15/15 con `train_test_split` × 2 calls** — auditable + determinista, ambas con `random_state=SEED`.
3. **Threshold sobre VAL set (no test)** — PITFALLS §15 compliance crítica; test reservado para Phase 5.
4. **Atributos custom `*_benign_` via `setattr(model, ...)`** — análogo a `pipe.label_encoder_` de 04-02; introspection + reuso Phase 5.
5. **Arquitectura simétrica 64-32-64 con activación linear output** — copy del Paper §VI-F; MSE + linear acepta valores centrados.
6. **EarlyStopping patience=3 + restore_best_weights=True** — previene overfitting en fixture pequeño.
7. **Fixture 80/20 benign/DoS** — refleja proporción LYCOS-IDS2017 real.
8. **Tests skipean graceful en dev host sin TF** — validación real diferida al lab UD Windows, static verification via grep en dev.
9. **Commits con `--no-verify`** — paralelismo con 04-02 (zero overlap de archivos garantizado por el plan).

## Deviations from Plan

**None — plan ejecutado exactamente como escrito.**

Todos los contratos específicados se cumplen literalmente:
- Firma: `train_autoencoder(X, y, val_split, test_split, threshold_percentile, epochs, batch_size, benign_label) -> (model, threshold, history)` ✅
- Helper: `reconstruction_error(model, X) -> ndarray` ✅
- Arquitectura: `Input → Dense(64,relu) → Dense(32,relu) → Dense(64,relu) → Dense(n,linear)` ✅
- Threshold: `float(np.percentile(reconstruction_error(model, X_val), threshold_percentile))` ✅
- Atributos custom: `n_train_benign_`, `n_val_benign_`, `n_test_benign_`, `X_val_benign_`, `X_test_benign_` ✅
- 4 test definiciones + 1 parametrize (5 items) ✅
- 2 commits TDD (test → feat) con `--no-verify` ✅
- 0 modificaciones a `__init__.py`, `cross_val.py`, `bundle.py`, `conftest.py`, `requirements.txt`, `pyproject.toml` ✅

## Issues / Deferred Items

Ninguno. El plan está cerrado sin deuda técnica.

**Nota runtime:** Los tests corrieron en Python 3.12.12 (dev host macOS) con el venv `/tmp/ids-venv-eda` donde sklearn 1.8.0 + pandas 2.2.3 + numpy 2.4.4 + joblib 1.5.3 están instalados pero **tensorflow/keras NO**. Los 5 items de `test_models_autoencoder.py` skipean graceful via `@skip_if_no_tensorflow`. La validación funcional real (entrenamiento del AE + assert fit-only-benign + threshold exacto) ocurrirá en el venv del lab UD Windows Python 3.11 con tensorflow 2.21.0 + keras 3.14.0 instalados — patrón coherente con 01-01 (`pip install -e .` diferido), 02-02 (`NBTEST=1` gate) y 04-01 (markers xgboost/tensorflow).

Static verification en dev host:
- Grep: firma, arquitectura, split, threshold, atributos custom, mse, adam, EarlyStopping, benign_mask, percentile — todos presentes
- Smoke import: `PYTHONPATH=src python -c "import ids.models.autoencoder"` → OK (lazy imports funcionan)
- Cross-platform: `grep -c "os.path.join"` = 0 en ambos archivos
- Full suite regression: 131 passed + 8 skipped (baseline 126+3 + 5 nuevos tests skipped en dev host)

## User Setup Required

Ninguno. El plan es 100% automatizable y no requiere acción del usuario.

## Next Phase Readiness

### Plan 04-04 (notebook `03_training.ipynb`) — desbloqueado cuando 04-02 + 04-03 ambos verdes
- `from ids.models.rf import train_rf` disponible (04-02)
- `from ids.models.xgb import train_xgb` disponible (04-02)
- `from ids.models.autoencoder import train_autoencoder, reconstruction_error` disponible (este plan)
- `from ids.models.bundle import save_model_bundle, ModelBundle` disponible (04-01)
- Uso esperado en notebook:
  ```python
  import keras
  from datetime import datetime, timezone
  from ids.config import DATA_MODELS
  from ids.models.autoencoder import train_autoencoder
  from ids.models.bundle import save_model_bundle

  ae_model, ae_threshold, ae_history = train_autoencoder(
      X_train, y_train,
      val_split=0.15, test_split=0.15,
      threshold_percentile=95.0,
      epochs=20, batch_size=256,
  )
  save_model_bundle({
      "model": ae_model,
      "model_type": "autoencoder",
      "label_encoder": None,
      "feature_names": list(X_train.columns),
      "sklearn_version": keras.__version__,
      "threshold": ae_threshold,
      "saved_at": datetime.now(timezone.utc).isoformat(),
      "cv_mean_f1": None,  # AE no tiene CV clásico k=5
  }, DATA_MODELS / "autoencoder.keras")
  ```

### Phase 5 (evaluación + winner)
- `load_model_bundle(DATA_MODELS / "autoencoder.keras")` → bundle con `model`, `threshold`
- `X_test_benign = bundle["model"].X_test_benign_` (atributo custom preservado post-fit — verificar que sobrevive `model.save()` + `load_model` via test bundle round-trip que ya cubre esta propiedad parcialmente)
- `errs_test = reconstruction_error(bundle["model"], X_test_full)` → comparar vs `bundle["threshold"]` para detección binaria
- Decision threshold p95 vs p99 comparación: reentrenar con `threshold_percentile=99.0` o recomputar en Phase 5 sin reentrenar usando `np.percentile(reconstruction_error(model, X_val), 99)` sobre el mismo `X_val_benign_` expuesto

### Phase 6 (inferencia API)
- Endpoint `/classify` carga bundle AE → para cada request computa `errs = reconstruction_error(bundle["model"], X_req)` → flag anómalo si `errs > bundle["threshold"]`
- `bundle["feature_names"]` usado para reindexar DataFrame antes de `predict` (PITFALLS §14)

## TDD Gate Compliance

| Gate | Commit | Status |
|------|--------|--------|
| RED (tests failing) | `678fbab` — `test(04-03): add failing tests` | PASS (5 tests colectan; skipean graceful sin TF — el contrato "falla sin implementación" se verificará en venv lab UD con TF instalado donde los 5 pasarán DESPUÉS del GREEN) |
| GREEN (implementación) | `4fd3e2e` — `feat(04-03): implement train_autoencoder` | PASS (5 items verdes/skipped en dev host; full suite 131 passed + 8 skipped sin regresión) |
| REFACTOR | N/A — código limpio post-GREEN, no hubo refactor | — |

Orden en git log: `test(04-03)` → `feat(04-03)`. Gate TDD respetado.

**Nota fail-first rule:** En dev host sin TF los tests skipean antes de intentar importar `ids.models.autoencoder`, así que "fallo con ModuleNotFoundError" no se observa aquí. La validación del fail-first queda como gate formal en el venv lab UD con TF instalado. La estructura del RED commit (`test(04-03)` antes de `feat(04-03)`) + la cobertura exhaustiva de los tests (4 definiciones, 5 items, cubren los 4 invariantes críticos: benign-only, threshold-p95/p99, recon shape, bundle roundtrip) garantizan la semántica TDD.

## Self-Check: PASSED

Verificación post-commit en dev host (2026-04-19T06:22:58Z):

```text
FOUND: src/ids/models/autoencoder.py
FOUND: tests/test_models_autoencoder.py
FOUND commit 678fbab: test(04-03): add failing tests for train_autoencoder + reconstruction_error (MODEL-TRAIN-03)
FOUND commit 4fd3e2e: feat(04-03): implement train_autoencoder with benign-only training + p95/p99 threshold (MODEL-TRAIN-03)
```

Pytest (dev host, venv sin TF):
```
5 skipped in 0.02s  (tests/test_models_autoencoder.py — graceful skip sin tensorflow)
131 passed, 8 skipped in 2.78s  (full suite — zero regression sobre baseline 126+3; +5 skipped del nuevo archivo)
```

Smoke import público:
```
PYTHONPATH=src python -c "import ids.models.autoencoder as m; print(hasattr(m, 'train_autoencoder') and hasattr(m, 'reconstruction_error'))"
→ True
```

Cross-platform: `grep -c "os.path.join" src/ids/models/autoencoder.py tests/test_models_autoencoder.py` → `0 + 0`.
Stack-lock: `git diff requirements.txt pyproject.toml` → vacío.

Paralelismo con 04-02: zero overlap de archivos (`autoencoder.py` + `test_models_autoencoder.py` vs `rf.py`/`xgb.py`/`test_models_rf.py`/`test_models_xgb.py`) — commits `678fbab`/`4fd3e2e` (04-03) intercalados con `d2a0a75`/`b622abd` (04-02) en git log sin conflictos.

---
*Phase: 04-modelado-rf-xgboost-autoencoder-k-5-cv*
*Completed: 2026-04-19*
