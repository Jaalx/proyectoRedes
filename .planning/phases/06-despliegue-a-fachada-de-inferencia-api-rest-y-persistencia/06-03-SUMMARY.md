---
phase: 06-despliegue-a-fachada-de-inferencia-api-rest-y-persistencia
plan: 03
subsystem: api
tags: [fastapi, pydantic-v2, testclient, cors, lifespan, metrics-parser, tdd]

# Dependency graph
requires:
  - phase: 06-01
    provides: "ids.storage.{init_db, get_connection, list_events, count_events}"
  - phase: 06-02
    provides: "ids.inference.{classify_flows, AlertRecord, _load_winner}"
  - phase: 03-02
    provides: "ids.features.flow_extractor.extract_flows_from_pcap (lazy import)"
  - phase: 05-02
    provides: "docs/model_metrics.md (fuente para GET /metrics, placeholders ok)"
provides:
  - "ids.api.main.app — FastAPI app bindable en 127.0.0.1:8000 (API-07)"
  - "4 endpoints JSON: POST /classify, POST /upload, GET /events, GET /metrics (API-02..05)"
  - "Pydantic v2 schemas: FlowIn, ClassifyRequest, AlertOut, EventOut, EventsPage, MetricsOut, ErrorOut"
  - "ids.api.metrics_parser.parse_model_metrics — regex parser markdown tolerante a placeholders (API-05)"
  - "Startup hook @app.on_event('startup'): init_db + _load_winner preload (API-06 wiring)"
  - "CORS middleware abierto SOLO a http://127.0.0.1:8501 (Streamlit dashboard Phase 7)"
  - "OpenAPI /docs y /openapi.json auto-generados (API-08)"
  - "Global exception handler → JSONResponse con shape ErrorOut"
affects:
  - "07-dashboard (consume los 4 endpoints via httpx DASH-07)"
  - "08-qa (smoke tests end-to-end curl contra los 4 endpoints SC#2/3/5)"

# Tech tracking
tech-stack:
  added:
    - "fastapi==0.136.0 (ya estaba en requirements.txt; primera vez usado)"
    - "uvicorn==0.44.0 (idem; arranque API vía run.py run)"
    - "httpx==0.28.1 → requirements-dev.txt (TestClient dep + futuro dashboard httpx client)"
    - "python-multipart==0.0.20 (dep transitiva de UploadFile; ya en requirements.txt)"
  patterns:
    - "@app.on_event('startup') idempotente + tolerante a falla de preload del modelo"
    - "app.state.{db_path,metrics_path} para inyección de estado en tests (override sin DI boilerplate)"
    - "run_in_threadpool para classify_flows (CPU-bound) — no bloquea event loop async"
    - "Union[ClassifyRequest, list[FlowIn]] — endpoint acepta body con o sin wrapper {flows:[]}"
    - "@lru_cache(maxsize=1) sobre parse_model_metrics para evitar re-lectura del .md por request"
    - "Pattern constraint en Query(...) — validación Literal via regex directa en el decorador"
    - "HTTPException 503 explícito para dep opcional faltante (nfstream) vs 500 opaco"

key-files:
  created:
    - "src/ids/api/__init__.py (24L — docstring arquitectónico)"
    - "src/ids/api/schemas.py (159L — 7 schemas Pydantic v2)"
    - "src/ids/api/metrics_parser.py (140L — regex parser markdown + lru_cache)"
    - "src/ids/api/main.py (355L — app + 4 endpoints + startup + CORS + handler)"
    - "tests/test_api_schemas.py (208L — 29 tests)"
    - "tests/test_api_metrics_parser.py (132L — 6 tests)"
    - "tests/test_api_endpoints.py (388L — 28 tests TestClient)"
  modified:
    - "requirements-dev.txt (+2L — httpx==0.28.1 + comentario)"

