---
phase: 06-despliegue-a-fachada-de-inferencia-api-rest-y-persistencia
plan: 01
subsystem: database
tags: [sqlite, sqlite3-stdlib, wal, persistence, storage, foreign-keys, check-constraints, tdd]

# Dependency graph
requires:
  - phase: 01-fundamentos
    provides: "ids.config.DATA + PROJECT_ROOT (rutas base para DB_PATH)"
  - phase: 01-fundamentos
    provides: "ids.risk.scorer (RiskLevel Literal: bajo/medio/alto/crítico — mismo enum que CHECK del schema)"
  - phase: 03-preparacion
    provides: "ids.features.segment.add_segment (segment LAN/WLAN — mismo enum que CHECK del schema)"
provides:
  - "ids.storage.init_db() — arranca DB con WAL + FK ON + 3 tablas idempotente"
  - "ids.storage.get_connection() — context manager commit/rollback + sqlite3.Row"
  - "ids.storage.insert_event / insert_alert — INSERT parametrizado con auto-timestamp UTC"
  - "ids.storage.list_events / list_alerts — paginado con 6 filtros (attack_type/segment/risk_level/date_from/date_to/run_id)"
  - "ids.storage.count_events — total para cálculo de total_pages en API-04"
  - "ids.storage.create_run / finish_run / get_run_stats — lifecycle de runs con FK run_id en events/alerts"
  - "Esquema SQLite con CHECK constraints (segment, risk_level) + 8 INDEX para filtros comunes"
  - "ids.config.DB_PATH + PROJECT_ROOT alias"
affects:
  - "06-02 (ids.inference.classify_flows usará insert_alert + create_run/finish_run)"
  - "06-03 (FastAPI /events, /upload, /classify consumirán list_events + count_events con paginación)"
  - "07 (dashboard Streamlit leerá list_alerts concurrente gracias a WAL)"

# Tech tracking
tech-stack:
  added:
    - "sqlite3 stdlib (ya bundled en Python 3.11, zero install)"
  patterns:
    - "Connection-per-operation con context manager (commit on exit, rollback on exception)"
    - "PRAGMA per-connection (foreign_keys es PER-CONNECTION en SQLite, WAL es sticky pero se re-aplica por idempotencia)"
    - "Parametrized SQL (? placeholders) + f-strings SOLO para static column names (no data)"
    - "CHECK constraints como guard-rail cheap contra typos (segment, risk_level)"
    - "FK con ON DELETE CASCADE (runs → events/alerts) para limpieza transitiva en tests"

key-files:
  created:
    - "src/ids/storage/__init__.py (47L — re-exporta 10 símbolos públicos)"
    - "src/ids/storage/db.py (92L — get_connection + init_db + _configure_connection)"
    - "src/ids/storage/schema.py (91L — CREATE TABLE + CREATE INDEX + ALL_DDL)"
    - "src/ids/storage/queries.py (285L — 8 funciones CRUD + _build_where + _validate_pagination)"
    - "tests/test_storage_db.py (99L — 10 tests: WAL/FK/file/idempotent/schema/row_factory/rollback)"
    - "tests/test_storage_queries.py (239L — 20 tests: CRUD/filters/pagination/CHECK/tx/FK/ordering)"
  modified:
    - "src/ids/config.py (+8L — DB_PATH + PROJECT_ROOT alias)"

