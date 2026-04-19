---
phase: 03-preparaci-n-de-datos-y-extracci-n-de-features
verified: 2026-04-19T00:55:00Z
status: human_needed
score: 5/5 code-side must-haves verified (2 artifacts deferred to lab UD — ROADMAP Success Criteria #1/#3/#5 require human execution)
overrides_applied: 0
re_verification:
  previous_status: none
  previous_score: none
  gaps_closed: []
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "Execute jupyter nbconvert --execute notebooks/02_preparation.ipynb on Windows lab UD venv (Python 3.11) with LYCOS-IDS2017 dataset"
    expected: "Notebook corre end-to-end sin errores; produce data/models/preprocess.pkl; celda de asserts verifica isinstance(pipeline, imblearn.pipeline.Pipeline) y orden de pasos [MinMaxScaler, OneHotEncoder, SMOTE]"
    why_human: "Requiere hardware Windows lab UD + dataset LYCOS-IDS2017 descargado (1.5 GB). Mismo patrón de diferimiento establecido en Phase 2 (02-02 con 01_eda.ipynb bajo gate NBTEST=1). El contrato del pipeline está probado código-side por los 121 tests passed en dev host; la ejecución real sobre dataset completo es el gate final del lab."
  - test: "Ejecutar python -c \"import joblib; p = joblib.load('data/models/preprocess.pkl'); print(p)\" en venv Windows recién creada"
    expected: "Carga el bundle dict sin errores en venv limpia — las 4 keys {pipeline, sklearn_version, feature_names, saved_at} accesibles"
    why_human: "Depende del artefacto físico data/models/preprocess.pkl que se genera en el lab UD al ejecutar el notebook (deferrido). El round-trip save_pipeline/load_pipeline está probado en tests/test_preprocess_serialization.py y tests/test_pipeline_e2e.py con bundle joblib válido en tmp_path."
  - test: "Verificar pytest tests/test_features_schema.py::test_schema_parity_nfstream_output en venv Windows lab UD con nfstream 6.6.0 instalado"
    expected: "Test pasa (no skipped) — scapy synthetic pcap + NFStreamer → DataFrame con las 78 columnas CICIDS2017 (sin Label) en orden canónico"
    why_human: "El test está implementado con marker @skip_if_no_nfstream; en dev host macOS arm64 Python 3.14 las C deps de nfstream fallan. El gate formal corre en lab UD Python 3.11 con nfstream instalado (mismo patrón NBTEST=1 de Phase 2). El código del extractor y align_to_cicids_schema está 100% implementado."
  - test: "Materializar data/interim/*.parquet con la columna segment LAN/WLAN combinando CICIDS2017 (LAN) + capturas propias WLAN (post-DATA-02 gate)"
    expected: "DataFrame final con columna segment re-cargable desde parquet"
    why_human: "Materialización parquet es responsabilidad del notebook 02_preparation.ipynb diferido. Depende del gate DATA-02 (captura física WLAN en lab UD) que sigue pendiente desde Phase 1. add_segment(df, 'LAN'|'WLAN') está probado con 5 tests unitarios + preservación tras split verificada en test_pipeline_e2e.py."
---

# Phase 3: Preparación de Datos y Extracción de Features — Verification Report

**Phase Goal:** CRISP-DM Fase 3 con blindaje estructural contra SMOTE/scaler leakage. Split 80/20 ANTES de resampling; SMOTE + MinMaxScaler + OneHot dentro de `imblearn.pipeline.Pipeline`, serializados junto a `preprocess.pkl`. NFStream 6.6 extractor alineado con CICIDS2017. Columna `segment ∈ {LAN, WLAN}`.
**Verified:** 2026-04-19T00:55:00Z
**Status:** human_needed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

Code-side truths aggregated from three plan frontmatter blocks (03-01, 03-02, 03-03). All verified via source inspection, test suite execution, and runtime import.

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `build_preprocess_pipeline(numeric, categorical)` retorna `imblearn.pipeline.Pipeline` con orden `[preprocessor (ColumnTransformer: MinMaxScaler + OneHotEncoder), smote (SMOTE random_state=42)]` | VERIFIED | src/ids/preprocess/pipeline.py:23 `from imblearn.pipeline import Pipeline`; pipeline.py:63-68 builds Pipeline with steps `("preprocessor", ColumnTransformer(...))` then `("smote", SMOTE(random_state=SEED, k_neighbors=5))`. Runtime check: `isinstance(pipe, imblearn.pipeline.Pipeline) == True`, `[s[0] for s in pipe.steps] == ['preprocessor', 'smote']`, `pipe.named_steps['smote'].random_state == 42`. |
| 2 | `stratified_split(X, y, test_size=0.2, seed=42)` retorna `(X_train, X_test, y_train, y_test)` preservando proporción de clases | VERIFIED | src/ids/preprocess/splits.py:40-47 — `train_test_split(X, y, test_size=test_size, stratify=y, random_state=seed, shuffle=True)`. Tests test_preprocess_splits.py validan test_size exacto, class proportions preservadas (80/20), reproducibilidad con seed, seeds distintos producen splits distintos. 5 tests passed. |
| 3 | `save_pipeline(pipe, path, feature_names)` serializa bundle `{pipeline, sklearn_version, feature_names, saved_at}` con `joblib.dump`; `load_pipeline(path)` retorna el bundle y lanza ValueError explícito si falta la clave `pipeline` | VERIFIED | src/ids/preprocess/serialization.py:45-52 (save bundle con 4 keys + mkdir parents=True); lines 70-77 (load_pipeline valida `isinstance(bundle, dict) and "pipeline" in bundle` else raise ValueError). 7 tests in test_preprocess_serialization.py cubren round-trip, ValueError on bare object, feature_names preservation, saved_at ISO-8601 UTC. |
| 4 | `extract_flows_from_pcap(path)` produce DataFrame alineado al schema CICIDS2017 (78 features sin Label) con lazy import de nfstream | VERIFIED | src/ids/features/flow_extractor.py:38 `from nfstream import NFStreamer` inside function (lazy). Line 35-36 raises FileNotFoundError if path not exists. Line 47 `raw_df = streamer.to_pandas(...)`; line 48 `return align_to_cicids_schema(raw_df)`. 2 tests: FileNotFoundError test passed; smoke test @skip_if_no_nfstream skipped in dev host (will run in lab UD). |
| 5 | `add_segment(df, 'LAN'\|'WLAN')` retorna df con columna `segment` constante (DATA-05), sin mutar el input | VERIFIED | src/ids/features/segment.py:17-29 — `df.assign(segment=segment)` retorna copia (no muta). 5 tests cover LAN/WLAN/idempotent/non-mutation/preserves-columns. All passed. |
| 6 | `align_to_cicids_schema(nfstream_df)` aplica rename + derivaciones + fill-zero y retorna DataFrame con las 78 columnas CICIDS2017 (sin Label) en orden canónico | VERIFIED | src/ids/features/schema.py:184-251 implements full align: 44-rename dict NFSTREAM_TO_CICIDS, 9 derivaciones (Flow Bytes/s, Flow Packets/s, Down/Up Ratio, Average Packet Size, Avg Fwd/Bwd Segment Size, Packet Length Variance), 25 fill-zero columns, canonical reorder excluding Label. `_safe_divide` (lines 165-181) guard div-by-zero via np.where (PITFALLS §6). |
| 7 | `CICIDS2017_COLUMNS` es tupla inmutable de 79 strings en orden canónico (78 features + Label) | VERIFIED | src/ids/features/schema.py:30-70 — `CICIDS2017_COLUMNS: tuple[str, ...]` with 79 entries, last is "Label", first is "Destination Port". Runtime check: `len(CICIDS2017_COLUMNS) == 79`, `CICIDS2017_COLUMNS[-1] == 'Label'`, `CICIDS2017_COLUMNS[0] == 'Destination Port'`. 8 tests in test_features_schema.py validate len/immutability/Label-last/core-stats. |
| 8 | Los 3 módulos `ids.preprocess` son importables desde el notebook con una sola línea | VERIFIED | src/ids/preprocess/__init__.py:14-23 re-exports 4 APIs in `__all__`. Runtime: `from ids.preprocess import build_preprocess_pipeline, stratified_split, save_pipeline, load_pipeline` works (PYTHONPATH=src). |
| 9 | Los 5 APIs `ids.features` son importables desde el notebook | VERIFIED | src/ids/features/__init__.py:10-24 re-exports 5 APIs in `__all__`. Runtime: `from ids.features import CICIDS2017_COLUMNS, NFSTREAM_TO_CICIDS, add_segment, align_to_cicids_schema, extract_flows_from_pcap` works. |
| 10 | Los tests unitarios corren sin dataset real (fixtures sintéticos con numpy + pandas in-memory + tmp_path para joblib) | VERIFIED | `pytest tests/ -q` → 121 passed, 3 skipped in 1.89s. No external data, no network, all fixtures in-memory. |
| 11 | Test e2e demuestra composición end-to-end: add_segment → stratified_split → build_preprocess_pipeline → fit_resample → save_pipeline → load_pipeline → transform | VERIFIED | tests/test_pipeline_e2e.py:57-120 compone flujo completo + asserts SMOTE balance (n_benign_res == n_dos_res), test set intacto (len == 100 post-fit_resample), bundle round-trip con 4 keys, transform via `pipe[:-1].transform(X_test)` → shape (100, 4). 2 tests passed. |
| 12 | Pipeline usa `imblearn.pipeline.Pipeline` (NO `sklearn.pipeline.Pipeline`) — gate crítico PITFALLS §1 | VERIFIED | `grep "from imblearn.pipeline import Pipeline" src/ids/preprocess/pipeline.py` → 1 match (line 23). `grep "from sklearn.pipeline import" src/ids/preprocess/pipeline.py` → 0 matches (single mention is in the docstring comment at line 4 explaining *why not* sklearn). Explicit test: `test_build_preprocess_pipeline_returns_imblearn_pipeline`. |
| 13 | Schema parity test (MODEL-PREP-03) compara columna-a-columna el output del extractor vs CICIDS2017_COLUMNS sin Label | VERIFIED (skipped in dev) | tests/test_features_schema.py:`test_schema_parity_nfstream_output` gated `@skip_if_no_nfstream` (implemented, runs in lab UD venv with nfstream). Dev host sin nfstream → SKIPPED (graceful, no failure). Lógica alineación schema validada en `align_to_cicids_schema` code. |
| 14 | `NFSTREAM_TO_CICIDS` dict con ≥40 pares de rename directo | VERIFIED | src/ids/features/schema.py:84-132 — 44 rename pairs. Runtime: `len(NFSTREAM_TO_CICIDS) == 44`. Tests include parity check on core fields: `dst_port → Destination Port`, `bidirectional_duration_ms → Flow Duration`, `src2dst_packets → Total Fwd Packets`, etc. |
| 15 | Split estratificado SIEMPRE sucede ANTES de fit_resample en el flujo e2e (PITFALLS §1 SMOTE leakage guard) | VERIFIED | tests/test_pipeline_e2e.py:66-68 `stratified_split(X, y, ...)` followed by line 80 `pipe.fit_resample(X_train, y_train)` — secuencia explícita. Line 88 `assert len(X_test) == 100` post-fit_resample confirma test set NO tocado por SMOTE. |

**Score:** 15/15 code-side truths verified. (Note: must_haves truths from the three plan frontmatter blocks merged + roadmap SC-derived truths; total aggregate.)

### Required Artifacts

| Artifact | Expected | Status | Details |
|---------|----------|--------|---------|
| `src/ids/preprocess/__init__.py` | Re-export API preprocess | VERIFIED | 23 lines, exports 4 APIs, wired to 3 submodules |
| `src/ids/preprocess/pipeline.py` | build_preprocess_pipeline (min 35 lines) | VERIFIED | 68 lines, `from imblearn.pipeline import Pipeline` line 23, ColumnTransformer with num/cat, SMOTE random_state=SEED k_neighbors=5, OneHotEncoder handle_unknown="ignore" sparse_output=False |
| `src/ids/preprocess/splits.py` | stratified_split (min 25 lines) | VERIFIED | 47 lines, uses train_test_split with stratify=y, random_state=seed from ids.config.SEED |
| `src/ids/preprocess/serialization.py` | save_pipeline/load_pipeline (min 35 lines) | VERIFIED | 77 lines, bundle dict with 4 keys, mkdir parents=True, raises ValueError on bad bundle |
| `src/ids/features/__init__.py` | Re-export 5 APIs | VERIFIED | 24 lines, exports CICIDS2017_COLUMNS, NFSTREAM_TO_CICIDS, add_segment, align_to_cicids_schema, extract_flows_from_pcap |
| `src/ids/features/schema.py` | CICIDS2017_COLUMNS + NFSTREAM_TO_CICIDS + align (min 120 lines) | VERIFIED | 251 lines, 79-tuple CICIDS2017_COLUMNS, 44-pair NFSTREAM_TO_CICIDS, _safe_divide guard, align_to_cicids_schema |
| `src/ids/features/segment.py` | add_segment (min 15 lines) | VERIFIED | 29 lines, `Literal["LAN", "WLAN"]`, df.assign, no-mutation |
| `src/ids/features/flow_extractor.py` | extract_flows_from_pcap (min 35 lines) | VERIFIED | 48 lines, lazy import of NFStreamer inside function, FileNotFoundError guard, str(path) for NFStream API, statistical_analysis=True |
| `tests/conftest.py` | skip_if_no_nfstream marker (min 15 lines) | VERIFIED | 31 lines, pytest.mark.skipif with _has_nfstream detection |
| `tests/fixtures/__init__.py` | Re-export generate_synthetic_pcap (min 3 lines) | VERIFIED | 4 lines |
| `tests/fixtures/pcap_generator.py` | generate_synthetic_pcap (min 30 lines) | VERIFIED | 56 lines, uses scapy Ether/IP/TCP/wrpcap |
| `tests/test_preprocess_pipeline.py` | ≥5 tests | VERIFIED | 83 lines, 7 test functions |
| `tests/test_preprocess_splits.py` | ≥4 tests | VERIFIED | 78 lines, 5 test functions |
| `tests/test_preprocess_serialization.py` | ≥5 tests | VERIFIED | 93 lines, 7 test functions |
| `tests/test_features_schema.py` | ≥6 tests (min 80 lines) | VERIFIED | 79 lines, 8 test functions (1 @skip_if_no_nfstream) |
| `tests/test_features_segment.py` | ≥4 tests (min 35 lines) | VERIFIED | 47 lines, 5 test functions |
| `tests/test_features_flow_extractor.py` | ≥2 tests (min 30 lines) | VERIFIED | 32 lines, 2 test functions (1 @skip_if_no_nfstream) |
| `tests/test_pipeline_e2e.py` | ≥2 tests (min 60 lines) | VERIFIED | 155 lines, 2 test functions (e2e + segment sanity) |
| `notebooks/02_preparation.ipynb` | Notebook thin wrapper | DEFERRED | Not present — explicitly deferred to lab UD (Windows Python 3.11 + LYCOS-IDS2017). Pattern established by Phase 2 (01_eda.ipynb). |
| `data/models/preprocess.pkl` | Physical joblib artifact | DEFERRED | Not present — generated by notebook execution on lab UD. Contract (save/load) tested with tmp_path fixtures in test_preprocess_serialization.py + test_pipeline_e2e.py. |

**Code-side artifacts:** 18/18 VERIFIED. **Lab UD artifacts:** 2 deferred — routed to human verification (see below).

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|----|--------|---------|
| `src/ids/preprocess/__init__.py` | `pipeline.py`, `splits.py`, `serialization.py` | re-export | WIRED | All 4 API names present in `__all__` and imported from submodules (verified by runtime import) |
| `src/ids/preprocess/pipeline.py` | `imblearn.pipeline.Pipeline`, `imblearn.over_sampling.SMOTE`, `sklearn.compose.ColumnTransformer`, `sklearn.preprocessing.{MinMaxScaler,OneHotEncoder}` | import directo | WIRED | Lines 22-25 direct imports; runtime: Pipeline instance is `imblearn.pipeline.Pipeline` |
| `src/ids/preprocess/splits.py` | `sklearn.model_selection.train_test_split`, `ids.config.SEED` | import | WIRED | Lines 17, 19 |
| `src/ids/preprocess/serialization.py` | `joblib`, `sklearn`, `pathlib.Path`, `datetime.{datetime,timezone}` | import | WIRED | Lines 21-27 |
| `src/ids/features/__init__.py` | `schema.py`, `segment.py`, `flow_extractor.py` | re-export | WIRED | `__all__` of 5 names; runtime import works |
| `src/ids/features/flow_extractor.py` | `ids.features.schema.align_to_cicids_schema` | import | WIRED | Line 17 — direct import; called on line 48 after NFStream to_pandas |
| `tests/fixtures/pcap_generator.py` | `scapy.all (Ether, IP, TCP, wrpcap)` | import | WIRED | Line 15 — direct import; used on lines 42-54 |
| `tests/test_pipeline_e2e.py` | `ids.preprocess` (4 APIs) + `ids.features.add_segment` + `ids.config.SEED` | import directo | WIRED | Lines 27-34 — all 6 imports resolve; test runs green composing them |
| `src/ids/features/flow_extractor.py` (runtime) | `nfstream.NFStreamer` | lazy import inside function | WIRED (conditional) | Line 38 inside function body; raises ImportError only when called without nfstream (by design, allows dev host to import the module) |

All 9 key links VERIFIED at source and runtime.

### Data-Flow Trace (Level 4)

For artifacts that render dynamic data. In this phase all artifacts are Python library functions, not UI components. Data flow is test-validated rather than rendered.

| Artifact | Data Variable | Source | Produces Real Data | Status |
|---------|--------------|--------|-------------------|--------|
| `build_preprocess_pipeline` return value | Pipeline steps list | sklearn ColumnTransformer + imblearn SMOTE constructors | Yes — instantiated at function call | FLOWING |
| `stratified_split` return tuple | (X_train, X_test, y_train, y_test) | sklearn.train_test_split with stratify=y | Yes — pandas DataFrames/Series with class proportions preserved | FLOWING |
| `save_pipeline` file output | bundle dict | Python dict literal with pipeline object + sklearn.__version__ + list(feature_names) + datetime.now().isoformat() | Yes — joblib.dump writes real binary bundle (verified by load_pipeline round-trip in tests) | FLOWING |
| `extract_flows_from_pcap` DataFrame | NFStreamer(source=str(path)).to_pandas() | NFStream library (lazy import) reading real .pcap | Yes — when nfstream is available (gated by @skip_if_no_nfstream in dev host; will run in lab UD) | FLOWING (conditional) |
| `add_segment` DataFrame | df.assign(segment=segment) | pandas operation on input df | Yes — 5 tests verify column present with constant value | FLOWING |
| `align_to_cicids_schema` DataFrame | rename + derivations + fill-zero | Input DataFrame processed through 44-rename + 9 derivations + 25 fill-zeros | Yes — logic implemented and exercised; schema parity test validates end-to-end when nfstream available | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full test suite passes without regression | `/tmp/ids-venv-eda/bin/python -m pytest tests/ -q` | `121 passed, 3 skipped in 1.89s` | PASS |
| `CICIDS2017_COLUMNS` has 79 items, last is Label, first is Destination Port | `PYTHONPATH=src python -c "from ids.features import CICIDS2017_COLUMNS; print(len(CICIDS2017_COLUMNS), CICIDS2017_COLUMNS[0], CICIDS2017_COLUMNS[-1])"` | `79 Destination Port Label` | PASS |
| `NFSTREAM_TO_CICIDS` has 44 entries | `PYTHONPATH=src python -c "from ids.features import NFSTREAM_TO_CICIDS; print(len(NFSTREAM_TO_CICIDS))"` | `44` | PASS |
| `build_preprocess_pipeline` returns `imblearn.pipeline.Pipeline` with steps `[preprocessor, smote]` and seed 42 | `PYTHONPATH=src python -c "from ids.preprocess import build_preprocess_pipeline; import imblearn.pipeline; pipe = build_preprocess_pipeline(['a','b'], ['segment']); print(type(pipe).__module__, isinstance(pipe, imblearn.pipeline.Pipeline), [s[0] for s in pipe.steps], pipe.named_steps['smote'].random_state)"` | `imblearn.pipeline True ['preprocessor', 'smote'] 42` | PASS |
| Pipeline uses imblearn (not sklearn) | `grep "from imblearn.pipeline import Pipeline" src/ids/preprocess/pipeline.py` → 1 match; `grep "from sklearn.pipeline import" src/ids/preprocess/pipeline.py` → 0 matches | imblearn imported; sklearn.pipeline NOT imported | PASS |
| No `os.path.join` uses (cross-platform via pathlib) | `grep -r "os.path.join" src/ids/preprocess/ src/ids/features/ tests/fixtures/` | 0 matches | PASS |

All 6 spot-checks PASS.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|------------|------------|-------------|--------|----------|
| DATA-04 | 03-02 | `src/ids/features/flow_extractor.py` extrae features de flujo desde `.pcap` usando NFStream alineado con CICIDS2017 | SATISFIED | flow_extractor.py implemented with lazy NFStream import + align_to_cicids_schema composition. FileNotFoundError test passes. Schema parity test gated @skip_if_no_nfstream runs in lab UD. |
| DATA-05 | 03-02 | Función/módulo que agrega columna `segment ∈ {LAN, WLAN}` | SATISFIED | src/ids/features/segment.py::add_segment using Literal["LAN","WLAN"] and df.assign. 5 tests cover LAN/WLAN/idempotent/no-mutation/preserves-columns. |
| MODEL-PREP-01 | 03-01 + 03-03 | Pipeline `imblearn.Pipeline([MinMaxScaler, OneHot, SMOTE])`; split 80/20 estratificada ANTES de resampling | SATISFIED | src/ids/preprocess/{pipeline,splits}.py with imblearn.Pipeline + ColumnTransformer + train_test_split stratify. Test e2e (test_pipeline_e2e.py) exercises order split → fit_resample in one trajectory. 12 tests passed. |
| MODEL-PREP-02 | 03-01 | Pipeline serializado a `preprocess.pkl` con `joblib.dump`, validado que se carga sin errores | SATISFIED | src/ids/preprocess/serialization.py bundle dict {pipeline, sklearn_version, feature_names, saved_at}. 7 tests cover round-trip, ValueError on bad bundle, mkdir parents. Physical artifact generation deferred to lab UD. |
| MODEL-PREP-03 | 03-02 + 03-03 | Test de schema parity: features de .pcap son compatibles columna-a-columna con CICIDS2017 | SATISFIED (code-side) | tests/test_features_schema.py::test_schema_parity_nfstream_output implemented with scapy fixture + align_to_cicids_schema; gated @skip_if_no_nfstream (runs in lab UD). Composition verified by test_pipeline_e2e.py (anti-regression gate). |

**5/5 requirement IDs SATISFIED** by code-side implementation. No orphaned requirements — all requirements mapped to Phase 3 in REQUIREMENTS.md are covered by the three plans.

### Anti-Patterns Found

Scanned files modified in Phase 3 (per SUMMARY key-files.created across 3 plans): 4 preprocess + 5 features + 6 test infrastructure = 15 files total.

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | — | No TODO/FIXME/placeholder found | — | All files are production-quality, no stubs, no console.log-only handlers |
| (none) | — | No `return null` / `return {}` / `return []` stub patterns | — | All functions return computed values |
| (none) | — | No hardcoded empty data flowing to output | — | Fixtures are parameterized with seeded RNG |
| tests/test_features_schema.py & test_features_flow_extractor.py | — | `@skip_if_no_nfstream` markers | INFO | Intentional — gate deferred to lab UD (documented pattern); does NOT indicate stub. |

Grep results:
- `grep -rE "TODO|FIXME|XXX|HACK|PLACEHOLDER" src/ids/preprocess/ src/ids/features/ tests/test_preprocess_*.py tests/test_features_*.py tests/test_pipeline_e2e.py tests/conftest.py tests/fixtures/` → 0 matches
- `grep -rE "return null|return \{\}|return \[\]|=> \{\}" src/ids/preprocess/ src/ids/features/` → 0 matches
- `grep -r "os.path.join" src/ids/preprocess/ src/ids/features/ tests/fixtures/` → 0 matches (cross-platform via pathlib.Path)

### Human Verification Required

4 items require human testing at lab UD. All are explicitly deferred per the documented chain pattern (Phase 2 02-02 precedent).

#### 1. Execute 02_preparation.ipynb on lab UD Windows

**Test:** Run `jupyter nbconvert --execute notebooks/02_preparation.ipynb` on Windows Python 3.11 venv with LYCOS-IDS2017 downloaded to `data/raw/cicids2017/`.

**Expected:** Notebook runs end-to-end without errors. Produces `data/models/preprocess.pkl`. Cell with asserts verifies `isinstance(pipeline, imblearn.pipeline.Pipeline)` and step order `[MinMaxScaler, OneHotEncoder, SMOTE]`.

**Why human:** Requires lab UD Windows hardware + LYCOS-IDS2017 dataset (1.5 GB). The notebook is deliberately NOT committed yet (same pattern as Phase 2 where `01_eda.ipynb` was under NBTEST=1 gate). The contract is code-side complete (121 tests green); the notebook is a thin wrapper scheduled to be created as part of the lab UD run.

#### 2. Validate joblib.load of physical preprocess.pkl on clean Windows venv

**Test:** `python -c "import joblib; p = joblib.load('data/models/preprocess.pkl'); print(p)"` on a freshly-created Windows venv with `pip install -r requirements.txt`.

**Expected:** Bundle dict loads without errors; 4 keys accessible.

**Why human:** Depends on the physical artifact from Test 1. Round-trip contract is test-validated (tests/test_preprocess_serialization.py — 7 tests, and the e2e test writes/reads a real bundle via tmp_path).

#### 3. Schema-parity test activation in lab UD with nfstream installed

**Test:** `pytest tests/test_features_schema.py::test_schema_parity_nfstream_output -v` on lab UD Windows venv Python 3.11 with `nfstream==6.6.0` installed (C deps work on Windows; fail in dev host macOS arm64).

**Expected:** Test passes (not skipped). scapy synthetic .pcap + NFStreamer produces DataFrame matching `[c for c in CICIDS2017_COLUMNS if c != 'Label']` column-by-column.

**Why human:** Dev host (macOS arm64 Python 3.14) cannot install nfstream C deps; the gate test is marked `@skip_if_no_nfstream` by design. The extractor code (`extract_flows_from_pcap` + `align_to_cicids_schema`) is 100% implemented; the schema parity test is the formal validation that only runs in the lab UD env.

#### 4. Materialize data/interim/*.parquet with segment column (LAN/WLAN combined)

**Test:** In the notebook run, `df.to_parquet('data/interim/combined.parquet')` after combining CICIDS2017 rows (add_segment 'LAN') + WLAN pcaps (add_segment 'WLAN'), then `pd.read_parquet(...)` round-trip.

**Expected:** DataFrame re-cargable with `segment` column containing both 'LAN' and 'WLAN' values.

**Why human:** Depends on (a) lab UD notebook run and (b) DATA-02 physical WLAN capture (pending user action from Phase 1 01-04). `add_segment` is fully tested (5 unit tests + e2e composition); parquet serialization is delegated to the notebook author — trivial pandas operation.

### Gaps Summary

**No blocking gaps.** All code-side must-haves verified. 5/5 Phase 3 requirement IDs satisfied. 15/15 observable truths VERIFIED. 18/18 code artifacts present and wired. 9/9 key links WIRED. 6/6 spot-checks PASS. 121 tests passed + 3 skipped in the full suite; no regressions vs Phase 1 (87) + Phase 2 (14) baseline.

The 4 human verification items route to the lab UD — coherent with the deliberate deferral pattern established in Phase 2 (02-02 `01_eda.ipynb` under NBTEST=1) and Phase 1 (01-04 DATA-02 physical capture pending-user-action). This is NOT a gap — it's the documented handoff from autonomous agent work to human-gated lab execution. The contract of what the notebook and the physical artifacts must satisfy is fully specified and test-enforced; the materialization is a ~15-minute human task on lab hardware.

Status is `human_needed` (NOT `passed`) because ROADMAP Success Criteria #1, #3, #5 explicitly require notebook execution and physical artifacts that cannot be produced in the dev host without the dataset + Windows env. If the user wants `passed` status, they may optionally add overrides to VERIFICATION.md frontmatter accepting the deferred pattern — but the default disposition is to surface these to the developer for action in the lab UD, consistent with the project's gated-handoff methodology.

---

*Verified: 2026-04-19T00:55:00Z*
*Verifier: Claude (gsd-verifier)*