key-decisions:
  - "FastAPI + TestClient en vez de httpx+live-uvicorn en tests — TestClient ejerce la ASGI app directo + dispara startup/shutdown hooks al entrar/salir del `with` block; zero coordinación con servidor real; cross-platform determinístico"
  - "Union[ClassifyRequest, list[FlowIn]] en POST /classify — acepta ambos shapes sin forzar migración; dashboard Phase 7 puede usar el shape más limpio (list directo) mientras CLI/curl puede usar el wrapper con segment explícito"
  - "app.state.db_path + app.state.metrics_path — inyección de estado sin FastAPI Dependency Injection boilerplate; TestClient fixture sobrescribe; producción (run.py run) usa defaults de ids.config.DB_PATH y 'docs/model_metrics.md'"
  - "CORS allow_origins=['http://127.0.0.1:8501'] SOLO (no '*') — Streamlit dashboard Phase 7 es el único consumer legítimo del browser; producción-like aunque sea demo académica"
  - "HTTPException(503, ...) explícito cuando nfstream no está importable — gate semántico claro para dev host (vs 500 opaco); el operador sabe 'instalar nfstream' sin leer traceback"
  - "Pattern='^(LAN|WLAN)$' en Query(segment, ...) — validación Literal vía regex en el decorador FastAPI, evita Pydantic model dummy solo para validar query params; 422 automático si no matchea"
  - "run_in_threadpool sobre classify_flows + _query (GET /events) — classify_flows es CPU-bound (predict_proba) + get_connection hace I/O SQLite sync; ejecutar sync en endpoint async bloquea el event loop (pattern documented FastAPI docs)"
  - "parse_model_metrics con @lru_cache(maxsize=1) — docs/model_metrics.md cambia con frecuencia de semanas (una vez por re-evaluación); evita releer el archivo por cada GET /metrics; cache invalidable con cache_clear() en tests"
  - "Exception handler global NO captura HTTPException — FastAPI tiene su own handler para 4xx/5xx con respect del status_code y detail; el handler global solo intercepta excepciones genuinas no-manejadas → 500 + shape ErrorOut"
  - "Rule 1 fix: tests de endpoints NO usan pytest.warns(RuntimeWarning) — el @lru_cache sobre _load_winner hace que el warning del mock fallback se emita UNA vez (durante startup hook del TestClient enter); tests subsecuentes llaman _load_winner() por endpoint y el cache hit NO re-emite el warning. La validación del warning del mock está cubierta en test_inference.py (06-02); aquí validamos endpoint behavior, no warning emission"
  - "MetricsOut con TODOS los campos numéricos Optional — docs/model_metrics.md puede tener placeholders {WINNER_TYPE}/{F1_RF}/... si el notebook 04_evaluation no se corrió (dev host sin venv lab UD); el endpoint responde null en lugar de crashear con 500"
  - "Commits SIN --no-verify — plan 06-03 es Wave 2 (único plan), no hay paralelismo con overlap de archivos; hooks pre-commit corren sin colisión"

patterns-established:
  - "API layer delega 100% a fachada única (ids.inference.classify_flows) — anti-drift paper §VII verificado via test `test_main_imports_classify_flows_from_inference`"
  - "FastAPI app con 4 endpoints thin + startup hook + CORS + exception handler — template reusable para Phase 7 dashboard (httpx client puede asumir este shape)"
  - "Tests TestClient con fixture app_with_tmp_state — override DB + metrics + WINNER_PATH via monkeypatch y app.state; reproducible para cualquier plan que añada endpoints"
  - "Gate 503 explícito para deps opcionales nativas (nfstream) — heredable para otras deps con libs C en Phase 7+"

requirements-completed:
  - API-02
  - API-03
  - API-04
  - API-05
  - API-07
  - API-08

# Metrics
duration: ~8min
completed: 2026-04-19
---

# Phase 6 Plan 03: FastAPI app `src/ids/api/` con 4 endpoints + TestClient Summary

**FastAPI app `src/ids/api/main.py` con 4 endpoints (POST /classify, POST /upload, GET /events, GET /metrics) + startup hook `init_db`+`_load_winner` + CORS solo Streamlit origin + OpenAPI auto en /docs + 63 tests TestClient (sin servidor real). Cierra la Phase 6 con API-02..05/07/08 satisfechos sobre la fachada única de 06-02.**

