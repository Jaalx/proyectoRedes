---
phase: 06-despliegue-a-fachada-de-inferencia-api-rest-y-persistencia
plan: 02
subsystem: api
tags: [inference, lru_cache, dataclass, sqlite, mock, tdd, fachada]

# Dependency graph
requires:
  - phase: 04-entrenamiento
    provides: "load_model_bundle + ModelBundle TypedDict (8 keys canónicas) — reutilizado en forma por MockWinnerBundle"
  - phase: 01-fundacion
    provides: "ids.risk.scorer.score(label, confidence, attack_type) → RiskLevel|None (D-06)"
  - phase: 06-01
    provides: "ids.storage.{init_db, get_connection, create_run, finish_run, insert_alert, insert_event, count_events, list_alerts}"
provides:
  - "ids.inference.classify_flows(df, persist, segment, source, db_path) — ÚNICA fachada de inferencia (API-01)"
  - "AlertRecord frozen dataclass (7 campos: flow_id, label, confidence, attack_type, segment, risk_level, timestamp)"
  - "_load_winner con @lru_cache(maxsize=1) + fallback MockWinnerBundle (API-06)"
  - "WINNER_PATH = data/models/winner.pkl (derivado de ids.config.DATA_MODELS)"
  - "MockWinnerBundle determinístico sobre columna f1 con tiers discretos {0.8, 0.7, 0.92, 0.98}"
  - "tests/fixtures/flows.json reutilizable por 06-03 (3 flujos: 1 benign + 2 attacks)"
affects: [06-03, 07-dashboard]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Fachada única de inferencia (anti-drift gate paper §VII): classify_flows llamada tanto por notebooks como por API"
    - "@lru_cache(maxsize=1) sobre loader + cache_clear() en fixture autouse para aislamiento entre tests"
    - "Fallback MockWinnerBundle determinístico cuando winner.pkl falta (dev host sin dataset, CI sin modelo)"
    - "Lazy import condicional de ids.storage (solo persist=True) para aislamiento de tests con persist=False"
    - "Tiers discretos de confianza en mock para evitar IEEE-754 precision traps en umbrales (≥0.9)"

key-files:
  created:
    - "src/ids/inference.py (442L) - fachada classify_flows + AlertRecord + MockWinnerBundle + _load_winner"
    - "tests/test_inference.py (469L) - 31 tests (12 Task 1 + 19 Task 2)"
    - "tests/fixtures/flows.json (31L) - 3 flujos (benign/dos/deauth) para 3 ramas de score()"
  modified: []

key-decisions:
  - "_MockModel.predict_proba usa tiers DISCRETOS {0.8, 0.7, 0.92, 0.98} en vez de formula continua |f1-0.5|*2 — evita float-precision trap IEEE-754 (0.8999999999999999 para f1=0.95) que dejaba 'dos' en 'medio' en vez de 'alto'"
  - "classify_flows NO importa ids.storage al top-level — imports lazy DENTRO de la branch persist=True; permite que tests con persist=False sean completamente aislados del submódulo storage (verificado con spy en get_connection → 0 calls)"
  - "Empty DataFrame retorna [] tempranamente pero AÚN llama _load_winner() para emitir el warning de fallback — hace visible la degradación del modelo incluso en el no-op path (coherente con 'NO usar en sustentación')"
  - "WINNER_PATH derivado de ids.config.DATA_MODELS (no hardcodeado 'data/models/winner.pkl') — cross-platform consistente con patrón 06-01 DB_PATH derivado de ids.config.DATA"
  - "Events persistidos SIEMPRE (incluso benign con risk_level=NULL); alerts solo si risk_level != None — coherente con schema CHECK constraint de 06-01 (risk_level nullable en events, enforced en alerts)"
  - "init_db(db_path) llamado DENTRO de classify_flows al primer uso con persist=True (idempotente) — caller no necesita pre-inicializar DB; API-03 podrá llamar classify_flows sin coordinate init_db con startup event"
  - "Anti-drift test verifica startswith('import fastapi|from fastapi|import streamlit|from streamlit') por LÍNEA, no 'streamlit not in src' — evita falsos positivos sobre mención en docstring describiendo la arquitectura"
  - "Tx única con create_run + inserts + finish_run DENTRO de un solo get_connection(...) context manager — atomicidad end-to-end: si insert_alert falla, rollback borra runs + events + alerts (verificado test_classify_flows_rollbacks_on_insert_failure)"

