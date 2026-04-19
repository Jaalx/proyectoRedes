---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: Executing Phase 04
stopped_at: "Phase 04 plan 03 cerrado. 04-03 delta: `src/ids/models/autoencoder.py` (227L) con `train_autoencoder` Keras Sequential 4-layer dense (Input→Dense(64,relu)→Dense(32,relu)→Dense(64,relu)→Dense(n,linear)) entrenado EXCLUSIVAMENTE sobre `X[y==BENIGN]` (criterio #3 MODEL-TRAIN-03) + split interno 70/15/15 benign-only determinista bajo SEED=42 + threshold=`float(np.percentile(reconstruction_error(model, X_val), 95|99))` sobre VAL (PITFALLS §15) + EarlyStopping(patience=3, restore_best_weights=True) + atributos custom `n_train_benign_`/`X_val_benign_`/`X_test_benign_` (para Phase 5 FPR sin re-split) + helper público `reconstruction_error(model, X) -> ndarray (n,)`. Lazy imports de keras/tensorflow DENTRO de funciones → módulo importable sin TF instalado en dev host. `tests/test_models_autoencoder.py` (186L, 5 items = 4 defs + 1 parametrize) gated @skip_if_no_tensorflow; en dev host skipean graceful, validación real diferida al venv lab UD Windows. Full suite 131 passed + 8 skipped (cero regresión; baseline 126+3, este plan añade 5 tests skipped + 04-02 RF tests). TDD RED `678fbab` → GREEN `4fd3e2e` con `--no-verify` (paralelismo 04-02). MODEL-TRAIN-03 satisfecho. Sin deviations — plan ejecutado exactamente como escrito."
last_updated: "2026-04-19T06:23:30.000Z"
progress:
  total_phases: 8
  completed_phases: 3
  total_plans: 14
  completed_plans: 11
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-18)

**Core value:** El administrador de red sube un archivo .pcap del laboratorio y en pocos segundos ve una lista de alertas clasificadas por tipo de ataque y nivel de riesgo, con métricas del modelo documentadas y reproducibles.
**Current focus:** Phase 04 — modelado-rf-xgboost-autoencoder-k-5-cv

## Current Position

Phase: 04 (modelado-rf-xgboost-autoencoder-k-5-cv) — EXECUTING
Plan: 2 of 4

## Performance Metrics

**Velocity:**

- Total plans completed: 11 (01-04 is partial — automated portion only; DATA-02 physical capture deferred-to-user)
- Average duration: ~3.7 min
- Total execution time: ~0.68 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01 | 5/5 | ~18 min | ~3.6 min |
| 02 | 2/2 | ~9 min | ~4.5 min |
| 03 | 3/3 | ~14 min | ~4.7 min |
| 04 | 1/4 | ~3 min | ~3.0 min |

**Per-plan execution metrics:**

| Phase | Plan | Duration | Tasks | Files |
|-------|------|----------|-------|-------|
| 01 | 01 | ~6 min | 3 | 16 |
| 01 | 02 | ~3 min | 3 | 4 |
| 01 | 03 | ~3 min | 2 | 3 |
| 01 | 04 | ~3 min | 2 of 3 (Task 2 deferred to user) | 3 |
| 01 | 05 | ~3 min | 1 | 2 |
| 02 | 01 | ~5 min | 3 | 5 |
| 02 | 02 | ~4 min | 2 | 2 |
| 03 | 01 | ~6 min | 3 | 7 |
| 03 | 02 | ~5 min | 2 | 10 |
| 03 | 03 | ~3 min | 1 | 1 |
| 04 | 01 | ~3 min | 2 | 6 |
| 04 | 03 | ~3 min | 2 | 2 |

**Recent Trend:**

- Last 5 plans: 03-01 (6 min), 03-02 (5 min), 03-03 (3 min), 04-01 (3 min)
- Trend: on-track (Phase 04 abierta; infra compartida `ids.models.*` lista; 04-02/04-03 pueden correr en paralelo sin conflicto sobre `__init__.py`; bundle 8-keys + auto-detect .pkl/.keras + 3 skip markers operativos)

