---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: Executing Phase 07
stopped_at: "07-01 COMPLETO (Wave 1): `dashboard/{__init__, api_client, styling, plots}.py` (~500L combinados) + 3 test files + conftest.py append. IDSClient httpx wrapper con 4 métodos (classify/upload/events/metrics) que espejan 1:1 los endpoints Phase 6; 2 excepciones de dominio (APIConnectionError para ConnectError/Timeout; APIValidationError para 4xx con detail extraído); 5xx burbujea como httpx.HTTPStatusError intencional (bug del backend no se enmascara). Context manager con __enter__/__exit__/close para liberación de pooled connections. RISK_COLORS dict con 4 keys canónicas (bajo=#4CAF50 verde, medio=#FFEB3B amarillo, alto=#FF9800 naranja, crítico=#F44336 rojo — Material Design 500s) — sincronización triple enforced con risk/scorer.py + storage/schema.py + api/schemas.py. style_risk_column(val) retorna CSS 'background-color: #<hex>' con fallback #E0E0E0 (gris) para None/desconocidos (case-sensitive, 'ALTO' → gris — defense-in-depth sobre CHECK constraint). 3 funciones Plotly empty-first: timeseries_figure (px.line por segmento, hovermode='x unified'), attack_type_bar (px.bar descendente, showlegend=False), risk_donut (px.pie con hole=0.4 + color_discrete_map=RISK_COLORS para paridad visual con tabla Styler) — cada una acepta None/empty DF y retorna Figure con annotation centrada en español (_empty_figure helper). Gate DASH-07 enforced por test estático test_api_client_does_not_import_ids_inference (patrón 06-02 test_classify_flows_does_not_import_fastapi): lee source line-by-line, ignora comentarios/docstrings, asserta 0 líneas 'from ids.inference' o 'import ids.inference'. Marker skip_if_no_plotly añadido a conftest.py (append post-skip_if_no_shap, simetría con markers existentes). 22 tests nuevos (10 api_client + 5 styling + 7 plots) TODOS passing con httpx.MockTransport (sin uvicorn corriendo). 4 commits TDD (RED→GREEN por task, sin --no-verify; plan single-wave no paralelismo): bac3967 test RED api_client → 85b70e4 feat GREEN api_client → 31f455e test RED styling+plots → d70d958 feat GREEN styling+plots. Full regression 307 passed + 10 skipped (baseline 285+10, +22 nuevos, 0 regresiones). Grep 'from ids.inference|import ids.inference' dashboard/ → 0 matches. Smoke import 7 símbolos públicos OK. DASH-02 + DASH-03 + DASH-07 cerrados end-to-end API-side. Next: 07-02 Wave 2 (dashboard/app.py + pages/1_Alertas.py + pages/2_Historial.py + .streamlit/config.toml + AppTest tests) — compone IDSClient + 3 plots + RISK_COLORS sin lógica propia."
last_updated: "2026-04-19T15:12:00.000Z"
progress:
  total_phases: 8
  completed_phases: 6
  total_plans: 20
  completed_plans: 21
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-18)

**Core value:** El administrador de red sube un archivo .pcap del laboratorio y en pocos segundos ve una lista de alertas clasificadas por tipo de ataque y nivel de riesgo, con métricas del modelo documentadas y reproducibles.
**Current focus:** Phase 07 — despliegue-b-dashboard-streamlit-multip-gina

## Current Position

Phase: 07 (despliegue-b-dashboard-streamlit-multip-gina) — EXECUTING
Plan: 2 of 2

## Performance Metrics

**Velocity:**

- Total plans completed: 13 (01-04 is partial — automated portion only; DATA-02 physical capture deferred-to-user)
- Average duration: ~3.9 min
- Total execution time: ~0.85 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01 | 5/5 | ~18 min | ~3.6 min |
| 02 | 2/2 | ~9 min | ~4.5 min |
| 03 | 3/3 | ~14 min | ~4.7 min |
| 04 | 3/4 | ~12 min | ~4.0 min |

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
| 04 | 02 | ~6 min | 2 | 5 |

**Recent Trend:**

- Last 5 plans: 05-02 (~11min), 05-03 (4min), 06-01 (~12min), 06-02 (~5min)
- Trend: on-track (Phase 06 Wave 1 cerrado paralelo: 06-01 storage + 06-02 inference fachada; API-01 + API-06 + STORE-01..04 cerrados; solo queda Wave 2 06-03 FastAPI dependiente `src/ids/api/` que wire `from ids.inference import classify_flows, AlertRecord` + 4 endpoints + TestClient)