## Performance

- **Duration:** ~8 min
- **Started:** 2026-04-19T14:38:02Z
- **Completed:** 2026-04-19T14:45:42Z
- **Tasks:** 2 (ambos TDD con ciclos RED/GREEN separados)
- **Files created:** 7 (4 src + 3 tests)
- **Files modified:** 1 (requirements-dev.txt)
- **Lines added:** ~1406 (sin contar este SUMMARY)

## Accomplishments

- **4 endpoints FastAPI operativos**: `POST /classify`, `POST /upload`, `GET /events`, `GET /metrics` — cada uno con response model tipado, status codes documentados y errores HTTP explícitos.
- **OpenAPI /docs funcional** (API-08): visible en `http://127.0.0.1:8000/docs` al arrancar `uvicorn ids.api.main:app`; los 4 endpoints aparecen con sus schemas de request/response.
- **Startup hook idempotente** (API-06 wiring): `@app.on_event("startup")` llama `init_db()` (crea `data/ids.db` WAL) + `_load_winner()` (precalienta cache del modelo). Si el preload falla, loggea warning sin crashear — la carga lazy en primer request aún funciona.
- **CORS restrictivo** a `http://127.0.0.1:8501` solamente (Streamlit dashboard Phase 7) — producción-like, no `*`.
- **Bind 127.0.0.1** verificado (API-07): `run.py run` sigue invocando `uvicorn ids.api.main:app --host 127.0.0.1 --port 8000` — test estático `test_run_py_invokes_uvicorn_with_127_0_0_1` ensures gate preservado.
- **Gate 503 para nfstream**: `POST /upload` con `.pcap` en dev host sin nfstream retorna `503 Service Unavailable` con mensaje claro (no 500 opaco); operador sabe que hay que instalar la dep en el venv lab UD.
- **Parser markdown de `/metrics`**: regex ad-hoc con lru_cache, tolera placeholders `{WINNER_TYPE}` → retorna `null`. El endpoint responde 200 aunque el notebook 04_evaluation no se haya corrido.
- **63 tests nuevos** (29 schemas + 6 parser + 28 endpoints) — **285 passed + 10 skipped** en full regression (baseline 222 + 10; **+63 nuevos, 0 regresiones**).

## Task Commits

Cada task ejecutó TDD RED → GREEN (2 commits por task):

1. **Task 1 RED:** `3460ffa` — test(06-03): add failing tests for ids.api.schemas + metrics_parser
2. **Task 1 GREEN:** `5865542` — feat(06-03): implement ids.api.schemas + metrics_parser (API-05)
3. **Task 2 RED:** `2cad6c9` — test(06-03): add failing tests for FastAPI endpoints with TestClient
4. **Task 2 GREEN:** `87c2912` — feat(06-03): implement FastAPI app with 4 endpoints (API-02..08)

Plan metadata commit: (pendiente tras este SUMMARY)

## Endpoints Overview

### `POST /classify` (API-02)

```bash
curl -X POST http://127.0.0.1:8000/classify \
  -H 'Content-Type: application/json' \
  -d '{"flows": [{"flow_id":"x1","f1":0.95}], "segment":"LAN"}'
```

Response (200):
```json
[
  {"flow_id":"x1","label":"dos","confidence":0.92,"attack_type":"dos",
   "segment":"LAN","risk_level":"alto","timestamp":"2026-04-19T14:45:07Z"}
]
```

Body acepta 2 shapes:
- `ClassifyRequest` wrapper: `{"flows": [...], "segment": "LAN"|"WLAN"}`
- `list[FlowIn]` directo (segment default "LAN")

### `POST /upload` (API-03)

```bash
curl -X POST -F "file=@sample.pcap" -F "segment=WLAN" \
  http://127.0.0.1:8000/upload
```