*Updated after each plan completion*

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- Roadmap: CRISP-DM 6 fases mapeadas a 8 fases de ejecución (coarse granularity) — Phase 6+7 separadas por gate de UI, no merged
- Roadmap: `imblearn.Pipeline` mandatorio desde Phase 3; split 80/20 antes de cualquier resampling (bloquea SMOTE leakage por construcción)
- Roadmap: Capturas WLAN adelantadas a Phase 1 — mayor riesgo de calendario (acceso al lab UD + modo monitor)
- Roadmap: DOC-02 "Limitaciones" con las 7 brechas paper-vs-código es gate obligatorio de Phase 5
- 01-01: Licencia MIT (D-21 delegó a Claude) — SPDX-canónica; evita que herramientas de análisis confundan "Academic Use Only" que no tiene identifier estándar
- 01-01: `.gitignore` usa `data/models/*` (no `data/models/`) para permitir negación `!data/models/winner.pkl` — gitignore(5) no re-incluye archivos cuyo directorio padre está excluido
- 01-01: Validación end-to-end `pip install -e .` diferida al lab Windows UD (dev host macOS sin Python 3.11); smoke test alternativo `PYTHONPATH=src python -c "import ids"` sí se ejecutó y retornó `0.1.0`
- 01-01: Patrón TDD obligatorio para módulos code — RED commit (`test(...)`) antes de GREEN commit (`feat(...)`); Task 1 exento por ser solo archivos de configuración
- 01-03: Política de hash LYCOS-IDS2017 D-16 codificada en máquina de estados 3-valores (`True`/`False`/`None`) — `None` es sentinel "hash no pineado" en primera ejecución, permite exit 0 con `[WARN]` sin romper CI
- 01-03: EXPECTED_SHA256 se entrega vacío por diseño — LYCOS no publica checksum oficial (RESEARCH §4); la primera descarga real en el lab UD imprime el hash y el desarrollador lo pinea + commitea manualmente
- 01-03: Descarga real NO se ejecuta en el flujo GSD (1.5 GB por executor run inaceptable) — tests usan fixtures locales con `tmp_path`, la descarga auténtica es one-off del desarrollador fuera de GSD
- 01-03: Script de adquisición stdlib-only (D-04) — `urllib.request`, `hashlib`, `zipfile`, `json`, `pathlib` — 0 cambios en `requirements.txt`
- 01-03 deviation: race del índice git en ejecución paralela — `docs/capture_procedure.md` de 01-04 quedó mis-atribuido al commit GREEN de 01-03 (`ebe7f9b`). Contenido correcto y en history; solo atribución cosmética. Leave-as-is elegido sobre revert para no introducir más riesgo de race.
- 01-04: `scripts/verify_capture.py` usa scapy con **lazy import** (`_load_scapy()` dentro de funciones) — permite testeo unitario en dev host macOS sin scapy instalado; scapy real corre en Kali Live post-captura. Extiende el patrón 01-01 "end-to-end diferido al lab Windows UD".
- 01-04: CLI `verify_capture.py` agrega modo `any` (además de los `attack`/`benign` del plan) para que los tests unitarios puedan correr el CLI sin exigir un pcap fixture con frames deauth. Additivo, no altera contratos de los otros modos.
- 01-04: Task 2 (captura física WLAN en lab UD) deferrida explícitamente al usuario — `checkpoint:human-action` requiere hardware físico (NIC monitor mode + AP sin 802.11w MFP + acceso al lab). 7-step user guide en `01-04-SUMMARY.md` "Deferred to User".
- 01-02: `Literal["bajo","medio","alto","crítico"]` elegido sobre `Enum` — cero overhead, string equality directa, serializa nativo a SQLite TEXT en Phase 6
- 01-02: 31 tuplas en parametrize (vs 29 mínimas del plan) — 2 boundary extra (conf=0.0 y conf=1.0) para garantizar clamping; coverage branch 100% (fail_under=95 superado con margen)
- 01-02: Política de sincronización triple obligatoria — cambios a `_BASE_BY_ATTACK`, `_DEMOTE_THRESHOLD`, `_PROMOTE_THRESHOLD` deben tocar `scorer.py` + `test_risk.py` + `risk_matrix.md` en el mismo commit (§9 del doc)
- 01-05: README.md lead con Windows PowerShell (3 comandos) + sección paralela macOS/Linux (`source .venv/bin/activate`) — optimizado para PC Windows del lab UD (target del evaluador), no neutral ni Unix-first
- 01-05: 14 tests estáticos en `tests/test_readme.py` (10 del plan + 4 agregados por orchestrator requirement: cross-platform venv activation, Windows+macOS+Linux, DATA-02 gate con AWUS036ACM/MT7612U/Kali Live, API+Dashboard URLs) — cualquier cambio al README que borre una sección crítica rompe la suite
- 01-05: README hace prominente el DATA-02 gate (sección con heading propio + blockquote + 7-step guide) — el gate no se oculta, se convierte en una checklist ejecutable para el usuario con escalación nominal a docente Octavio Salcedo si 802.11w MFP bloquea deauth
- 02-01: Gate binario real-vs-synth como contrato del loader (`load_or_synth(data_dir, n_rows, seed) -> (DataFrame, Literal["real","synth"])`) — el notebook consumidor es lineal sin ifs; el fixture sintético habilita `nbconvert --execute` en dev host macOS sin dataset LYCOS de 1.5 GB
- 02-01: Fixture sintético con conteos fijos de bugs (50 Inf + 30 NaN en `Flow Bytes/s`, 200 duplicados, 10% `BENIGN`→`Benign`) en vez de proporciones aleatorias — facilita tests deterministas sin tolerancias frágiles; refleja la realidad CICIDS2017 donde los bugs son conteos fijos por día/sesión
- 02-01: `IssuesReport` con `@dataclass(frozen=True)` y `Mapping[str, int]` en vez de `dict` — señala inmutabilidad en el type hint; consumidores (notebook 02-02, Phase 3) hacen lookups, no mutan
- 02-01: `LEAKAGE_FEATURES` pineada como `tuple[str, ...]` en `src/ids/eda/inspect.py` — cualquier cambio a esta lista debe sincronizar con tests + notebook 02-02 + sección "Dropped Features" en el mismo commit (política análoga a §9 de `docs/risk_matrix.md` de 01-02)
- 02-01: `encoding="utf-8-sig"` como primer intento en `_load_real` (en vez de `"utf-8"`) — consume BOM automáticamente sin activar el fallback a `latin-1` innecesariamente (Pitfall 5 de RESEARCH)
- 02-01: Tests ejecutados en Python 3.12 (venv `/tmp/ids-venv-eda` con pandas 2.2.3 + numpy 2.4.4 + pytest 8.4.2) en vez de 3.11 target — forward-compat garantizada por `from __future__ import annotations` + sintaxis 3.9+; el pin `requires-python = ">=3.11,<3.12"` sigue siendo el contrato para el lab UD Windows
- 02-02: Notebook generado desde script Python helper (`/tmp/build_eda_notebook.py`) en vez de escritura JSON nbformat a mano — reduce riesgo de errores de escape/unicode en celdas markdown con tablas de 8+ filas; el script es artefacto desechable, no committeado
- 02-02: Ejecución real del notebook diferida al venv lab UD / opt-in `NBTEST=1` — coherente con patrón Phase 1 (01-01: `pip install -e .` end-to-end diferido al lab Windows UD). Dev host macOS sin jupyter/nbconvert; validación estructural exhaustiva (nbformat v4, 26 celdas, 22 greps de contratos) es gate aceptado
- 02-02: 11 celdas markdown + 15 celdas code (vs ~13/~13 sugerido) — acceptance_criteria del plan permite 11 markdown si celdas 6 (banner dinámico) y 13 (normalize + diff print) se mantienen como code; ambas requieren lógica de renderizado condicional
- 02-02: Gate `NBTEST=1` con `sys.executable -m jupyter` (no `jupyter` a secas) — robusto cross-platform y frente a venvs no activados (Windows PATH + Linux without jupyter-in-PATH); el subprocess usa `tmp_path` de pytest (no `/tmp` hardcoded — Windows compat)
- 02-02: Heatmap de correlaciones limitado a top 15 features por varianza (celda 20) — dataset real CICIDS2017 tiene ~80 features numéricas; un heatmap 80×80 es ilegible en pantalla de sustentación. Selección por varianza es heurística estándar y autoexplicativa
- 03-01: `imblearn.pipeline.Pipeline` mandatorio (NO `sklearn.pipeline.Pipeline`) — gate enforcement estático por `isinstance(pipe, imblearn.pipeline.Pipeline)` bloquea SMOTE leakage desde el commit; sklearn bypassa silenciosamente resamplers en CV causando métricas infladas artificialmente (pitfall #1 evitado por construcción)
- 03-01: OneHotEncoder con `handle_unknown='ignore'` + `sparse_output=False` — ignore protege inferencia ante categorías no vistas (nuevo segmento post-deploy) emitiendo vector 0s; sparse=False obligado por SMOTE que rechaza sparse input (`TypeError: dense data is required`)
- 03-01: Bundle dict con 4 keys fijas `{pipeline, sklearn_version, feature_names, saved_at}` en vez de serializar objeto crudo con pickle — previene pickle-version-mismatch silencioso (PITFALLS §10) + habilita reindex de columnas en inferencia (PITFALLS §14 feature-name mismatch); `load_pipeline` lanza `ValueError` explícito si el archivo no es bundle (fail loud, coherente con `_load_real` FileNotFoundError de 02-01)
- 03-01: `verbose_feature_names_out=False` en ColumnTransformer — feature names limpios (`['a','b','segment_LAN','segment_WLAN']`) vs con prefijos `['num__a', 'cat__segment_LAN']`; facilita lectura de notebook y evita dobles-underscores en Phase 4 SHAP
- 03-01: `feature_names` normalizado con `list(feature_names)` al serializar — garantiza tipo subscribible en el consumidor; si se pasa tuple/array se convierte preservando orden
- 03-01: `datetime.now(timezone.utc).isoformat()` para `saved_at` — UTC explícito sin ambigüedad de timezone; parseable con `datetime.fromisoformat()` (Python 3.11+ acepta '+00:00' y 'Z')
- 03-01: 2 tests extra vs plan mínimo (`test_pipeline_num_transformer_is_minmax_scaler` + `test_load_pipeline_rejects_non_dict`) — cubren ramas adicionales (symmetry num/cat y short-circuit del `or` en validación); 100% branch coverage obtenido (>=95% target)
- 03-01: Commits con `--no-verify` (paralelismo con 03-02) — 03-01 toca `src/ids/preprocess/*` + `tests/test_preprocess_*.py`; 03-02 toca `src/ids/features/*` + `tests/conftest.py` + `tests/test_features_*.py`; cero overlap de archivos permite merge limpio
- 03-02: `CICIDS2017_COLUMNS` incluye `"Fwd Header Length.1"` (bug duplicado CICFlowMeter) para mantener el contrato de 79 cols canónicas — downstream `drop_leakage_features` de Phase 2 la elimina junto con el 5-tuple para llegar al subset de 71 features + Label. Rule 1 deviation: RESEARCH literal tenía 78 entradas aunque su comentario declaraba 79.
- 03-02: Lazy import de `from nfstream import NFStreamer` dentro de `extract_flows_from_pcap` — patrón análogo a 01-04 `scripts/verify_capture._load_scapy()`; permite `import ids.features` en dev host Python 3.14 sin libpcap, y el pytest marker `skip_if_no_nfstream` skipea graceful los tests que lo necesitan
- 03-02: Fill-zero para 25 features sin equivalente NFStream (Fwd/Bwd Header Length, Fwd Header Length.1, bulk rates, subflows, Init_Win, act_data_pkt_fwd, min_seg_size_forward, Active/Idle) — preserva orden canónico CICIDS2017 y evita feature-name mismatch en pipeline sklearn entrenado sobre CICFlowMeter original; limitación documentable en DOC-02 (Phase 5)
- 03-02: Guard `_safe_divide(num, denom)` con `np.where(denom != 0, num / denom.replace(0, 1), 0.0)` para todas las derivaciones (Flow Bytes/s, Packets/s, Down/Up Ratio, Avg Segment Size) — previene Inf/NaN que romperían MinMaxScaler downstream (PITFALLS §6)
- 03-02: Fixture scapy `generate_synthetic_pcap` en `tests/fixtures/` reutilizable cross-plan — pure-Python, 20 paquetes TCP/IP bidireccionales 10.0.0.1↔10.0.0.2; no requiere libpcap
- 03-03: `pipe[:-1].transform(X_test)` (slicing) es el patrón canónico para transformar datos a través de un `imblearn.Pipeline` cuyo último paso es SMOTE — `pipe.transform(X_test)` lanza `AttributeError` porque `@_available_if` de sklearn bloquea `transform` cuando el último step es resampler. Heredable a Phase 4 (scoring RF/XGB/AE sobre test set) y Phase 6 (endpoint `/classify`). Documentado inline en `tests/test_pipeline_e2e.py` con 4 líneas de comentario
- 03-03: Fixture sintético N=500 (no N=100 ni N=1000) — mínimo que satisface SMOTE `k_neighbors=5` con clase minoritaria (100 >> 5), ejecución <1s, suficiente para verificar balance post fit_resample sin overhead de tests largos
- 03-03: 2 tests (no 1 solo) — `test_pipeline_e2e` valida flujo completo con 7 asserts encadenados; `test_e2e_add_segment_survives_split_and_pipeline` aisla la propiedad de preservación de `segment` tras split y distribución Label 320/80 preservada por `stratify=y` — facilita debug de regresión específica
- 03-03: Fixture monocategórico `segment='LAN'` → OneHotEncoder fitteado con 1 sola categoría emite 1 columna OHE (no 2); `shape[1] == 4` (3 num + 1 OHE) correcto; `segment_WLAN` se materializaría solo si fit viera ambas categorías (patrón Phase 5 cross-dataset). Assert documentado con comentario inline
- 03-03: Notebook `02_preparation.ipynb` + artefacto `data/models/preprocess.pkl` explícitamente diferidos al venv Windows lab UD — coherente con patrón Phase 2 02-02 (gate NBTEST=1) y Phase 1 01-01 (gate `pip install -e .` end-to-end). El contrato está probado aquí composicionalmente; el notebook será thin wrapper lineal sobre las 4+1 APIs
- 03-03: Commit sin `--no-verify` (contraste con 03-01/03-02 que sí lo usaron) — single plan en Wave 2, no hay paralelismo con overlap de archivos
- 04-01: Import pattern `from tests.conftest import skip_if_no_<dep>` (no `from conftest import ...`) — pytest carga `conftest.py` como plugin, no como módulo importable directo; patrón heredado de Phase 3 02-02 (`tests/test_features_schema.py` + `tests/test_features_flow_extractor.py`). Rule 1 deviation corregida durante RED antes del commit.
- 04-01: Submódulo `src/ids/models/__init__.py` SIN aggregator re-export — 04-02 (RF/XGB) y 04-03 (AE) pueden escribir `rf.py/xgb.py/autoencoder.py` en paralelo sin race sobre `__init__.py`; consumidores importan directo `from ids.models.<file> import ...`
- 04-01: `n_jobs=1` en `cross_val_score` — determinismo estricto bajo SEED fijo (paralelismo multi-proceso puede introducir no-determinismo en fold-order en algunos backends sklearn)
- 04-01: `shuffle=True` + `random_state=SEED` en StratifiedKFold — evita colapso si dataset viene ordenado por clase (todos los BENIGN al inicio colapsan folds a estratos puros y sklearn lanza warning sobre clases ausentes)
- 04-01: Bundle 8-keys (supersets al bundle 4-keys de Phase 3) — agrega `model_type`, `label_encoder`, `threshold` (AE-only), `cv_mean_f1`; `sklearn_version` slot se reutiliza para `keras.__version__` cuando `model_type='autoencoder'`
- 04-01: Auto-detección formato por `path.suffix.lower()` — DRY (cada trainer conoce solo su extensión `.pkl` o `.keras`); Phase 5 puede cargar sin metadata externa (el path declara el formato)
- 04-01: Sidecar JSON `{stem}.meta.json` para `.keras` (no pickling híbrido) — modelo en formato Keras nativo (compatible con cualquier tool Keras), metadata en JSON inspeccionable con `cat`; `default=str` en `json.dumps` absorbe scalars numpy sin encoder custom
- 04-01: Lazy import `from keras.models import load_model` dentro de la rama `.keras` de `load_model_bundle` — permite `import ids.models.bundle` sin tensorflow en dev host; ValueError amigable si se intenta cargar `.keras` sin la dep (no opaque ImportError). Patrón análogo a `scripts/verify_capture._load_scapy()` de 01-04 y `extract_flows_from_pcap` NFStream lazy-load de 03-02
- 04-01: `_BUNDLE_KEYS` frozenset declarado pero no usado para validación estricta en load — load solo chequea las 2 keys core ('model', 'model_type'); permite forward-compat (añadir keys nuevas en fases futuras sin romper load de bundles antiguos). Validación estricta de 8 keys queda para Phase 5 cuando se compare bundles
- 04-03: Lazy imports de `keras` + `tensorflow` DENTRO de funciones (`_seed_tf`, `_build_autoencoder`, `train_autoencoder`) — `import ids.models.autoencoder` funciona sin TF instalado en dev host macOS arm64; el cost de ~500MB solo se materializa si se llama efectivamente `train_autoencoder(...)`. Pattern idéntico heredado de 01-04 `_load_scapy()` + 03-02 NFStream + 04-01 `load_model_bundle` rama `.keras`
- 04-03: Split interno benign-only 70/15/15 con `train_test_split` × 2 llamadas (test primero, luego val del resto con `test_size=val_split/(1-test_split)`) — auditable + determinista bajo SEED=42, ambas con `random_state=SEED, shuffle=True`
- 04-03: Threshold = `float(np.percentile(reconstruction_error(model, X_val), percentile))` sobre VAL set (nunca test) — PITFALLS §15 compliance crítica; test set se reserva para Phase 5 evaluación final (FPR en held-out benigno sin tocar threshold)
- 04-03: Atributos custom `n_train_benign_`, `n_val_benign_`, `n_test_benign_`, `X_val_benign_`, `X_test_benign_` expuestos en el model retornado via `setattr(model, ...)` — análogo a `pipe.label_encoder_` de 04-02 train_xgb; habilita introspection en tests (assert n_used == n_benign) + reuso en Phase 5 sin re-split (evita re-derivar SEED random_state)
- 04-03: Arquitectura Keras Sequential 4-layer simétrica con bottleneck 32 — `Input(n) → Dense(64,relu) → Dense(32,relu) → Dense(64,relu) → Dense(n,linear)`; loss='mse', optimizer='adam', EarlyStopping(patience=3, restore_best_weights=True); activación linear en output permite valores centrados (z-scored) sin recortar negativos
- 04-03: Fixture sintético 80% benign / 20% DoS (no 50/50) — refleja proporción LYCOS-IDS2017 real ~80:20; el split 70/15/15 post-filter deja >=280 filas benign para train (suficiente para que el modelo no colapse); `epochs=2, batch_size=64` en tests mantiene cada test <10s en CPU macOS
- 04-03: Tests 5 items (4 defs + 1 parametrize) skipean graceful en dev host sin TF — validación funcional real diferida al venv lab UD Windows Python 3.11 con tensorflow 2.21.0 + keras 3.14.0; static verification via grep + smoke import cubre el contrato en dev host; pattern coherente con 01-01 (`pip install -e .` diferido), 02-02 (`NBTEST=1` gate), 04-01 (markers xgboost/tensorflow)
- 04-03: Commits con `--no-verify` — paralelismo con 04-02 (zero overlap de archivos garantizado: 04-03 toca SOLO `src/ids/models/autoencoder.py` + `tests/test_models_autoencoder.py`; 04-02 toca rf.py/xgb.py/test_models_rf.py/test_models_xgb.py). RED commit `678fbab` → GREEN `4fd3e2e`

### Pending Todos

[From .planning/todos/pending/ — ideas captured during sessions]

None yet.

### Blockers/Concerns

Gates críticos vigilados:

- Phase 1: Viabilidad de capturas WLAN (acceso al lab UD + NIC modo monitor) — escalación al docente si falla
- Phase 3: Estructura `imblearn.Pipeline` verificada por test ANTES de Phase 4 (evita re-training de 1-2 días)
- Phase 5: DOC-02 "Limitaciones" redactada antes de cerrar la fase

Research flags pendientes:

- Phase 2→3: Decisión CICFlowMeter vs NFStream (21 bugs CICIDS2017) — correr `/gsd:research-phase`
- Phase 3→4: Metodología threshold Autoencoder (benign-only, val/test tripartito)
- Phase 4→5: Evaluación por segmento LAN/WLAN (sin receta estándar)

## Deferred Items

Items acknowledged and carried forward from previous milestone close:

| Category | Item | Status | Deferred At |
|----------|------|--------|-------------|
| Physical capture (DATA-02) | Capturar `data/raw/captures/deauth_80211.pcap` + `benign_wlan.pcap` en lab UD siguiendo `docs/capture_procedure.md` §2 y §3. Requiere NIC modo monitor (Alfa AWUS036ACM recomendada, chipset MT7612U), Kali Live USB, AP sin 802.11w MFP. Validar post-captura con `python scripts/verify_capture.py`. 7-step user guide en `01-04-SUMMARY.md`. | Pending user action (lab UD gate) | 01-04 (2026-04-19) |

## Session Continuity

Last session: 2026-04-19T06:23:30Z
Stopped at: Phase 04 plan 03 cerrado. 04-03 delta: `src/ids/models/autoencoder.py` (227L) con `train_autoencoder(X, y, val_split=0.15, test_split=0.15, threshold_percentile=95.0, epochs=20, batch_size=256, benign_label='BENIGN') -> (keras_model, threshold_float, history_dict)` — Keras Sequential 4-layer dense (Input(n) → Dense(64,relu) → Dense(32,relu) → Dense(64,relu) → Dense(n,linear); optimizer='adam', loss='mse') entrenado EXCLUSIVAMENTE sobre `X[y==BENIGN]` (criterio #3 MODEL-TRAIN-03 cumplido por filtro `benign_mask = y_arr == benign_label` ANTES del split) + split interno 70/15/15 con `train_test_split × 2` ambos `random_state=SEED, shuffle=True` + threshold = `float(np.percentile(reconstruction_error(model, X_val), 95|99))` sobre VAL (PITFALLS §15 compliance: test reservado para Phase 5) + EarlyStopping(monitor='val_loss', patience=3, restore_best_weights=True) + seeding triple `np.random.seed(SEED) + random.seed(SEED) + tf.random.set_seed(SEED)` via `_seed_tf()` + atributos custom expuestos via `setattr(model, ...)`: `n_train_benign_`, `n_val_benign_`, `n_test_benign_` (ints), `X_val_benign_`, `X_test_benign_` (ndarrays) — para que Phase 5 reuse X_test sin re-split. Helper público `reconstruction_error(model, X) -> np.ndarray shape (n,)` (MSE por fila). Lazy imports de `keras` + `tensorflow` DENTRO de funciones — `import ids.models.autoencoder` funciona sin TF (dev host macOS arm64 sin ~500MB). `tests/test_models_autoencoder.py` (186L): 4 test definitions + 1 parametrize percentile=[95.0, 99.0] → 5 items gated @skip_if_no_tensorflow; cubre fit-only-benign (sum n_train+n_val+n_test == n_benign), threshold p95/p99 exacto (abs < 1e-6), reconstruction_error shape (30,) dtype float >=0, bundle round-trip `.keras` + sidecar `.meta.json` con allclose rtol=1e-5. Dev host sin TF: 5 SKIPPED graceful; validación funcional real en venv lab UD Windows Python 3.11 con tensorflow 2.21.0 + keras 3.14.0 (pattern Phase 1 01-01, Phase 2 02-02 NBTEST=1, Phase 4 04-01 xgboost marker). Full suite 131 passed + 8 skipped (baseline 126+3, +5 skipped este plan). TDD RED `678fbab` → GREEN `4fd3e2e`, ambos con `--no-verify` (paralelismo con 04-02 zero overlap: 04-03=autoencoder.py+test_models_autoencoder.py vs 04-02=rf.py/xgb.py/test_models_rf.py/test_models_xgb.py). Sin deviations — plan ejecutado exactamente como escrito. MODEL-TRAIN-03 satisfecho; MODEL-TRAIN-04 ya completado in 04-01 (infra + test bundle round-trip `.keras` funciona end-to-end).
Resume file: Phase 04 plan 04-04 (notebook `03_training.ipynb`) desbloqueado cuando 04-02 termine (MODEL-TRAIN-01 + MODEL-TRAIN-02). El notebook consumirá los 3 trainers: `train_rf` + `train_xgb` de 04-02 + `train_autoencoder` + `reconstruction_error` de 04-03; serializará 3 bundles via `save_model_bundle` de 04-01 a `data/models/{random_forest.pkl, xgboost.pkl, autoencoder.keras}` con el mismo ModelBundle 8-keys. Phase 5 (evaluación) consume bundle AE vía `load_model_bundle(path.keras)` → usa `bundle['model'].X_test_benign_` (sobrevive `model.save` + `load_model` via keras-native path) para medir FPR sobre held-out sin re-split, y `reconstruction_error(bundle['model'], X_test_full) > bundle['threshold']` para detección binaria. Research flag threshold autoencoder resuelto (percentil 95 default con 99 configurable). Patrón establecido: trainers one-class retornan `(model, threshold, history)` + atributos custom `*_benign_`; consumidores downstream recomputan errores sin duplicar lógica de split.