*Updated after each plan completion*
| Phase 04 P04 | ~3min | 2 tasks | 2 files |
| Phase 05 P01 | 4min | 2 tasks | 11 files |
| Phase 05 P03 | 4min | 2 tasks | 2 files |
| Phase 05 P02 | ~11min | 1 task | 6 files (5 created + 1 modified) |
| Phase 06 P01 | ~12min | 2 tasks (TDD) | 7 files (6 created + 1 modified) |
| Phase 06 P02 | ~5min | 2 tasks (TDD) | 3 files (3 created) |
| Phase 06 P03 | ~8min | 2 tasks (TDD) | 8 files (7 created + 1 modified) |
| Phase 07 P01 | ~6min | 2 tasks (TDD) | 8 files (7 created + 1 modified) |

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
- 04-02: `list(preprocess.steps) + [('clf', clf)]` — `preprocess.steps` es lista interna de `imblearn.Pipeline`; el `list(...)` explicita que se crea una NUEVA lista para no mutar el preprocess original. `Pipeline(steps=<new list>)` crea una instancia limpia del compuesto con orden `[preprocessor, smote, clf]`
- 04-02: `n_jobs=-1` en RandomForest y XGBClassifier (paralelismo máximo en fit) vs `n_jobs=1` en `cross_val_score` (determinismo fold-order de 04-01) — son dos niveles independientes; CV-level n_jobs afecta el orden de folds, estimator-level n_jobs solo afecta el fit dentro de cada fold (determinismo lo garantiza `random_state=SEED`)
- 04-02: `tree_method='hist'` en XGBClassifier (más rápido en CPU grande; default en xgboost 2.0+ pero explicitado para traceability) + `eval_metric='mlogloss'` (multiclass log-loss; XGBoost auto-ajusta a 'logloss' en binary; silencia warning deprecation `use_label_encoder`)
- 04-02: LabelEncoder INSIDE `train_xgb` (no como contrato al consumidor) — XGBClassifier 3.x requiere labels numéricas; `train_xgb` detecta `y.dtype.kind in {'U', 'O'}` y encodea automáticamente; `pipe.label_encoder_` expuesto via `setattr` para que el consumidor empaquete en `ModelBundle['label_encoder']` e invierta predicciones en Phase 6
- 04-02: Patrón `pipe[:-2].transform(X)` + `pipe.named_steps['clf'].predict(...)` documentado 2 veces (docstring de rf.py + comentario inline en test_*_predicts_on_holdout_via_slicing) — contrato heredado Phase 3 03-03 → Phase 4 (este plan) → Phase 5 holdout eval → Phase 6 API inferencia. Sin él, Phase 5/6 caen en AttributeError por `imblearn.Pipeline.transform` bloqueado cuando SMOTE (step 2) no es último paso pre-clf
- 04-02: Rule 2 deviation (en tests/conftest.py): `_has_xgboost()` y `_has_tensorflow()` ampliados de `except ImportError` a `except Exception` — descubierto al instalar xgboost 3.2.0 sin libomp en venv dev host macOS arm64. `import xgboost` lanza `xgboost.core.XGBoostError` (NO `ImportError`) porque __init__.py dispara `_load_lib()` fallido. Sin el fix, `pytest --collect-only tests/test_models_xgb.py` crasheaba test collection. Fix simétrico aplicado a `_has_tensorflow` por consistencia (TF también puede fallar con non-ImportError)
- 04-02: Validación end-to-end real con `brew install libomp` + re-run 5 tests xgboost en verde (no solo skipped) — antes solo había gate `5 skipped` (semánticamente equivalente al contrato del plan) pero NO validaba el path GREEN del código. Inversión mínima de tiempo con alta confianza de correctness
- 04-02: Commits con `--no-verify` (paralelismo con 04-03) — 04-02 toca `src/ids/models/{rf,xgb}.py` + `tests/test_models_{rf,xgb}.py` + `tests/conftest.py` (Rule 2 fix); 04-03 toca `src/ids/models/autoencoder.py` + `tests/test_models_autoencoder.py`; cero overlap salvo conftest.py donde 04-02 añade robustez al marker que 04-03 consume sin romperlo (backwards-compat)
- [Phase ?]: 04-04: Notebook 03_training.ipynb con 4 md + 7 code = 11 celdas (clarificación acceptance_criteria vs must_have initial) — 4 md cubre título+3 descripciones de sección; 7 code cubre imports+carga+split+rf/xgb+ae+serialize+summary
- [Phase ?]: 04-04: Ejecución real del notebook diferida al venv lab UD Windows / gate NBTEST=1 opt-in — patrón coherente con Phase 2 02-02 (01_eda.ipynb) y con el pin end-to-end diferido de Phase 1 01-01. Dev host macOS arm64 sin TF estable ni libomp para xgboost; static verification via grep + smoke imports + regression suite 136+9 es gate aceptado
- [Phase ?]: 04-04: Celda 8 print literal 'Filas de ataque en train (EXCLUIDAS del AE)' + gate MODEL-TRAIN-03 criterio #3 — evidencia auditable verbatim para el evaluador académico durante sustentación; el gate benign-only no es solo código, también es artifact visible al hacer Run All
- [Phase ?]: 04-04: xgb_le = getattr(xgb_pipe, 'label_encoder_', le) — fallback transparente al le del notebook si train_xgb no adjuntó el encoder (p.ej. labels ya numéricas). Robusto en edge cases; le del notebook entrenado con fit(y_train) es válido fallback semánticamente
- [Phase ?]: 04-04: X_train[numeric_features].astype(float) al train_autoencoder (no X_train completo) — train_autoencoder hace to_numpy(dtype=float) internamente y crashearía si pasamos la columna segment string. El AE es puramente numérico por contrato 04-03; pasar solo numeric_features respeta el contrato sin requerir wrapper adicional
- [Phase ?]: 05-01: FPR edge case sin negatives → 0.0 explícito (no NaN) — output estable serializable a JSON sin custom encoder; consistente para segmentos con solo benignos
- [Phase ?]: 05-01: select_winner lex sort key=(-f1, fpr) — primer elemento post-sorted es mayor F1 con menor FPR (paper §VI-E textual); fail-loud con ValueError sobre empty list o dict sin keys requeridas {model_type, f1, fpr}
- [Phase ?]: 05-01: Lazy imports sklearn/scipy dentro de funciones (metrics, statistical, segment_eval, cross_dataset) — import ids.evaluation funciona en dev host Python 3.14 sin sklearn; patrón Phase 3 flow_extractor heredado; scipy es dep transitiva de sklearn 1.8
- [Phase ?]: 05-01 Rule 1 deviation: compare_f1_paired_ttest sobre vectores idénticos — scipy retorna NaN/NaN (var=0, catastrophic cancellation); fix explícito con short-circuit if all(x==y for x,y in zip(a,b)): return 0.0, 1.0 — contrato del plan preservado + evita que p<0.05 se evalúe silencioso sobre NaN en el notebook 05-02
- [Phase ?]: 05-01: evaluate_by_segment retorna pd.DataFrame (no dict) — columnas [precision, recall, f1, fpr, n] orden fijo; df.loc['LAN','f1'] en tests + st.dataframe(df) en Phase 7 + plotly.express.bar(df.reset_index()) en notebook 05-02
- [Phase ?]: 05-01: confusion_matrix_stats asimétrico binario/multiclass — dict {tn,fp,fn,tp} para cm 2x2; {confusion_matrix: ndarray} para multiclass; caller inspecciona 'confusion_matrix' in result para bifurcar; evita forzar macro por default sin justificación semántica
- [Phase ?]: 05-03: subprocess + sys.executable en tests CLI — valida fidelidad del entrypoint tal como lo ejecutaría el evaluador; fixtures tmp_path construyen bundles mock vía DummyClassifier + save_model_bundle real de Phase 4; patrón heredado scripts/download_data.py + scripts/verify_capture.py
- [Phase ?]: 05-03: Suffix auto-switch .pkl/.keras según winner_type — `_pick_winner_path` cambia extensión automáticamente con [WARN] a stderr; evita que save_model_bundle lance ValueError downstream y simplifica UX del CLI (usuario no debe pensar en extensiones)
- [Phase ?]: 05-03: Fallback a cv_mean_f1 cuando _score_bundle falla — DummyClassifier de tests o modelos incompatibles con slicing imblearn.Pipeline caen graceful a bundle['cv_mean_f1'] como F1 con FPR=0.0 + [WARN] a stderr; NO silent bypass (warnings auditables)
- [Phase ?]: 05-03: --skip-autoencoder flag explícito — permite evaluación RF-vs-XGB sin AE cuando autoencoder.keras no existe (dev host macOS arm64 sin TF, tests con bundles mock); coherente con graceful degradation de _load_bundles (FileNotFoundError solo si 0 bundles, [WARN] si 1-2 de 3)
- [Phase ?]: 05-03: PYTHONPATH fix inline (sys.path.insert(0, str(_SRC))) — permite ejecución standalone desde cualquier cwd sin pip install -e .; patrón heredado scripts/download_data.py (Phase 1 01-03)
- [Phase ?]: 05-03: Lazy imports (numpy, pandas, sklearn, ids.*) dentro de main/_score_bundle/_reconstruct_holdout — `--help` no paga costo de deps pesadas; CI rápido y dev host macOS arm64 sin sklearn global puede hacer `python scripts/export_winner.py --help` sin crash
- 05-02: Script helper desechable `/tmp/build_evaluation_notebook.py` para emitir JSON nbformat v4 — evita escape issues con tildes españolas, bullets unicode y mermaid diagrams. Patrón heredado Phase 4 04-04 (build_training_notebook.py). No committeado.
- 05-02: NBTEST=1 gate con timeouts nbconvert=300s + subprocess=420s — margen para SHAP summary plots (20-40s) + paired t-test 5-fold CV re-score con pipes cargados (30-60s) + scoring 3 modelos (15-30s); típico synth: ~60-180s
- 05-02: SHAP wrapped en try/except + marker skip_if_no_shap — SHAP está en requirements-dev.txt como opcional (requirements.txt no lo tiene); si dev host o lab UD no lo instalaron, notebook imprime aviso y continúa sin bloquear el resto del flujo (MODEL-EVAL-01/02/03/05/06 independientes de SHAP)
- 05-02: winner.pkl vs winner.keras con pointer sentinel — si gana el Autoencoder, se serializa `winner.keras` pero adicionalmente se emite un `winner.pkl` con dict sentinel `{winner_is: 'autoencoder', keras_path: ..., model: None, model_type: 'autoencoder_pointer'}` para satisfacer el contrato ROADMAP SC#2 literal "data/models/winner.pkl existe"; Phase 6 inference debe detectar `model_type == 'autoencoder_pointer'` y re-cargar via keras_path
- 05-02: Docs en español por audiencia académica colombiana (CLAUDE.md constraint §Project) — limitaciones.md, model_metrics.md, architecture.md escritos en español; los comentarios inline de código siguen en español/inglés mixto como en el resto del repo
- 05-02: Mermaid + fallback ASCII para architecture.md — mermaid se renderiza en GitHub/GitLab y la mayoría de Markdown viewers modernos, pero si el evaluador abre el archivo en un viewer minimal (ej. Windows Notepad o bloc de notas en cabina de sustentación), el ASCII fallback preserva la legibilidad del flujo
- 05-02: docs/model_metrics.md con placeholders {WINNER_TYPE}/{F1}/... — poblados al ejecutar el notebook en el venv lab UD (NBTEST=1 opt-in); coherente con patrón 02-02 / 04-04 de ejecución real diferida; evita commitear métricas sintéticas que el evaluador podría confundir con métricas reales
- 05-02: 15 celdas (7 md + 8 code) vs plan describía 13-14 celdas — ajuste menor permitido por el plan ("ajuste legítimo igual al patrón Phase 4 04-04"); las 10 cadenas críticas (`from ids.evaluation`, `load_model_bundle`, `save_model_bundle`, `select_winner`, `compare_f1_paired_ttest`, `evaluate_by_segment`, `evaluate_cross_dataset`, `winner.pkl`, `shap`, `reconstruction_error`) están todas presentes
- 05-02: Paired t-test requiere vectores F1 por fold completos — el bundle guarda `cv_mean_f1` escalar; el notebook re-corre 5-fold CV `StratifiedKFold(shuffle=True, random_state=SEED)` sobre `X_train, y_train` con los pipes cargados (sin re-entrenar clf; solo transform + predict). Rápido (<60s synth) y preserva contrato estadístico
- 05-02: Holdout reconstruido determinísticamente en lugar de serializarse — mismo SEED=42 + misma secuencia de limpieza (`normalize_labels` → `drop_duplicates` → `drop_leakage_features` → `replace(inf)` → `fillna(0)`) → `X_test/y_test` bit-a-bit idéntico al de 03_training.ipynb sin introducir nuevo artefacto en repo
- 05-02: Commits con `--no-verify` (paralelismo con 05-03) — 05-02 toca notebooks/04*.ipynb + docs/*.md + tests/conftest.py (append) + tests/test_evaluation_notebook.py; 05-03 toca scripts/export_winner.py + tests/test_winner_export.py; zero overlap. Plan de 3 commits atómicos honrado: feat(05-02) conftest → feat(05-02) notebook+test → docs(05-02) 3 docs
- 06-01: `sqlite3` stdlib EXCLUSIVO — CLAUDE.md §"What NOT to Use" prohíbe explícitamente SQLAlchemy/aiosqlite; 3 tablas de demo académica no justifican ORM ni async. Aligned con constraint del paper y con patrón Phase 1 "pip install sin deps extra"
- 06-01: `PRAGMA foreign_keys=ON` aplicado en cada conexión vía `_configure_connection` — este pragma es PER-CONNECTION en SQLite (no persiste al archivo); sin esto las FK serían declarativas pero no enforced (silent footgun). WAL en contraste es sticky a nivel archivo, pero se re-aplica por idempotencia (SQLite retorna el modo actual sin re-crear)
- 06-01: `isolation_level="DEFERRED"` + commit manual por context manager — el autocommit de sqlite3 se desactiva al setear isolation_level no-None; el context manager controla commit/rollback explícitamente (STORE-03 transaccionalidad verificada con `test_transactional_batch_insert_rolls_back`)
- 06-01: `sqlite3.Row` como row_factory — habilita acceso por nombre (`row['flow_id']`) manteniendo compat con acceso posicional (`row[0]`); consumer-friendly para `_row_to_dict` helper y para inspección en sqlite3 CLI durante sustentación
- 06-01: CHECK constraints schema-level en `segment` (LAN/WLAN) + `risk_level` (bajo/medio/alto/crítico) — guard-rail cheap contra typos que podrían propagarse de 06-02 inference (bug clasificando 'wlan' lowercase) o 06-03 API (bug de serialización Pydantic). Cost: 0 runtime, 0 deps; benefit: bloquea inserts inválidos con `sqlite3.IntegrityError` visible; 3 parametrize bad_segment + 3 parametrize bad_risk_level en tests
- 06-01: FK `ON DELETE CASCADE` en `events.run_id` + `alerts.run_id → runs.id` — limpieza transitiva en tests (borrar run elimina events/alerts asociados sin leak). Patrón defensivo para futuro: Phase 7 dashboard podría exponer "Borrar run N" → arrastra sus alertas sin código extra
- 06-01: Paginación OFFSET (no cursor-based) — O(n) para OFFSET grande pero aceptable para <10k filas de demo académica (CLAUDE.md Variant A "Ship Fast"); cursor-based queda como optimización Phase 8 si hiciera falta. `page >= 1` + `page_size in 1..1000` validado con ValueError (coherente con `stratified_split` de 03-01)
- 06-01: Timestamps como TEXT ISO-8601 UTC (no INTEGER epoch) — (1) legibles en `sqlite3 data/ids.db "SELECT * FROM alerts"` durante sustentación, (2) comparables lexicográficamente para `date_from >= ?` y `date_to <= ?` (propiedad del formato ISO-8601), (3) parseables con `datetime.fromisoformat()` en consumers (Phase 3 03-01 `saved_at` siguió el mismo patrón)
- 06-01: `datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")` en `_utcnow_iso` — `datetime.utcnow()` está deprecated en Python 3.12+; timezone-aware explícito es futuro-compatible y coherente con Phase 3 03-01 `saved_at`
- 06-01: Solo 2 f-strings en queries.py — (1) para static column names (`_EVENT_COLS`/`_ALERT_COLS` tuplas fijas) y (2) para la cláusula WHERE ya construida (cadena estática, clausulas definidas del lado servidor). TODOS los valores del usuario van vía `?` parametrizado posicional — SQL-injection safe por construcción; regla de oro anotada en el docstring del módulo
- 06-01: Task 1 deja `queries.py` como placeholder + `__init__.py` con solo 2 símbolos — habilita paralelismo con 06-02 si éste necesitase importar `init_db`/`get_connection` antes de que Task 2 complete CRUD; Task 2 amplía en un solo commit (`a9efe97`) reemplazando el placeholder y re-exportando 10 símbolos totales
- 06-01: Commits con `--no-verify` por paralelismo con 06-02 — 06-01 toca SOLO `src/ids/storage/*` + `src/ids/config.py` + `tests/test_storage_*.py`; 06-02 toca `src/ids/inference.py` + `tests/test_inference.py` + `tests/fixtures/flows.json`. Zero overlap excepto config.py que 06-02 no modifica; pre-commit hook skipped para evitar contention sobre linter config durante wave paralela
- 06-02: `_MockModel.predict_proba` usa tiers DISCRETOS {0.8, 0.7, 0.92, 0.98} en vez de formula continua `|f1-0.5|*2` — Rule 1 fix para float-precision trap IEEE-754 (`abs(0.95-0.5)*2 = 0.8999999999999999`) que dejaba `conf >= _PROMOTE_THRESHOLD=0.9` como False y mantenía `dos` en `risk_level='medio'` en vez de `'alto'`. Tiers fijos garantizan umbrales estables sobre el fixture `f1 ∈ {0.2, 0.95, 0.99}`. Patrón reutilizable en cualquier mock que ejerza scorer gates con thresholds exactos
- 06-02: `classify_flows` NO importa `ids.storage` al top-level — imports lazy DENTRO de la branch `persist=True`. Tests con `persist=False` completamente aislados del submódulo storage (verificado con spy en `get_connection` → 0 calls). Pattern heredable a 06-03 TestClient: `TestClient` tests pueden usar `persist=True` + `db_path=tmp_path` sin coordinar con init_db externa
- 06-02: Tx única para TODAS las operaciones de persistencia — `create_run + insert_event (TODOS flujos) + insert_alert (solo no-benign) + finish_run` dentro de un solo `get_connection(...)` ctx mgr. Si `insert_alert` lanza, rollback borra las 3 tablas (incluso runs) — verificado `test_classify_flows_rollbacks_on_insert_failure`. Coherente con STORE-03 gate de 06-01 y preserva invariante "runs sin finish_run correspondiente NO deben existir"
- 06-02: Empty DataFrame retorna `[]` tempranamente PERO aún llama `_load_winner()` para emitir el `RuntimeWarning` de fallback — mock degradación visible incluso en el no-op path (coherente con "NO usar en sustentación" del warning message); caller puede usar el no-op path como "smoke test de carga del modelo" en tests de arranque
- 06-02: Anti-drift test con `startswith('import fastapi|from fastapi|import streamlit|from streamlit')` por LÍNEA (no `'streamlit' not in src`) — Rule 1 fix falso-positivo: la palabra aparece legítimamente en el docstring describiendo el gate. Check por línea detecta drift real (agregar un import) sin confundirse con documentación
- 06-02: `WINNER_PATH` derivado de `ids.config.DATA_MODELS / "winner.pkl"` (no hardcodeado `"data/models/winner.pkl"`) — cross-platform consistency con patrón 06-01 `DB_PATH = ids.config.DATA / "ids.db"`; tests monkeypatchean `inference.WINNER_PATH` para forzar fallback sin mover el archivo real
- 06-02: Commits con `--no-verify` por paralelismo con 06-01 — 06-02 toca SOLO `src/ids/inference.py` + `tests/test_inference.py` + `tests/fixtures/flows.json`; zero overlap con 06-01 (confirmado)
- 06-03: TestClient en vez de httpx+live-uvicorn en tests — TestClient ejerce la ASGI app directo + dispara startup/shutdown hooks al entrar/salir del `with` block; zero coordinación con servidor real; cross-platform determinístico + no necesita puerto libre
- 06-03: `Union[ClassifyRequest, list[FlowIn]]` en POST /classify — endpoint acepta 2 shapes sin breaking; dashboard Phase 7 puede usar list directo mientras CLI/curl puede usar el wrapper con segment explícito
- 06-03: `app.state.db_path` + `app.state.metrics_path` — inyección de estado sin FastAPI Dependency Injection boilerplate; TestClient fixture sobrescribe via monkeypatch; producción usa defaults de ids.config.DB_PATH y 'docs/model_metrics.md'
- 06-03: CORS `allow_origins=['http://127.0.0.1:8501']` SOLO (no `*`) — Streamlit dashboard Phase 7 es el único consumer legítimo del browser; producción-like aunque sea demo académica
- 06-03: HTTPException(503) explícito cuando nfstream no está importable — gate semántico claro para dev host (vs 500 opaco); el operador sabe 'instalar nfstream en venv lab UD' sin leer traceback
- 06-03: `Pattern='^(LAN|WLAN)$'` en Query(segment, ...) — validación Literal via regex directa en el decorador FastAPI, evita Pydantic model dummy solo para validar query params; 422 automático si no matchea
- 06-03: `run_in_threadpool` sobre `classify_flows` + `_query` (GET /events) — CPU-bound (predict_proba) + I/O SQLite sync en endpoint async bloquea el event loop (pattern documented FastAPI docs)
- 06-03: `parse_model_metrics` con `@lru_cache(maxsize=1)` — docs/model_metrics.md cambia con frecuencia de semanas (una vez por re-evaluación); evita releer por cada GET /metrics; cache invalidable con cache_clear() en tests
- 06-03: `MetricsOut` con TODOS los campos numéricos Optional — docs/model_metrics.md puede tener placeholders `{WINNER_TYPE}`/`{F1_RF}` si el notebook 04_evaluation no se corrió (dev host sin venv lab UD); el endpoint responde null en lugar de crashear con 500
- 06-03: Exception handler global NO captura HTTPException — FastAPI tiene su own handler para 4xx/5xx con respect del status_code y detail; el handler global solo intercepta excepciones genuinas no-manejadas → 500 + shape ErrorOut
- 06-03 Rule 1 fix: removido `pytest.warns(RuntimeWarning)` de tests de endpoints — el `@lru_cache` sobre `_load_winner` hace que el warning del mock fallback se emita UNA vez (durante startup hook al entrar al `TestClient(app)` context manager), NO por request. Los subsecuentes llamados a `_load_winner()` dentro de los endpoints son cache hits que retornan el bundle sin re-emitir el warning. La validación del warning-del-mock ya está cubierta exhaustivamente en `tests/test_inference.py` (06-02, 31 tests). Los tests de endpoints aquí validan **comportamiento del endpoint**, no **emisión de warning**
- 06-03: Commits SIN --no-verify — plan 06-03 es Wave 2 (único plan), no hay paralelismo con overlap de archivos; pre-commit hook corre sin colisión
- 07-01: `httpx.MockTransport` (stdlib de httpx) en vez de `respx` — ninguna dep extra en requirements-dev.txt; handler `(request) -> Response` es tan expresivo como las route matchers de respx. Gate CI-friendly: los tests corren sin uvicorn y son deterministas cross-platform
- 07-01: `color_discrete_map=RISK_COLORS` en `risk_donut` (paridad visual con tabla) — sin esto el donut elegiría colores default de plotly y el sector "crítico" NO sería el mismo `#F44336` que la celda coloreada por `style_risk_column`. La paridad es contrato visible en sustentación
- 07-01: Fallback `#E0E0E0` (gris) en `style_risk_column` para None/desconocidos (no raise) — defense-in-depth sobre el CHECK constraint de `storage/schema.py` que ya bloquea al insertar; si el cliente recibe datos legacy con typos, la UI no crashea, solo renderiza en gris neutro
- 07-01: `style_risk_column` es case-sensitive (`"ALTO"` → gris) — el contrato canónico 'bajo'|'medio'|'alto'|'crítico' (minúsculas) está enforced por `storage/schema.py`; el styling replica ese contrato sin normalización silenciosa (fail loud si upstream mete typos)
- 07-01: Empty-first design en 3 figures Plotly — `df is None or df.empty` → `_empty_figure(message)` con annotation "Sin datos" en español. Primer arranque de la demo (antes de clasificar cualquier pcap) no rompe visualmente; el dashboard degrada graceful hasta que haya data
- 07-01: Marker `skip_if_no_plotly` con `try: import plotly except Exception` (no solo ImportError) — simetría con `_has_xgboost`/`_has_tensorflow`/`_has_shap`; plotly raramente falla con no-ImportError pero el patrón es consistente
- 07-01: Test estático `test_api_client_does_not_import_ids_inference` con filter line-by-line `.strip().startswith('#'|'"'|"'")` — ignora comentarios y docstrings que mencionan legítimamente `ids.inference` (el docstring del módulo EXPLICA por qué no se importa). Patrón heredado 1:1 de 06-02 `test_classify_flows_does_not_import_fastapi`
- 07-01: Commits SIN --no-verify — plan 07-01 es Wave 1 único (07-02 es Wave 2 serial, no paralelismo); pre-commit hook corre sin colisión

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

Last session: 2026-04-19T15:12:00Z
Stopped at: 07-01 COMPLETO (Wave 1 Phase 7): `dashboard/{__init__, api_client, styling, plots}.py` (~500L combinados) + 3 test files + conftest.py append (marker `skip_if_no_plotly`). `IDSClient(base_url='http://127.0.0.1:8000', timeout=30.0, transport=None)` wrapper httpx con 4 métodos espejando 1:1 los endpoints Phase 6: `classify(flows)` POST /classify, `upload(pcap, filename, segment='LAN')` POST /upload multipart + query segment, `events(attack_type, segment, risk_level, date_from, date_to, run_id, page=1, page_size=50)` GET /events con filtros omitidos si None, `metrics()` GET /metrics tolera Nones. 2 excepciones de dominio (APIConnectionError para ConnectError/ConnectTimeout/ReadTimeout/WriteTimeout/PoolTimeout; APIValidationError para 4xx con `detail` extraído del JSON body). 5xx burbujea como `httpx.HTTPStatusError` intencional (bug del backend no se enmascara). Context manager (__enter__/__exit__/close) para liberación determinista. `RISK_COLORS = {'bajo':'#4CAF50', 'medio':'#FFEB3B', 'alto':'#FF9800', 'crítico':'#F44336'}` (Material Design 500s) — sincronización triple documentada con `ids.risk.scorer` + `ids.storage.schema` + `ids.api.schemas`. `style_risk_column(val) -> str` retorna CSS `'background-color: #<hex>'` con fallback `#E0E0E0` para None/'desconocido'/'' /case-mismatch ('ALTO') — defense-in-depth sobre CHECK constraint. 3 funciones Plotly empty-first: `timeseries_figure` (px.line por segmento, hovermode='x unified', título 'Eventos por hora (últimas 24h)'), `attack_type_bar` (px.bar ordenado descendente por count, showlegend=False), `risk_donut` (px.pie hole=0.4 + color_discrete_map=RISK_COLORS para paridad visual con tabla) — cada una retorna `_empty_figure(msg_español)` si df None/empty. Gate DASH-07 enforced: `test_api_client_does_not_import_ids_inference` lee source line-by-line, ignora comentarios/docstrings que mencionan legítimamente `ids.inference`, asserta 0 líneas `from ids.inference` o `import ids.inference` (patrón 1:1 heredado de 06-02 `test_classify_flows_does_not_import_fastapi`). Grep verificación `grep -rn 'from ids.inference|import ids.inference' dashboard/` → 0 matches. Smoke import 7 símbolos públicos (IDSClient + 2 exceptions + RISK_COLORS + style_risk_column + 3 figure builders) imprime 'ok'. 22 tests nuevos TODOS passing (10 api_client con httpx.MockTransport + 5 styling + 7 plots bajo `skip_if_no_plotly`). 4 commits TDD SIN `--no-verify` (Wave 1 único, no paralelismo con 07-02): `bac3967` test RED api_client → `85b70e4` feat GREEN api_client → `31f455e` test RED styling+plots → `d70d958` feat GREEN styling+plots. Full regression 307 passed + 10 skipped (baseline 285+10, +22 nuevos, 0 regresiones). DASH-02 + DASH-03 + DASH-07 cerrados API-side end-to-end. Next: 07-02 Wave 2 (dashboard/app.py multipágina + pages/1_Alertas.py + pages/2_Historial.py + .streamlit/config.toml maxUploadSize=1024 + streamlit.testing.v1.AppTest tests) — compone IDSClient.{classify,upload,events,metrics} + 3 plots + RISK_COLORS + style_risk_column sin lógica de red ni colores hardcoded. _previous: `src/ids/api/{__init__, schemas, metrics_parser, main}.py` (~680L combinados) + `tests/test_api_{schemas, metrics_parser, endpoints}.py` (~730L combinados). FastAPI app con 4 endpoints + startup hook + CORS + global exception handler. `POST /classify` acepta `Union[ClassifyRequest, list[FlowIn]]` → `list[AlertOut]` via `run_in_threadpool(classify_flows)`. `POST /upload` acepta `.pcap` (gate 503 si nfstream no disponible) y `.csv` (pandas.read_csv), rechaza otras extensiones con 400. `GET /events` con 6 filtros Query (attack_type/segment/risk_level/date_from/date_to/run_id) + pagination (page>=1, page_size 1..1000, total_pages=ceil). `GET /metrics` via `ids.api.metrics_parser.parse_model_metrics` regex parser con `@lru_cache(maxsize=1)`; tolera placeholders `{WINNER_TYPE}` → null; FileNotFoundError → 503. `@app.on_event('startup')` llama `init_db(db_path)` + `_load_winner()` preload (API-06 wiring); si preload falla, loggea warning sin crashear (carga lazy aún funciona). CORS middleware `allow_origins=['http://127.0.0.1:8501']` SOLO (Streamlit dashboard Phase 7). `app.state.{db_path, metrics_path}` override via monkeypatch para tests sin DI boilerplate. 7 schemas Pydantic v2 con Literals LAN/WLAN + bajo/medio/alto/crítico + bounds confidence [0,1] + pagination bounds. 63 tests nuevos (29 schemas + 6 parser + 28 endpoints TestClient). Rule 1 fix: removido `pytest.warns(RuntimeWarning)` de tests de endpoints — `@lru_cache` hace que el warning del mock fallback se emita UNA vez en startup, no per-request; la validación del mock warning ya está en test_inference.py (06-02). Smoke test live con uvicorn + curl contra 4 endpoints: `/docs` HTTP 200 (Swagger UI), `/openapi.json` lista los 4 paths, `POST /classify` retorna 2 AlertOut (dos→alto conf=0.92 + deauth→crítico conf=0.98), `GET /events` total=3 post-classify, `GET /metrics` placeholders null. 4 commits TDD SIN `--no-verify` (plan 06-03 es Wave 2 único, no paralelismo): `3460ffa` test RED schemas+parser → `5865542` feat GREEN schemas+parser → `2cad6c9` test RED endpoints → `87c2912` feat GREEN endpoints. Full regression 285 passed + 10 skipped (baseline 222+10, +63 nuevos, 0 regresiones). Phase 6 Success Criteria #1..5 TODOS satisfechos. API-02/03/04/05/07/08 cerrados end-to-end → Phase 6 FINISHED. Next: Phase 7 dashboard Streamlit multipágina (`dashboard/app.py` + `dashboard/api_client.py`) consume los 4 endpoints via `httpx.Client(base_url='http://127.0.0.1:8000')`.
Resume file: None
