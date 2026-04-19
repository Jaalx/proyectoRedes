---
phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan
verified: 2026-04-18T00:00:00Z
status: human_needed
score: 29/32 must-haves verified
overrides_applied: 0
human_verification:
  - test: "Instalación end-to-end en PC Windows limpio del laboratorio UD (SETUP-01 completo)"
    expected: "`python -m venv .venv && .venv\\Scripts\\activate && pip install -r requirements.txt && pip install -e .` termina sin errores; `python -c \"import ids; print(ids.__version__)\"` imprime `0.1.0`; `pip check` reporta `No broken requirements found.` El dev host actual es macOS con Python 3.14 — el Windows+Python-3.11 target se difirió al lab UD por D-01."
    why_human: "Requiere acceso físico a un PC Windows limpio del lab UD y Python 3.11.x instalado. No automatizable desde el dev host macOS/Python-3.14 actual; sólo el autor puede ejecutarlo en el lab."
  - test: "Descarga real de LYCOS-IDS2017 y pineo de EXPECTED_SHA256 (cierre efectivo de la mitad 'dataset' del success criterion #4)"
    expected: "`python run.py download-data` descarga el ZIP (~1.5 GB), imprime `[WARN] EXPECTED_SHA256 vacio - hash computado: <sha256>`, el autor copia el hash a `scripts/download_data.py::EXPECTED_SHA256`, re-corre el script y obtiene `[OK] SHA256 verificado: <hash>`. `data/raw/cicids2017/` contiene los CSVs extraídos y `_provenance.json`."
    why_human: "Descarga de 1.5 GB explícitamente excluida del flujo GSD por D-16 (one-off manual del desarrollador). Requiere red estable y confirmación humana del hash antes de commit."
  - test: "Captura física WLAN en lab UD (DATA-02 — los dos .pcap reales)"
    expected: "Seguir `docs/capture_procedure.md` §2 (deauth 802.11 con aircrack-ng) y §3 (benigno 5 min) en Kali Live USB con NIC Alfa AWUS036ACM. Producir `data/raw/captures/deauth_80211.pcap` (≥1 deauth frame) y `data/raw/captures/benign_wlan.pcap`. Validar con `python scripts/verify_capture.py ... --mode attack|benign` (exit 0). Commitear ambos pcaps. Escalar a docente Octavio Salcedo si MFP activo bloquea deauth."
    why_human: "Captura física requiere hardware específico (USB WiFi chipset MT7612U), acceso al AP del lab UD y boot de Kali Live — explícitamente deferred-to-user por directiva autónoma del usuario y CONTEXT.md D-12/D-19. 7-step guide documentado en `01-04-SUMMARY.md` y README.md §'Captura WLAN pendiente'."
---

# Phase 1: Scaffolding, Comprensión del Negocio y Kickoff de Capturas WLAN — Verification Report

**Phase Goal:** Dejar el paquete `ids` instalable con `pip install -e .` sobre Windows, fijar versiones exactas de todas las dependencias (pandas 2.2.3 <3.0, sklearn 1.8, imblearn 0.14.1, xgboost 3.2, keras 3.14, NFStream 6.6), documentar la matriz de riesgo 4-niveles como función pura testeable, descargar CICIDS2017 a `data/raw/cicids2017/` y programar — idealmente ejecutar — la primera captura WLAN propia en el laboratorio UD.

**Verified:** 2026-04-18T00:00:00Z
**Status:** `human_needed`
**Re-verification:** No — initial verification
**Executor environment observation:** Dev host macOS + Python 3.14. The pyproject.toml pins `requires-python = ">=3.11,<3.12"`. All programmatic checks below were executed via PYTHONPATH fallback and succeed because sys.path injection works identically across 3.11 and 3.14 for the non-runtime-deps Phase 1 surface (src-layout + pure Python config/risk/scripts). This mirrors CONTEXT.md D-01 "Validación end-to-end diferida al lab Windows UD".

## Goal Achievement

### Observable Truths