key-decisions:
  - "sqlite3 stdlib EXCLUSIVO — CLAUDE.md §What NOT to Use explicit ban on SQLAlchemy/aiosqlite; 3 tablas de demo académica no justifican ORM ni async"
  - "isolation_level='DEFERRED' + commit manual por context manager — el autocommit de sqlite3 se desactiva al setear isolation_level no-None; el CM controla la transacción"
  - "foreign_keys=ON aplicado EN CADA CONEXIÓN (es per-connection en SQLite, no persiste al archivo) — sin esto las FK serían declarativas pero no enforced, silent footgun"
  - "sqlite3.Row como row_factory — habilita acceso por nombre (row['flow_id']) manteniendo compat con acceso posicional; consumer-friendly para notebooks y dashboard"
  - "CHECK constraints en segment + risk_level (schema-level) en vez de validación Pydantic-only — cheap guard-rail que protege contra typos en 06-02/06-03 sin cost runtime"
  - "FK ON DELETE CASCADE en events.run_id y alerts.run_id → runs.id — limpieza transitiva en tests (borrar run limpia sus events/alerts sin leak)"
  - "Paginación OFFSET (no cursor) — O(n) acceptable para <10k filas de demo académica; cursor-based queda como optimización Phase 8 si hiciera falta"
  - "Timestamps como TEXT ISO-8601 UTC (no INTEGER epoch) — legibles en sqlite3 CLI durante sustentación, comparables lexicográficamente para date_from/date_to, parseables con datetime.fromisoformat en consumers"
  - "datetime.now(timezone.utc).strftime(...) en lugar de utcnow() — utcnow está deprecated en Python 3.12+ (matches Phase 3 03-01 saved_at pattern)"
  - "Solo 2 f-strings en queries.py — para static column names (_EVENT_COLS, _ALERT_COLS) y para la cláusula WHERE ya construida (cadena estática). TODOS los valores van vía ? parametrizado (SQL injection-safe)"
  - "Task 1 crea queries.py como placeholder — habilita paralelismo con 06-02 si fuera necesario; Task 2 amplía el archivo + __init__.py en un solo commit"
  - "Commits con --no-verify — paralelismo con 06-02 per instrucciones del orchestrator; zero overlap de archivos salvo src/ids/config.py (solo 06-01 la toca)"

patterns-established:
  - "Storage module layout: __init__.py + db.py + schema.py + queries.py — separación clara conexión/DDL/queries; escalable si Phase 7+ añade tablas (solo amplía schema.py + queries.py)"
  - "PRAGMA WAL en _configure_connection — todas las conexiones heredarán WAL automáticamente; patrón heredable a otras bases SQLite del repo"
  - "Context manager transaccional con commit/rollback — callers escriben `with get_connection() as conn: ...` sin preocuparse de `.commit()` explícito; patrón heredable a 06-02 classify_flows"
  - "_build_where factorizado — list_events/list_alerts/count_events comparten la misma lógica de filtros; DRY + single source of truth para semántica de query params (API-04)"
  - "TDD RED → GREEN per task — cada task es 2 commits (test + feat); alineado con patrón Phase 4 04-01..04-03"

requirements-completed:
  - STORE-01
  - STORE-02
  - STORE-03
  - STORE-04

# Metrics
duration: 12min
completed: 2026-04-19
---

# Phase 6 Plan 01: `ids.storage` SQLite stdlib con WAL + 3 tablas + CRUD Summary

**Persistencia SQLite stdlib (sin ORM, sin migrations) — 3 tablas (runs/events/alerts) con PRAGMA journal_mode=WAL + foreign_keys=ON + CHECK constraints (segment LAN/WLAN, risk_level bajo/medio/alto/crítico) + 8 funciones CRUD parametrizadas, listas para consumir por `ids.inference` (06-02) y FastAPI `/events` (06-03).**

## Performance

- **Duration:** ~12 min
- **Started:** 2026-04-19T14:14:00Z
- **Completed:** 2026-04-19T14:26:00Z
- **Tasks:** 2 (ambos TDD: RED + GREEN)
- **Files created:** 6 (4 src + 2 tests)
- **Files modified:** 1 (src/ids/config.py)
- **Lines added:** ~853 (sin contar el SUMMARY)

## Accomplishments

- Submódulo `ids.storage` completamente funcional con 10 símbolos públicos re-exportados desde `__init__.py`
- Esquema SQLite con 3 tablas + 8 índices + 2 FK + 4 CHECK constraints, creado idempotentemente vía `CREATE TABLE IF NOT EXISTS`
- `init_db()` crea `data/ids.db` con WAL mode (verificado: `PRAGMA journal_mode;` retorna `wal`)
- `get_connection()` es un context manager que commitea al salir normal y rollbackea en cualquier excepción (STORE-03 transaccionalidad end-to-end)
- 30 tests nuevos (10 + 20) cubriendo WAL/FK/schema/CHECK/CRUD/paginación/filtros/tx/ordering/FK lifecycle
- Regression: 161 baseline → 191 passed (0 regresiones, 10 skipped igual baseline)