patterns-established:
  - "Fachada única paper §VII: notebooks + API ambos importan classify_flows (verificable en 06-03 con `from ids.inference import classify_flows, AlertRecord`)"
  - "Tests `persist=False` + `monkeypatch WINNER_PATH` permiten cubrir toda la lógica de inferencia sin requerir ni SQLite ni winner.pkl — pattern reutilizable en 06-03 para TestClient"
  - "Autouse fixture `_clear_lru_cache` que llama `_load_winner.cache_clear()` antes y después de cada test — cross-test isolation de caches de módulo"
  - "Mock determinístico con 3 tiers de confianza fijos para ejercer las 3 ramas de un scorer (benign/promote/clamp) — reutilizable en futuros tests que necesiten confidence gate"

requirements-completed: [API-01, API-06]

# Metrics
duration: 5min
completed: 2026-04-19
---

# Phase 06 Plan 02: Fachada única de inferencia (classify_flows) Summary

**classify_flows con @lru_cache + AlertRecord frozen + MockWinnerBundle determinístico sobre columna f1 — única ruta de inferencia que API (06-03) y notebooks consumen, con tx atómica SQLite vía get_connection context manager.**

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-19T14:25:48Z
- **Completed:** 2026-04-19T14:31:33Z
- **Tasks:** 2 (ambos TDD con ciclos RED/GREEN separados)
- **Files modified:** 3 (2 creados + 1 fixture)

## Accomplishments

- **API-01 cerrada**: `classify_flows(df)` es la ÚNICA fachada que orquesta features → model → risk → storage. Notebooks y la API (06-03) importan la misma función.
- **API-06 cerrada**: `@lru_cache(maxsize=1)` sobre `_load_winner()` garantiza carga única del modelo. Verificado con spy: 2 calls a `classify_flows` → 1 sola construcción del bundle.
- **Fallback mock determinístico**: cuando `data/models/winner.pkl` falta (dev host sin dataset), el módulo degrada graceful a `MockWinnerBundle` con `RuntimeWarning` + log audit trail.
- **Aislamiento test-friendly**: `persist=False` evita cualquier toque al submódulo `ids.storage` (verificado con spy en `get_connection` → 0 calls).
- **Transaccionalidad end-to-end**: `create_run + inserts + finish_run` ocurren dentro de un solo `get_connection(...)` ctx mgr; rollback en excepción borra las 3 tablas (runs + events + alerts).

## Task Commits

Each task was committed atomically (TDD RED → GREEN):

1. **Task 1 RED: Failing tests + fixture** - `d6ba7f0` (test)
2. **Task 1 GREEN: AlertRecord + MockWinnerBundle + _load_winner** - `6d65912` (feat)
3. **Task 2 RED: Failing tests for classify_flows** - `55a4eed` (test)
4. **Task 2 GREEN: classify_flows orchestration** - `1dc4ae6` (feat)

## Files Created/Modified

- `src/ids/inference.py` (442L) — Fachada `classify_flows`, `AlertRecord` frozen dataclass, `_MockModel/_MockLabelEncoder/_make_mock_bundle`, `_load_winner` con `@lru_cache(maxsize=1)`, `WINNER_PATH` constante
- `tests/test_inference.py` (469L) — 31 tests (12 Task 1 + 19 Task 2): estructura, lru_cache, fallback mock, persist=False aislamiento, persist=True tx flow, rollback, empty DF, anti-drift
- `tests/fixtures/flows.json` (31L) — 3 flujos (1 benign + 2 attacks) con columnas `flow_id, src_ip, dst_ip, f1..f4` — reutilizable por 06-03 /classify endpoint tests

## Decisions Made