- `.csv` → `pandas.read_csv` (siempre disponible)
- `.pcap` → `ids.features.extract_flows_from_pcap` (requiere nfstream)
- Sin nfstream: **503** con mensaje claro
- Extensión no soportada: **400**
- `segment` inválido (no `LAN`/`WLAN`): **422**

### `GET /events` (API-04)

```bash
curl "http://127.0.0.1:8000/events?attack_type=dos&segment=LAN&page=1&page_size=50"
```

Response:
```json
{
  "items": [...],
  "total": 42,
  "page": 1,
  "page_size": 50,
  "total_pages": 1
}
```

Filtros: `attack_type`, `segment`, `risk_level`, `date_from`, `date_to`, `run_id`. Pagination: `page >= 1`, `1 <= page_size <= 1000`.

### `GET /metrics` (API-05)

```bash
curl http://127.0.0.1:8000/metrics
```

Response (con `docs/model_metrics.md` populado):
```json
{
  "winner_type": "XGBoost",
  "f1": 0.875, "precision": 0.88, "recall": 0.87,
  "fpr": 0.02, "accuracy": 0.94,
  "source_path": "docs/model_metrics.md"
}
```

Response si el .md aún tiene placeholders (dev host): todos los numéricos → `null`.
Si el archivo no existe: **503** con mensaje informativo.

## Files Created/Modified

### Created

- `src/ids/api/__init__.py` — docstring arquitectónico del submódulo (delegación en classify_flows, anti-drift)
- `src/ids/api/schemas.py` — 7 schemas Pydantic v2 (`FlowIn`, `ClassifyRequest`, `AlertOut`, `EventOut`, `EventsPage`, `MetricsOut`, `ErrorOut`) con Literals LAN/WLAN + bajo/medio/alto/crítico + bounds de confidence/pagination
- `src/ids/api/metrics_parser.py` — `parse_model_metrics(path)` regex markdown con `@lru_cache(maxsize=1)`; helpers `_try_float`, `_extract_winner_type`, `_extract_winner_row_metrics`
- `src/ids/api/main.py` — FastAPI app + 4 endpoints + `@app.on_event("startup")` + CORS middleware + exception handler; `run_in_threadpool(classify_flows, ...)` para delegación async-safe
- `tests/test_api_schemas.py` — 29 tests (4 FlowIn + 3 ClassifyRequest + 14 AlertOut parametrize + 2 EventOut + 2 EventsPage + 3 MetricsOut + 1 extra)
- `tests/test_api_metrics_parser.py` — 6 tests (populated, placeholder, missing, mixed, real docs file, lru_cache)
- `tests/test_api_endpoints.py` — 28 tests TestClient (3 startup/openapi + 6 classify + 4 upload + 10 events + 2 metrics + 1 CORS + 1 run.py + 2 anti-drift)

### Modified

- `requirements-dev.txt` — agrega `httpx==0.28.1` (dep TestClient + futuro dashboard Phase 7)

## Decisions Made

Las 12 decisiones clave están en la frontmatter (`key-decisions`). Resumen de las más importantes:

1. **TestClient en vez de httpx+uvicorn live** — aisla tests del proceso externo, dispara startup/shutdown hooks automáticamente, cross-platform determinístico.
2. **Union[ClassifyRequest, list[FlowIn]]** — endpoint acepta 2 shapes sin breaking change para consumers antiguos.
3. **CORS restrictivo a `http://127.0.0.1:8501`** — Streamlit dashboard Phase 7 es el único origen legítimo.
4. **`app.state.db_path` + `app.state.metrics_path`** — inyección sin DI boilerplate; TestClient fixture sobrescribe; producción usa defaults.
5. **Gate 503 para nfstream** — mensaje claro vs 500 opaco; el dev host sabe qué instalar.
6. **`parse_model_metrics` con lru_cache** — `docs/model_metrics.md` cambia con frecuencia de semanas (no de requests); evita releer por cada GET.
7. **`MetricsOut` Optional[float]** — tolera placeholders → `null` en respuesta; endpoint sirve 200 aunque notebook 04_evaluation no se haya corrido.
8. **`run_in_threadpool` sobre `classify_flows`** — CPU-bound (predict_proba) no bloquea event loop.
9. **Rule 1: quitar `pytest.warns` de tests de endpoints** — `@lru_cache` hace que el warning se emita UNA vez (startup); tests de endpoints validan comportamiento, no emisión de warning (ya cubierto en test_inference.py).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `pytest.warns(RuntimeWarning)` incompatible con `@lru_cache` en `_load_winner`**

