---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: Phase 03 Complete (code-side 3/3; notebook + .pkl diferidos al lab UD)
stopped_at: "Phase 03 cerrada code-side con 03-03 e2e integration. tests/test_pipeline_e2e.py (155L, 2 tests) compone ids.preprocess (03-01) + ids.features.add_segment (03-02) en el flujo completo: add_segment → stratified_split → build_preprocess_pipeline → fit_resample (SMOTE) → save_pipeline → load_pipeline → pipe[:-1].transform(X_test). Asserts: SMOTE balancea train 320/320, test set intacto (100 rows), bundle joblib round-trip con 4 keys + feature_names order preservado. 121 passed + 3 skipped (cero regresión Phase 1+2 ni 03-01/03-02). 1 commit GREEN `9b4c1bd`. Rule 1 deviation crítica: `pipe.transform(X_test)` lanza AttributeError en imblearn.Pipeline con SMOTE final-step → patrón canónico es `pipe[:-1].transform(X_test)` (slice excluye resampler); documentado inline y heredable a Phase 4 training (RF/XGB/AE scoring) + Phase 6 inference API (/classify endpoint). Notebook 02_preparation.ipynb + data/models/preprocess.pkl diferidos al venv Windows lab UD (coherente con gate NBTEST=1 de Phase 2 02-02). Phase 03 completa; Phase 04 (Modelado) desbloqueada."
last_updated: "2026-04-19T05:41:56Z"
progress:
  total_phases: 8
  completed_phases: 3
  total_plans: 10
  completed_plans: 10
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-18)

**Core value:** El administrador de red sube un archivo .pcap del laboratorio y en pocos segundos ve una lista de alertas clasificadas por tipo de ataque y nivel de riesgo, con métricas del modelo documentadas y reproducibles.
**Current focus:** Phase 04 — modelado RF + XGBoost + Autoencoder (k=5 CV)

## Current Position

Phase: 03 (preparaci-n-de-datos-y-extracci-n-de-features) — COMPLETE (3/3 plans, code-side; notebook + .pkl diferidos al lab UD)
Next Phase: 04 (Modelado — RF + XGBoost + Autoencoder con k=5 CV) — planning pendiente (correr `/gsd:research-phase` sobre threshold autoencoder antes de planificar detalle)

## Performance Metrics

**Velocity:**

- Total plans completed: 10 (01-04 is partial — automated portion only; DATA-02 physical capture deferred-to-user)
- Average duration: ~3.8 min
- Total execution time: ~0.65 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01 | 5/5 | ~18 min | ~3.6 min |
| 02 | 2/2 | ~9 min | ~4.5 min |
| 03 | 3/3 | ~14 min | ~4.7 min |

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

**Recent Trend:**

- Last 5 plans: 02-02 (4 min), 03-01 (6 min), 03-02 (5 min), 03-03 (3 min)
- Trend: on-track (Phase 03 cerrada code-side; gate imblearn.Pipeline + schema CICIDS2017 + composabilidad e2e satisfechos; Rule 1 deviation 03-03 documenta patrón `pipe[:-1].transform(X_test)` heredable a Phase 4/6)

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

Last session: 2026-04-19T05:41:56Z
Stopped at: Phase 03 cerrada code-side (3/3 plans). 03-03 delta: `tests/test_pipeline_e2e.py` (155L, 2 tests) compone `ids.preprocess` (03-01) + `ids.features.add_segment` (03-02) en flujo CRISP-DM Fase 3 completo — add_segment → stratified_split → build_preprocess_pipeline → fit_resample (SMOTE balancea train 320/320) → save_pipeline → load_pipeline → `pipe[:-1].transform(X_test)` (patrón canónico imblearn para excluir resampler). 121 passed + 3 skipped, cero regresión. Rule 1 deviation: `pipe.transform()` lanza AttributeError cuando SMOTE es último step → slicing `pipe[:-1]` es la forma canónica heredable a Phase 4 y 6. Rule 1 #2: shape `== 4` (3 num + 1 OHE monocategórico LAN), no `== 5`. Commit GREEN `9b4c1bd` (sin --no-verify, single plan Wave 2). MODEL-PREP-03 satisfecho via e2e + schema parity test (03-02).
Resume file: Phase 04 (Modelado — RF + XGBoost + Autoencoder k=5 CV) desbloqueada. Correr `/gsd:research-phase` sobre threshold autoencoder (split benign train/val/test tripartito, criterio percentil 95 vs 99) antes de planificar detalle — research flag pendiente desde Phase 3 cierre. Patrón establecido: `build_preprocess_pipeline` reusable en training notebooks; scoring sobre holdout usa `pipe[:-1].transform(X_test)` (documentado en `tests/test_pipeline_e2e.py` comentario inline). Notebook `02_preparation.ipynb` + `data/models/preprocess.pkl` físico diferidos al lab UD Windows Python 3.11 (mismo patrón Phase 2 02-02 gate NBTEST=1) — thin wrapper sobre APIs ya testeadas.