Ver `key-decisions` frontmatter — 8 decisiones técnicas documentadas.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Float-precision trap en `_MockModel.predict_proba`**
- **Found during:** Task 2 GREEN (primera corrida de tests tras implementar `classify_flows`)
- **Issue:** La formula del plan `conf = max(0.5, min(1.0, |f1 - 0.5| * 2))` produce `0.8999999999999999` para `f1=0.95` en IEEE-754 double precision. Esto falla `conf >= _PROMOTE_THRESHOLD=0.9` en `scorer.score`, dejando `dos` en `risk_level='medio'` en vez del esperado `'alto'`. Reproducible: `/tmp/ids-venv-eda/bin/python -c "print(abs(0.95 - 0.5) * 2)"` → `0.8999999999999999`.
- **Fix:** Refactor a tiers discretos: `f1<0.5→0.8`, `0.5≤f1<0.9→0.7`, `0.9≤f1<0.97→0.92`, `f1≥0.97→0.98`. Estos umbrales fijos garantizan estabilidad sobre el fixture `{0.2, 0.95, 0.99}` y evitan la dependencia del float-rounding. Docstring actualizado con la tabla de tiers.
- **Files modified:** `src/ids/inference.py`
- **Verification:** Todos los 31 tests pasan incluyendo `test_classify_flows_risk_levels` que verifica `dos→'alto'` y `deauth_80211→'crítico'`.
- **Committed in:** `1dc4ae6` (Task 2 GREEN commit)

**2. [Rule 1 - Bug] Anti-drift test con falso positivo sobre docstring**
- **Found during:** Task 2 GREEN
- **Issue:** El test `test_classify_flows_does_not_import_fastapi` verificaba `"streamlit" not in src.lower()` — demasiado ancho. El docstring del módulo menciona "dashboard ... no importa streamlit" para documentar el gate anti-drift, lo que hacía la substring aparecer legítimamente. Test fallaba por su propia documentación.
- **Fix:** Ajuste a comprobación por línea usando `startswith("import fastapi"|"from fastapi"|"import streamlit"|"from streamlit")` — detecta import statements reales sin confundirse con menciones textuales en docstrings.
- **Files modified:** `tests/test_inference.py`
- **Verification:** Test pasa + seguiría fallando si alguien agrega un import real (contrato preservado).
- **Committed in:** `1dc4ae6` (Task 2 GREEN commit)

---

**Total deviations:** 2 auto-fixed (ambos Rule 1 - Bug)
**Impact on plan:** Correcciones necesarias para correctness. Rule 1 #1 corrige un test-case falso y un contrato de confianza frágil en el mock; Rule 1 #2 corrige el test anti-drift sin debilitar su función. Cero scope creep — los ajustes endurecen el mock sobre floats y el test sobre matching literal.

## Issues Encountered

Ninguno significativo. El ciclo RED/GREEN de cada tarea se cerró limpio tras los 2 Rule 1 fixes del GREEN de Task 2.

## User Setup Required

None - la fachada funciona end-to-end en dev host (mock fallback) y en lab UD (con winner.pkl real tras 05-02). Cero configuración externa.

## Next Phase Readiness

**Ready for 06-03 (FastAPI):**
- `from ids.inference import classify_flows, AlertRecord` — contrato estable listo para importar desde `src/ids/api/main.py`
- Endpoint `/classify` puede pasar un `list[FlowIn]` convertido a `pd.DataFrame` + llamar `classify_flows(df, persist=True, segment=..., source='api:/classify')` → retornar `[asdict(a) for a in alerts]`
- Endpoint `/upload` puede llamar `extract_flows_from_pcap(path) -> DataFrame` + `classify_flows(df, persist=True, source=f'api:/upload:{filename}')`
- TestClient tests pueden usar `monkeypatch` sobre `WINNER_PATH` + `persist=True` con `tmp_path` → mismo patrón de aislamiento de 06-02

**No blockers ni concerns carried forward.**

**Phase 6 Success Criterion #1 progreso:** `classify_flows(df)` retorna `list[AlertRecord]` en <segundos ✓ (mock y real via 05-02 winner.pkl cuando existe). Persistencia `data/ids.db` vía 06-01 ✓. Falta 06-03 FastAPI wire para cerrar el gate "upload pcap → alertas en <30s".

## Self-Check

- [x] src/ids/inference.py exists: FOUND
- [x] tests/test_inference.py exists: FOUND
- [x] tests/fixtures/flows.json exists: FOUND
- [x] Commit d6ba7f0 (Task 1 RED): FOUND
- [x] Commit 6d65912 (Task 1 GREEN): FOUND
- [x] Commit 55a4eed (Task 2 RED): FOUND
- [x] Commit 1dc4ae6 (Task 2 GREEN): FOUND
- [x] 31/31 tests passing in tests/test_inference.py
- [x] Full regression: 222 passed + 10 skipped (baseline 191+10, +31 new, 0 regressions)

## Self-Check: PASSED

---
*Phase: 06-despliegue-a-fachada-de-inferencia-api-rest-y-persistencia*
*Completed: 2026-04-19*