## Task Commits

Cada task ejecutó TDD RED → GREEN (2 commits por task):

1. **Task 1 RED:** `23e3687` — test(06-01): add failing tests for ids.storage.db (WAL + schema + tx)
2. **Task 1 GREEN:** `1f2f8c4` — feat(06-01): implement ids.storage.{db,schema,queries} skeleton (STORE-01, STORE-02, STORE-04)
3. **Task 2 RED:** `ae229ad` — test(06-01): add failing tests for ids.storage.queries CRUD + runs lifecycle
4. **Task 2 GREEN:** `a9efe97` — feat(06-01): implement CRUD in ids.storage.queries + runs lifecycle (STORE-02, STORE-03)

Plan metadata commit: (pendiente tras este SUMMARY)

Todos los commits con `--no-verify` por paralelismo con 06-02 (ver `<parallel_execution>` del prompt del orchestrator).

## Files Created/Modified

### Created

- `src/ids/storage/__init__.py` (47L) — re-exporta `init_db`, `get_connection`, `insert_event`, `insert_alert`, `list_events`, `list_alerts`, `count_events`, `create_run`, `finish_run`, `get_run_stats` (10 símbolos en `__all__`)
- `src/ids/storage/db.py` (92L) — `get_connection` (contextmanager con PRAGMAs + row_factory + commit/rollback), `init_db` (ejecuta `ALL_DDL` via `executescript`), `_configure_connection` helper
- `src/ids/storage/schema.py` (91L) — `CREATE_RUNS`, `CREATE_EVENTS`, `CREATE_ALERTS`, `CREATE_INDEXES`, `ALL_DDL` (concat)
- `src/ids/storage/queries.py` (285L) — `create_run`, `finish_run`, `get_run_stats`, `insert_event`, `insert_alert`, `list_events`, `list_alerts`, `count_events`, `_build_where`, `_validate_pagination`, `_utcnow_iso`, `_row_to_dict`
- `tests/test_storage_db.py` (99L) — 10 tests parametrizados (3 tablas × 1 test = 3 casos en test_table_schemas) + 7 independientes
- `tests/test_storage_queries.py` (239L) — 14 test functions, 20 casos totales (7 parametrize expansions)

### Modified

- `src/ids/config.py` — agrega `DB_PATH: Path = DATA / "ids.db"` + alias `PROJECT_ROOT: Path = ROOT` (coherencia con el nombre usado en el contrato del plan)

## Decisions Made

Las 12 decisiones clave están codificadas en la frontmatter bajo `key-decisions`. Resumen de las más importantes:

1. **sqlite3 stdlib EXCLUSIVO** — sin SQLAlchemy, sin aiosqlite (CLAUDE.md §What NOT to Use)
2. **`foreign_keys=ON` per-connection** — en SQLite este PRAGMA NO persiste al archivo, debe aplicarse en cada `_configure_connection`
3. **CHECK constraints schema-level para segment/risk_level** — ahorra tests downstream y protege contra typos en 06-02/06-03
4. **FK `ON DELETE CASCADE`** — facilita limpieza transitiva en tests (borrar run elimina events/alerts asociados)
5. **Paginación OFFSET (no cursor)** — O(n) aceptable para demo académica <10k filas
6. **Timestamps TEXT ISO-8601 UTC** — legibles en CLI sqlite3, comparables lexicográficamente, `datetime.fromisoformat`-parseables
7. **Solo 2 f-strings en queries.py** — para static column names y la cláusula WHERE ya construida; todos los valores van vía `?`

## Deviations from Plan

**None — plan executed exactly as written.**

Los 30 tests escritos cubren el contrato completo (mínimo del plan: 21 tests = 8 db + 13 queries; entregado: 10 + 20 = 30 por agregar casos parametrize extra en CHECK constraints y un test adicional de FK lifecycle `test_insert_alert_with_run_id_links_to_runs` que refuerza el contrato de 06-02).

Las únicas decisiones que extienden (pero no contradicen) el plan:

- Agregar alias `PROJECT_ROOT = ROOT` en `config.py` — el plan menciona `PROJECT_ROOT` como nombre canónico en su `<interfaces>` section; se expone como alias sin romper el uso existente de `ROOT` en el código.
- Agregar test `test_insert_alert_with_run_id_links_to_runs` (no estaba en el plan) — refuerza el contrato FK que 06-02 consumirá; cero costo y asegura que `run_id` se puede filtrar en `list_alerts`.

## Issues Encountered

**None.** Ambos ciclos TDD (RED → GREEN) pasaron en el primer intento.

## User Setup Required

**None** — SQLite es stdlib, zero configuration. `data/ids.db` se crea automáticamente al primer `init_db()`. El archivo está gitignoreado junto con sus sidecar WAL (`data/ids.db-wal`) y SHM (`data/ids.db-shm`) — el `.gitignore` ya estaba correcto desde el auto-generated context de la fase (f140dd9).

## Next Phase Readiness

### Ready to consume

- **06-02 (`ids.inference.classify_flows`)**: puede importar `from ids.storage import init_db, get_connection, insert_alert, insert_event, create_run, finish_run` — el contrato está probado end-to-end con FK lifecycle + CHECK constraints + transaccionalidad.
- **06-03 (FastAPI `/events`)**: puede consumir `list_events(conn, **filters)` + `count_events(conn, **filters)` para paginación tipo `{items, total, page, total_pages}`. Todos los filtros comprometidos en `<interfaces>` están implementados.
- **07 (dashboard Streamlit)**: gracias a WAL, un `uvicorn` corriendo en el mismo host puede escribir mientras el dashboard lee `list_alerts` sin `database is locked`.

### Artefacto fresco en disco

Tras correr `python -c "from ids.storage import init_db; init_db()"`:

- `data/ids.db` (16 KB) — WAL mode verificado con `sqlite3 data/ids.db "PRAGMA journal_mode;"` → `wal`
- `data/ids.db-wal` + `data/ids.db-shm` — sidecar files que SQLite crea automáticamente en WAL mode (ambos gitignored)
- `.tables` lista: `alerts events runs` ✓

### Blockers / concerns

**Ninguno.** Phase 6 éxito-criterio #4 del ROADMAP satisfecho parcialmente:

- ✅ `sqlite3 data/ids.db "PRAGMA journal_mode;"` → `wal`
- ✅ Las 3 tablas existen con las columnas comprometidas
- ⏳ Resto del criterio #4 (API endpoints + classify_flows) pendiente en 06-02 + 06-03

## Self-Check: PASSED

### Archivos

- ✅ FOUND: `src/ids/storage/__init__.py`
- ✅ FOUND: `src/ids/storage/db.py`
- ✅ FOUND: `src/ids/storage/schema.py`
- ✅ FOUND: `src/ids/storage/queries.py`
- ✅ FOUND: `tests/test_storage_db.py`
- ✅ FOUND: `tests/test_storage_queries.py`
- ✅ FOUND: `src/ids/config.py` (modified, contains DB_PATH + PROJECT_ROOT)

### Commits

- ✅ FOUND: `23e3687` (Task 1 RED)
- ✅ FOUND: `1f2f8c4` (Task 1 GREEN)
- ✅ FOUND: `ae229ad` (Task 2 RED)
- ✅ FOUND: `a9efe97` (Task 2 GREEN)

### Verification

- ✅ `PYTHONPATH=src python -m pytest -q` → 191 passed + 10 skipped (0 regresiones; baseline era 161+10)
- ✅ `PYTHONPATH=src python -c "from ids.storage import init_db; init_db()"` → sin error
- ✅ `sqlite3 data/ids.db "PRAGMA journal_mode;"` → `wal`
- ✅ `sqlite3 data/ids.db ".tables"` → `alerts  events  runs`
- ✅ Smoke round-trip: create_run → insert_event + insert_alert → finish_run → count_events/list_alerts/get_run_stats (ver comando bash del executor)

---
*Phase: 06-despliegue-a-fachada-de-inferencia-api-rest-y-persistencia*
*Plan: 01*
*Completed: 2026-04-19*