- **Found during:** Task 2 GREEN — primera corrida de `test_classify_happy_path` y 9 tests más fallaban con `Failed: DID NOT WARN`.
- **Issue:** El plan especificaba `with pytest.warns(RuntimeWarning): r = client.post("/classify", ...)`. Pero el `@lru_cache(maxsize=1)` sobre `_load_winner` hace que el `RuntimeWarning` del fallback `MockWinnerBundle` se emita UNA sola vez — durante el startup hook al entrar al `TestClient(app)` context manager, NO por request. Los subsecuentes llamados a `_load_winner()` dentro de los endpoints son cache hits que retornan el bundle sin re-emitir el warning. El fixture `app_with_tmp_state` limpia el cache antes del `with TestClient` (para que el startup vea el mock fresh), pero no es posible "enjaular" cada request en su propio `pytest.warns` block porque el warning ya se consumió al entrar al TestClient.
- **Fix:** Eliminar el `with pytest.warns(RuntimeWarning)` de 10 tests de `/classify`, `/upload` y `/events` que dependen de `classify_flows`. El contrato del warning-del-mock ya está cubierto exhaustivamente en `tests/test_inference.py` (06-02, 31 tests). Los tests de endpoints aquí validan **comportamiento del endpoint**, no **emisión de warning**. Documentado inline con docstring en `test_classify_happy_path` para que futuros autores no re-introduzcan el check.
- **Files modified:** `tests/test_api_endpoints.py`
- **Verification:** 28/28 tests verdes tras el fix; full regression 285 passed + 10 skipped sin regresiones.
- **Committed in:** `87c2912` (Task 2 GREEN commit, junto al implement).

---

**Total deviations:** 1 auto-fixed (Rule 1 - Bug de test-design).
**Impact on plan:** Ninguno — el contrato de fallback-mock ya está cubierto en 06-02; los endpoints se validan por comportamiento (status codes + body shape + persistencia DB), que es lo que verdaderamente importa al consumidor.

## Issues Encountered

Ninguno significativo aparte del Rule 1 fix arriba. Los 35 tests de Task 1 (schemas + parser) pasaron al primer intento GREEN sin correcciones.

## User Setup Required

**Ninguno en dev host**:

- FastAPI + Uvicorn + httpx + python-multipart ya estaban en `requirements.txt` (pineados en Phase 1 01-01).
- `httpx` se duplicó en `requirements-dev.txt` como reminder (dep de `fastapi.testclient.TestClient` y futura dep de `dashboard/api_client.py` en Phase 7).
- `data/ids.db` se crea al primer `uvicorn ids.api.main:app` (startup hook). Zero configuración manual.

**En lab UD (Windows)**: el arranque `python run.py run` funciona idéntico — `--host 127.0.0.1` es firewall-safe (no triggera prompt de Windows Defender), `--port 8000` es el default del proyecto.

## Next Phase Readiness

**Phase 7 (Dashboard Streamlit) puede empezar inmediatamente:**

- `dashboard/api_client.py::IDSClient` puede consumir los 4 endpoints vía `httpx.Client(base_url='http://127.0.0.1:8000')`
- El shape JSON de cada respuesta está estable y auto-documentado en `/openapi.json`
- CORS ya permite `http://127.0.0.1:8501` (Streamlit default port) — zero configuración extra
- El dashboard NO debe importar `ids.inference` directamente (gate DASH arquitectónico del ROADMAP); toda comunicación va via API

**Phase 8 (QA) smoke tests preparados:**