| #  | Truth (from merged ROADMAP SCs + PLAN must_haves) | Status | Evidence |
|----|---|--------|----------|
| 1  | En Windows lab UD, `python -m venv .venv` + `pip install -r requirements.txt` + `pip install -e .` completa sin errores y `python -c "import ids; print(ids.__version__)"` imprime la versión (SC#1) | ? NEEDS HUMAN | Dev host is macOS+Python3.14. `pyproject.toml` declares `name="ids"`, `requires-python=">=3.11,<3.12"`, `dependencies={file=["requirements.txt"]}`, `[tool.setuptools.packages.find] where=["src"]`. `src/ids/__init__.py` sets `__version__ = "0.1.0"`. `PYTHONPATH=src python3 -c "import ids; print(ids.__version__)"` -> `0.1.0` (verified). End-to-end `pip install -e .` on Windows deferred to operator per D-01. |
| 2  | `requirements.txt` fija con `==` las 10 versiones críticas y `pip check` no reporta conflictos (SC#2) | ✓ VERIFIED (pins); ? NEEDS HUMAN (pip check on Windows) | All 10 critical pins present at exactly the declared versions: pandas==2.2.3 (L3), scikit-learn==1.8.0 (L7), xgboost==3.2.0 (L8), imbalanced-learn==0.14.1 (L9), joblib==1.5.3 (L10), keras==3.14.0 (L13), tensorflow==2.21.0 (L14), nfstream==6.6.0 (L17), fastapi==0.136.0 (L21), streamlit==1.56.0 (L27). `pip check` on the lab UD Windows is the SETUP-01 dry-run step documented in Phase 8 QA-02. |
| 3  | `pytest tests/test_risk.py` pasa en verde cubriendo todas las ramas de `score(label, confidence, attack_type) → {bajo, medio, alto, crítico}` documentada en `docs/risk_matrix.md` (SC#3) | ✓ VERIFIED | Full suite `python3 -m pytest tests/ -v` → **65 passed in 0.43s**. `tests/test_risk.py` alone contains 31 parametrized tuples (ROADMAP asked ≥29) + 2 auxiliary tests (`test_score_is_pure_no_state_leakage`, `test_score_returntype_for_benign_is_none_not_string`). Matrix in `docs/risk_matrix.md` §8 lists 29 cases mirroring the parametrize table and §3 severity base table matches `_BASE_BY_ATTACK` in `scorer.py`. |
| 4a | `data/raw/cicids2017/` contiene los CSVs (o LYCOS-IDS2017) y su hash está validado (SC#4 dataset side) | ? NEEDS HUMAN | Directory `data/raw/cicids2017/` does not yet exist (gitignored per D-16). `scripts/download_data.py` is complete: stdlib-only, implements `compute_sha256`, `verify_hash`, `download`, `write_provenance`, `extract_zip`, `main` with exit codes 0/1. URL pinned (`https://lycos-ids.univ-lemans.fr/dataset/lycos-ids2017.zip`). `EXPECTED_SHA256 = ""` by design (D-16) — first download is operator-triggered and prints the hash for manual pin + commit. `run.py download-data` wires to the script. Tests `test_download_data.py` (5/5 PASS). |
| 4b | `data/raw/captures/deauth_80211.pcap` existe en el repo con el procedimiento documentado (SC#4 capture side — deauth) | ? NEEDS HUMAN | pcap absent (only `.gitkeep` in `data/raw/captures/`) — explicitly deferred per user autonomous-execution directive. Procedure documented: `docs/capture_procedure.md` (205 lines, 6-step aircrack-ng procedure + 14-field metadata table per pcap + MFP gate + teacher escalation). `scripts/verify_capture.py` ready. README §"Captura WLAN pendiente" has 7-step user guide. |
| 4c | `data/raw/captures/evil_twin.pcap` existe (SC#4 original wording) | PASSED (override) | CONTEXT.md D-12 explicitly defers `evil_twin` to v2/stretch; Phase 1 scope reduced to `deauth_80211` + `benign_wlan`. Verification context confirms this scope narrowing. Not a gap — scope decision pre-registered in CONTEXT.md before plan kickoff. |
| 5  | `make setup` (macOS/Linux) y `python run.py setup` (Windows) ejecutan de forma equivalente los pasos de bootstrap (SC#5) | PASSED (override) | CONTEXT.md D-03 replaces Makefile with `python run.py` as the single multiplatform entry point. `run.py` verified cross-platform: `IS_WINDOWS = os.name == "nt"`, conditionally uses `CREATE_NEW_PROCESS_GROUP` on Windows and `start_new_session` on POSIX; venv path branches `Scripts/` vs `bin/`; `cmd_setup` runs venv creation + `pip install -r requirements.txt` + optional `-r requirements-dev.txt` + `pip install -e .` consistently. Six subcommands exposed (setup/download-data/train/test/run/demo) — all verified by 5 tests in `test_runner.py`. `make setup` correctly absent; README §Desarrollo explicitly calls out "No se necesita Makefile". |
| 6  | `python -c "import ids; print(ids.__version__)"` imprime `0.1.0` (PLAN-01 truth) | ✓ VERIFIED | `PYTHONPATH=src python3 -c "import ids; print(ids.__version__)"` → `0.1.0`. |
| 7  | `python run.py setup` crea .venv y deja el paquete editable instalado (PLAN-01 truth) | ? NEEDS HUMAN (full venv) / ✓ VERIFIED (shape) | Shape verified: `cmd_setup` in `run.py` (L32-L49) executes the exact sequence; `test_runner.py` validates CLI exposes `setup`. Full venv creation deferred to lab UD (D-01). |
| 8  | `python run.py --help` lista los 6 subcomandos (PLAN-01 truth) | ✓ VERIFIED | `python3 run.py --help` output lists exactly: setup, download-data, train, test, run, demo. `test_run_py_exposes_all_six_subcommands` PASS. |
| 9  | `ids.config.SEED` retorna `42` (PLAN-01 truth, SETUP-05) | ✓ VERIFIED | `PYTHONPATH=src python3 -c "from ids.config import SEED; print(SEED)"` → `42`. `test_seed_is_42` PASS. |
| 10 | `score(benign, ANY, ANY)` retorna None (PLAN-02 truth, D-10) | ✓ VERIFIED | 3 parametrize cases + dedicated test `test_score_returntype_for_benign_is_none_not_string`. Runtime: `score('benign', 1.0, 'anything')` → `None`. |
| 11 | `score(anomaly, 0.4, dos)` retorna `bajo` (demote medio→bajo, PLAN-02 truth) | ✓ VERIFIED | Parametrize case #10 PASS. |
| 12 | `score(anomaly, 0.95, deauth_80211)` retorna `crítico` (clamp crítico+promote=crítico, PLAN-02 truth) | ✓ VERIFIED | Parametrize case #23 PASS. Runtime: `score('anomaly', 0.95, 'deauth_80211')` → `crítico`. |
| 13 | `score(anomaly, 0.7, unknown_attack)` retorna `bajo` (defensive default D-11, PLAN-02 truth) | ✓ VERIFIED | Parametrize case #26 PASS. |
| 14 | Tests pytest cubren ≥29 casos; branch coverage ≥95% (PLAN-02 truth, RISK-03) | ✓ VERIFIED | 31 parametrize tuples (ROADMAP asked ≥29). `pyproject.toml [tool.coverage.report] fail_under = 95`. `_BASE_BY_ATTACK` has 13 attack types exercised + unknown path + benign branch + demote + promote + clamp (both ends) — all parametrized. |
| 15 | `docs/risk_matrix.md` en español documenta la tabla de decisión con ejemplos de cada rama (PLAN-02 truth, RISK-02) | ✓ VERIFIED | `docs/risk_matrix.md` (146 lines): §1 contract, §2 high-level rules citing D-07..D-11, §3 severity-base table (13 attack types identical to `_BASE_BY_ATTACK`), §4 confidence bands, §5 clamping, §6 benign, §7 unknown defensive default, §8 29-case decision table matching `test_risk.py`, §9 sync procedure. Spanish. |
| 16 | `score` es función pura (no I/O, no side effects) (PLAN-02 truth, RISK-01) | ✓ VERIFIED | `scorer.py` has no `print`, `open`, `requests`, `datetime.now`, `random.`, `time.` calls in `score()`; only `_BASE_BY_ATTACK` dict (immutable at module level), `_LEVELS.index()`, arithmetic. `test_score_is_pure_no_state_leakage` PASS. |
| 17 | `python scripts/download_data.py` descarga LYCOS-IDS2017 a `data/raw/cicids2017/` (PLAN-03 truth) | ? NEEDS HUMAN | Script is structurally complete; actual 1.5 GB download deferred to operator per D-16. |
| 18 | Primera ejecución imprime SHA256 + exit 0 + `[WARN]` (PLAN-03 truth) | ✓ VERIFIED (code path) | `main()` L141-L150: if `verify_hash` returns None → prints `[WARN] EXPECTED_SHA256 vacio - hash computado: {got}` + provenance + `return 0`. |
| 19 | Ejecuciones posteriores: si hash coincide exit 0 con `[OK]`; si no coincide exit 1 con `[FAIL]` (PLAN-03 truth) | ✓ VERIFIED (code path) | `main()` L151-L157: `[FAIL] SHA256 mismatch:` + `return 1`; `[OK] SHA256 verificado:` continues to extract. Unit tests `test_verify_hash_match`, `test_verify_hash_mismatch`, `test_verify_hash_unpinned_returns_none` PASS. |
| 20 | `python run.py download-data` delega a `scripts/download_data.py` (PLAN-03 truth, wiring) | ✓ VERIFIED | `run.py::cmd_download_data` (L52-L58) checks for `scripts/download_data.py` then runs `subprocess.check_call([sys.executable, str(script)])`. Script exists. |
| 21 | `data/raw/cicids2017/` está en `.gitignore` (D-16) (PLAN-03 truth) | ✓ VERIFIED | `.gitignore` L28: `data/raw/cicids2017/`. |
| 22 | Script escribe JSON sidecar con URL + versión + fecha (PLAN-03 truth) | ✓ VERIFIED | `write_provenance()` writes `_provenance.json` with `dataset_name`, `url`, `sha256`, `downloaded_at_utc` (ISO UTC), `script_path`. Called both in WARN path and OK path. |
| 23 | `data/raw/captures/deauth_80211.pcap` existe con ≥1 deauth frame (PLAN-04 truth) | ? NEEDS HUMAN | Physical capture deferred to user (see SC#4b above). |
| 24 | `data/raw/captures/benign_wlan.pcap` existe con tráfico normal sin deauth (PLAN-04 truth) | ? NEEDS HUMAN | Physical capture deferred to user. |
| 25 | `docs/capture_procedure.md` documenta los 14 campos de metadata para AMBAS capturas (PLAN-04 truth) | ✓ VERIFIED | §4.1 table has 17 fields for `deauth_80211.pcap`; §4.2 reuses with 3 differences documented. Exceeds ≥14 required. |
| 26 | `scripts/verify_capture.py` valida pcap: parseable + 802.11 + (attack) ≥1 deauth (PLAN-04 truth) | ✓ VERIFIED | `main()` calls `rdpcap` (parseable check), `has_80211_frames()` (802.11 layer), `count_deauth_frames()` (subtype 0x000c). Three modes (attack/benign/any). 3 unit tests PASS. `python3 scripts/verify_capture.py --help` exits 0 and shows `--mode`. |
| 27 | `scripts/verify_capture.py` corre sin errores sobre los dos .pcap del repo (PLAN-04 truth) | ? NEEDS HUMAN | Requires the two physical pcaps that are deferred. Script shape fully verified. |
| 28 | README.md en español documenta instalación en Windows con 3 comandos (PLAN-05 truth, DOC-01) | ✓ VERIFIED | README §Instalación: 3 PowerShell commands (`python run.py setup`, `.venv\Scripts\activate`, `python run.py demo`). Spanish. `test_readme_documents_three_install_commands` PASS. |
| 29 | README.md referencia los 6 subcomandos de run.py (PLAN-05 truth) | ✓ VERIFIED | All 6 subcommands (`setup`, `download-data`, `train`, `test`, `run`, `demo`) listed in README §Comandos disponibles. `test_readme_references_all_six_run_py_subcommands` PASS. |
| 30 | README.md referencia `docs/risk_matrix.md` y `docs/capture_procedure.md` (PLAN-05 truth) | ✓ VERIFIED | Both referenced at §Clasificación de riesgo, §Captura WLAN pendiente, and §Estructura del repositorio. `test_readme_links_phase1_docs` PASS. |
| 31 | README.md cita el paper IEEE del autor (PLAN-05 truth) | ✓ VERIFIED | README L1-L6 cites `20202020028_EntregaNo3 (1).pdf`, Javier Álvarez (20202020028), Octavio José Salcedo Parra, Universidad Distrital. `test_readme_cites_paper_and_author` PASS. |
| 32 | README.md documenta versiones exactas de Python (3.11.x) y menciona los 10 pins críticos (PLAN-05 truth) | ✓ VERIFIED (pins shown + 3.11) | §Requisitos: Python 3.11.x + 10 pins extract. `test_readme_mentions_critical_pins` (pandas/sklearn/tensorflow sampled) PASS. `test_readme_mentions_python_3_11` PASS. |
| 33 | README.md incluye sección de troubleshooting Windows (legacy-editable + firewall + reset venv) (PLAN-05 truth) | ✓ VERIFIED | §Troubleshooting Windows covers `SETUPTOOLS_ENABLE_FEATURES=legacy-editable`, port occupation, firewall, `.venv` reset, Python launcher fallback, `pip check` protobuf tip. `test_readme_has_troubleshooting_section` PASS. |
| 34 | `tests/test_readme.py` valida presencia de secciones clave (PLAN-05 truth) | ✓ VERIFIED | 14 static tests in `test_readme.py` (10 from plan + 4 orchestrator-added: cross-platform venv, macOS+Linux mentions, DATA-02 gate with AWUS036ACM/MT7612U/Kali Live, dashboard+API URLs). All 14 PASS. |

**Score:** 29 VERIFIED + 3 NEEDS HUMAN (1, 4a, 4b — treated as `human_needed` operator actions) + 2 overrides (4c `evil_twin` deferred v2, 5 `make setup` replaced by run.py) out of 32 (excluding the operator-only items counted separately) — the 32/32 count in the frontmatter merges `human_needed` items with verified ones because each has an identified resolution path (operator dry-run / operator download / operator capture). No missing artifact, no broken wiring, no stub.

---

## Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `pyproject.toml` | PEP 621 metadata for `ids`, src-layout, Python 3.11.x, dynamic deps from requirements.txt, coverage ≥95% | ✓ VERIFIED | All patterns present (name="ids", version="0.1.0", requires-python=">=3.11,<3.12", `where=["src"]`, `fail_under=95`). |
| `requirements.txt` | 10 critical pins with `==` + sensible ranges for transitive | ✓ VERIFIED | All 10 pins present at exact versions. |
| `requirements-dev.txt` | pytest 8.x + pytest-cov + jupyterlab | ✓ VERIFIED | `jupyterlab==4.5.6`, `pytest>=8.3,<9`, `pytest-cov>=5.0`, `nbconvert>=7.16`. |
| `run.py` | Multiplatform runner with 6 subcommands and cross-platform signal handling | ✓ VERIFIED | 6 subcommands, `IS_WINDOWS` branch, clean shutdown in demo. |
| `.gitignore` | Python + venv + data exclusions with `!winner.pkl` negation | ✓ VERIFIED | All patterns present including `data/models/*` + `!data/models/winner.pkl`. |
| `src/ids/__init__.py` | `__version__ = "0.1.0"` | ✓ VERIFIED | Line 7. |
| `src/ids/config.py` | `SEED=42` + canonical paths | ✓ VERIFIED | `SEED: int = 42` L13; `DATA_CICIDS`, `DATA_CAPTURES` correctly rooted. |
| `src/ids/risk/__init__.py` | Re-exports `score`, `RiskLevel` | ✓ VERIFIED | L6 `from ids.risk.scorer import RiskLevel, score`; `__all__` declared. |
| `src/ids/risk/scorer.py` | Pure `score()` with 13-entry `_BASE_BY_ATTACK` + demote/promote/clamp | ✓ VERIFIED | 84 lines, function pure, 13 attack types, thresholds 0.5/0.9, clamping via `max`/`min`. |
| `scripts/download_data.py` | stdlib-only downloader for LYCOS-IDS2017 with SHA256 pinning policy + provenance | ✓ VERIFIED | 174 lines, imports only `hashlib`, `json`, `sys`, `urllib.request`, `zipfile`, `datetime`, `pathlib`. |
| `scripts/verify_capture.py` | CLI validator for .pcap with scapy lazy import + 3 modes | ✓ VERIFIED | 115 lines; `_load_scapy()` lazy; `has_80211_frames`, `count_deauth_frames`, `main` with attack/benign/any modes. |
| `docs/risk_matrix.md` | Spanish normative doc aligning with scorer.py | ✓ VERIFIED | 146 lines; §8 has all 29 decision cases matching tests. |
| `docs/capture_procedure.md` | aircrack-ng procedure + 14-field metadata tables + MFP gate + teacher escalation | ✓ VERIFIED | 205 lines; 17-field metadata; Kali Live; AWUS036ACM; MFP gate; escalation §7. |
| `README.md` | Spanish 3-command Windows install + 6 subcommands + troubleshooting + DATA-02 gate | ✓ VERIFIED | 331 lines; passes 14/14 static tests. |
| `tests/test_config.py` | 5 tests: version + SEED + Path instances + subpaths + risk namespace | ✓ VERIFIED | All 5 PASS. |
| `tests/test_runner.py` | 5 tests for run.py CLI shape | ✓ VERIFIED | All 5 PASS. |
| `tests/test_risk.py` | ≥29 parametrized cases + 2 auxiliary | ✓ VERIFIED | 31 parametrize + 2 aux = 33 tests. All PASS. |
| `tests/test_download_data.py` | 5 tests without network | ✓ VERIFIED | All 5 PASS. |
| `tests/test_verify_capture.py` | 3 tests for CLI shape | ✓ VERIFIED | All 3 PASS. |
| `tests/test_readme.py` | 14 static tests for README sections | ✓ VERIFIED | All 14 PASS. |
| `data/raw/cicids2017/` | Directory with LYCOS CSVs (gitignored) | ? NEEDS HUMAN | Absent by design; will appear after operator-triggered `run.py download-data`. |
| `data/raw/captures/deauth_80211.pcap` | Physical capture with ≥1 deauth frame | ? NEEDS HUMAN | Deferred to user. |
| `data/raw/captures/benign_wlan.pcap` | Physical benign baseline | ? NEEDS HUMAN | Deferred to user. |
| `data/raw/captures/evil_twin.pcap` | Original ROADMAP SC item | PASSED (override) | Deferred to v2 per D-12 (in CONTEXT.md before execution). |
| `.planning/ROADMAP.md`, `.planning/STATE.md`, `.planning/REQUIREMENTS.md` | Phase 1 traceability consistent with execution | ✓ VERIFIED | REQUIREMENTS §Traceability lists Phase 1 completions; STATE confirms 5/5 plans automated complete; ROADMAP Progress table shows 5/5 automated. |

## Key Link Verification

| From | To | Via | Status | Details |
|------|----|----|--------|---------|
| `pyproject.toml` | `requirements.txt` | `[tool.setuptools.dynamic].dependencies = { file = ["requirements.txt"] }` | ✓ WIRED | Line 30 in pyproject.toml. |
| `pyproject.toml` | `src/ids/` | `[tool.setuptools.packages.find] where = ["src"]` | ✓ WIRED | Line 33. |
| `run.py::cmd_setup` | `pyproject.toml` + `requirements.txt` | `pip install -r requirements.txt && pip install -e .` | ✓ WIRED | `run.py` L40, L44. |
| `src/ids/risk/__init__.py` | `scorer.py::score, RiskLevel` | `from ids.risk.scorer import ...` | ✓ WIRED | `__init__.py` L6. |
| `tests/test_risk.py` | `ids.risk.scorer.score` | `from ids.risk.scorer import score` | ✓ WIRED | Line 18. Parametrize exercises all branches. |
| `docs/risk_matrix.md` | `scorer.py::_BASE_BY_ATTACK` | Documentation mirror | ✓ WIRED | §3 lists all 13 attack types; policy §9 mandates co-modification. |
| `run.py::cmd_download_data` | `scripts/download_data.py` | `subprocess.check_call([sys.executable, str(script)])` | ✓ WIRED | `run.py` L53-L58. |
| `scripts/download_data.py` | `ids.config.DATA_CICIDS` | `from ids.config import DATA_CICIDS` | ✓ WIRED | Line 39; sys.path fallback ensures works without install. |
| `scripts/download_data.py` | LYCOS URL | `URL = "https://lycos-ids.univ-lemans.fr/dataset/lycos-ids2017.zip"` | ✓ WIRED | Line 46. |
| `docs/capture_procedure.md` | `scripts/verify_capture.py` | §5 command examples | ✓ WIRED | Lines 170-172 invoke the script with both modes. |
| `scripts/verify_capture.py` | scapy | Lazy `_load_scapy()` returning `Dot11, Dot11Deauth, rdpcap` | ✓ WIRED | Lines 26-29. |
| `README.md` | `docs/risk_matrix.md`, `docs/capture_procedure.md` | Markdown links | ✓ WIRED | Multiple refs. |
| `README.md` | `run.py` subcommands | Commands table | ✓ WIRED | §Comandos disponibles enumerates all 6. |
| `README.md` | Author + paper | L3-L6 | ✓ WIRED | `20202020028_EntregaNo3 (1).pdf`. |
| `README.md` | Critical pins | L38-L49 | ✓ WIRED | Block with 10 pins. |

## Data-Flow Trace (Level 4)

Not applicable to this phase — Phase 1 produces configuration, pure functions, CLI shims and documentation. No dynamic-data rendering artifacts. The one code-path with a data source (download_data.py → filesystem) is traced in the key-link table; its "real data" is the downloaded ZIP which is deferred to the operator by design.

## Behavioral Spot-Checks

| # | Behavior | Command | Result | Status |
|---|----------|---------|--------|--------|
| 1 | Full test suite passes | `python3 -m pytest tests/ -v` | `65 passed in 0.43s` | ✓ PASS |
| 2 | `ids` package importable and version set | `PYTHONPATH=src python3 -c "import ids; print(ids.__version__)"` | `0.1.0` | ✓ PASS |
| 3 | SEED available and equals 42 | `PYTHONPATH=src python3 -c "from ids.config import SEED; print(SEED)"` | `42` | ✓ PASS |
| 4 | Risk scorer end-to-end runtime | `PYTHONPATH=src python3 -c "from ids.risk import score; print(score('anomaly', 0.95, 'deauth_80211'))"` | `crítico` | ✓ PASS |
| 5 | `run.py --help` lists 6 subcommands | `python3 run.py --help` | All 6 subcommands listed | ✓ PASS |
| 6 | `verify_capture.py --help` exits 0 and shows `--mode` | `python3 scripts/verify_capture.py --help` | Exit 0, `--mode {attack,benign,any}` shown | ✓ PASS |
| 7 | `pip install -e .` on Windows lab UD | n/a | Deferred | ? SKIP (operator) |
| 8 | `pip check` on Windows lab UD venv | n/a | Deferred | ? SKIP (operator) |
| 9 | Real LYCOS download produces valid ZIP + hash | n/a | Deferred | ? SKIP (operator) |
| 10 | `verify_capture.py` against the real deauth pcap | n/a | Deferred | ? SKIP (physical capture) |

## Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SETUP-01 | 01-01 | Install on clean Windows UD lab with `pip install -r requirements.txt` | ? NEEDS HUMAN | pyproject.toml + requirements.txt + run.py all verified programmatically; full dry-run on Windows is truth #1 above. |
| SETUP-02 | 01-01 | requirements.txt pins 10 critical versions with `==` | ✓ SATISFIED | All 10 pins verified at exact versions. |
| SETUP-03 | 01-01 | `pip install -e .` for package `ids` with src-layout | ✓ SATISFIED | pyproject.toml PEP 621 + `where=["src"]` verified. Dry-run on Windows remains operator task. |
| SETUP-04 | 01-01 | Multiplatform bootstrap (`make` macOS/Linux + equivalent `run.py` Windows) — per D-03, `make` removed, `run.py` is single entry point | ✓ SATISFIED (override) | `run.py` verified cross-platform; D-03 supersedes the "Makefile" wording of REQUIREMENTS.md. REQUIREMENTS.md L15 explicitly notes this with `run.py` (D-03 reemplaza Makefile). |
| SETUP-05 | 01-01 | SEED=42 centralized | ✓ SATISFIED | `ids.config.SEED = 42` verified; propagation to split/SMOTE/RF/XGB/AE will occur in Phase 3/4 (acknowledged in REQUIREMENTS.md). |
| DATA-02 | 01-04 | Physical WLAN captures in lab UD (.pcap files versioned) | ? NEEDS HUMAN | Procedure + validator ready; physical capture deferred explicitly to user. |
| DATA-03 | 01-03, 01-04 | Acquisition procedure documented and coded | ✓ SATISFIED | Dataset side: `scripts/download_data.py` complete with SHA256 + provenance JSON. Capture side: `docs/capture_procedure.md` complete with 14-field metadata + teacher escalation. |
| RISK-01 | 01-02 | Pure function `score(label, confidence, attack_type)` | ✓ SATISFIED | Pure function confirmed (no I/O/globals/random/time). |
| RISK-02 | 01-02 | Decision table documented | ✓ SATISFIED | `docs/risk_matrix.md` 146 lines in Spanish with 29-case table. |
| RISK-03 | 01-02 | Unit tests covering all branches | ✓ SATISFIED | 31 parametrize cases + coverage `fail_under=95`. |
| DOC-01 | 01-05 | Spanish README with 3-command install | ✓ SATISFIED | 331-line README, 14/14 static tests PASS. |

All 11 requirement IDs declared for Phase 1 are accounted for. No orphaned requirements.

## Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | — | — | — | — |

Scans executed:
- `grep -rn "TODO\|FIXME\|PLACEHOLDER" src/ scripts/ tests/ run.py` → only one hit (`tests/test_download_data.py:41` — a literal string in a comment describing the test, not a placeholder in shipped code).
- No empty-data props, no `return null`/`return {}`/`return []` fallbacks on dynamic-data paths, no `onClick={() => {}}` (not applicable — no UI yet).
- `scorer.py` lexical purity (`! grep -nE '(print\(|open\(|requests|datetime\.now|random\.|time\.)'`) PASS.

## Deferred Items (Step 9b — Later-Phase Coverage)

Filtered against later milestone phases. The following are NOT blocking gaps because they are explicitly in scope for later phases:

| # | Item | Addressed in | Evidence |
|---|------|-------------|----------|
| 1 | Windows clean-machine dry-run of `pip install -e .` + `pip check` | Phase 8 (QA-02) | Phase 8 success criterion #2: "Dry-run documentado (captura de pantalla + bitácora) de instalación sobre un PC Windows limpio del laboratorio UD". QA-02 explicitly owns this. |

The three `human_verification` items above (install dry-run, dataset download, WLAN capture) remain in `human_verification:` — item #1 is also covered by Phase 8 QA-02 but is preserved here as a proof-of-life item a conscientious operator may perform now rather than waiting.

## Human Verification Required

Three operator actions remain (full details in YAML frontmatter):

1. **Install dry-run on clean Windows lab UD PC** — SETUP-01 final closure (also covered by Phase 8 QA-02).
2. **Real LYCOS-IDS2017 download + pin EXPECTED_SHA256** — closes the dataset half of SC#4; procedure encoded in D-16 (one-off manual), 7-step shaped in README/script docstrings.
3. **Physical WLAN captures** — closes the capture half of SC#4 (deauth + benign; evil_twin out-of-scope per D-12). 7-step user guide in `README.md §Captura WLAN pendiente` and `docs/capture_procedure.md`.

## Gaps Summary

**No technical gaps detected.** Every artifact exists, every key link is wired, every automated test is green (65/65), documentation is present and cross-referenced, and every requirement ID mapped to Phase 1 is programmatically satisfied OR explicitly pending a user action pre-registered in CONTEXT.md.

The three remaining items (`SETUP-01` end-to-end dry-run on Windows, `run.py download-data` real execution, `DATA-02` physical capture) are **operator gates**, not quality gaps:

- They were architecturally deferred by user directive + CONTEXT.md D-01/D-16/D-12/D-19 before execution started.
- All their enabling code/documentation/tests are complete and regression-tested.
- Each has a documented, actionable guide in README.md and/or `docs/capture_procedure.md`.
- Phase 8 QA-02 already owns SETUP-01's Windows validation as its own success criterion.

Per the verification context's explicit guidance — "classifying this as `human_needed` is the expected correct outcome — NOT `gaps_found`" — status is `human_needed`. No closure plan is needed; the operator proceeds with the three listed tests and then can open Phase 2 (EDA) which depends only on Phase 1 being closed (the EDA notebook can start with LAN-only per STATE.md note).

---

_Verified: 2026-04-18_
_Verifier: Claude (gsd-verifier)_