- `pytest tests/test_api_endpoints.py -v` es el smoke test end-to-end (28 tests, <1s)
- `curl` commands documentados en la sección "Endpoints Overview" arriba son el smoke manual
- Bind 127.0.0.1 verificado evita el failure mode "firewall Windows bloquea el puerto" del Phase 8 goal

**Smoke test live** (ejecutado durante GREEN Task 2):

```bash
PYTHONPATH=src python -m uvicorn ids.api.main:app --host 127.0.0.1 --port 8765 &
curl http://127.0.0.1:8765/docs                              # → HTTP 200 (Swagger UI)
curl http://127.0.0.1:8765/openapi.json                      # → 4 endpoints listados
curl http://127.0.0.1:8765/events                            # → total=0, items=[]
curl -X POST http://127.0.0.1:8765/classify \
  -H 'Content-Type: application/json' \
  -d @tests/fixtures/flows.json                              # → 2 AlertOut
curl http://127.0.0.1:8765/metrics                           # → placeholders null
curl 'http://127.0.0.1:8765/events?page=1&page_size=50'     # → total=3 (post-classify)
```

Todos los endpoints respondieron según contrato. OpenAPI lista los 4 paths.

## Blockers / Concerns

**Ninguno.**

**Phase 6 Success Criteria del ROADMAP — TODOS satisfechos al cierre de este plan:**

- ✅ SC#1 `pytest tests/test_inference.py` — satisfecho en 06-02 (31 tests)
- ✅ SC#2 `uvicorn ids.api.main:app --host 127.0.0.1 --port 8000` arranca + /docs expone OpenAPI — verificado en smoke test live + tests `test_openapi_docs_available` y `test_openapi_schema_lists_four_endpoints`
- ✅ SC#3 `curl POST /classify` retorna alertas + `curl POST /upload` procesa — verificado en smoke test live (POST /classify retornó 2 AlertOut) + tests `test_classify_happy_path` y `test_upload_csv_happy_path`
- ✅ SC#4 `PRAGMA journal_mode` = wal + 3 tablas — satisfecho en 06-01
- ✅ SC#5 `curl GET /events?attack_type=DoS&segment=LAN&page=1` + `curl GET /metrics` — verificado en smoke test live (GET /events total=3 + GET /metrics retornó json estructurado) + tests `test_events_filter_by_*` y `test_metrics_returns_parsed`

## Self-Check

### Archivos

- ✅ FOUND: `src/ids/api/__init__.py`
- ✅ FOUND: `src/ids/api/schemas.py`
- ✅ FOUND: `src/ids/api/metrics_parser.py`
- ✅ FOUND: `src/ids/api/main.py`
- ✅ FOUND: `tests/test_api_schemas.py`
- ✅ FOUND: `tests/test_api_metrics_parser.py`
- ✅ FOUND: `tests/test_api_endpoints.py`
- ✅ FOUND: `requirements-dev.txt` (modified, contiene `httpx==0.28.1`)

### Commits

- ✅ FOUND: `3460ffa` (Task 1 RED)
- ✅ FOUND: `5865542` (Task 1 GREEN)
- ✅ FOUND: `2cad6c9` (Task 2 RED)
- ✅ FOUND: `87c2912` (Task 2 GREEN)

### Verification

- ✅ `PYTHONPATH=src python -m pytest tests/test_api_*.py -v` → 63 passed
- ✅ `PYTHONPATH=src python -m pytest -q` → 285 passed + 10 skipped (0 regresiones; baseline 222+10)
- ✅ Smoke test live: `uvicorn ids.api.main:app --host 127.0.0.1 --port 8765` + 6 `curl` calls → todos respondieron según contrato
- ✅ OpenAPI `/docs` → HTTP 200 con Swagger UI
- ✅ `/openapi.json` lista los 4 paths: `/classify`, `/events`, `/metrics`, `/upload`
- ✅ CORS preflight desde `http://127.0.0.1:8501` → `Access-Control-Allow-Origin` header set

## Self-Check: PASSED

---
*Phase: 06-despliegue-a-fachada-de-inferencia-api-rest-y-persistencia*
*Plan: 03*
*Completed: 2026-04-19*
