# Phase 6: Despliegue A — Fachada de Inferencia, API REST, Persistencia - Context

**Gathered:** 2026-04-19
**Status:** Ready for planning
**Mode:** Auto-generated (autonomous chain)

<domain>
## Phase Boundary

Backend de Despliegue (CRISP-DM Fase 6, parte A). Entrega:

1. **`src/ids/inference.py::classify_flows(df) → list[AlertRecord]`** — ÚNICA fachada que orquesta features → preprocess → model → risk → storage. Llamada tanto por API como por notebooks (anti-drift crítico, paper Sección VII).
2. **FastAPI app** en `src/ids/api/main.py` con 4 endpoints:
   - `POST /classify` (JSON con flujos) → alerts
   - `POST /upload` (multipart .pcap) → alerts (usa `ids.features.extract_flows_from_pcap`)
   - `GET /events` → historial paginado desde SQLite con filtros (attack_type, segment, page)
   - `GET /metrics` → métricas del ganador leídas de `docs/model_metrics.md`
3. **Model cache**: `@lru_cache` o singleton lifespan event — modelo cargado UNA sola vez al startup
4. **Bind default 127.0.0.1:8000** — previene bloqueos firewall Windows lab
5. **SQLite** con `PRAGMA journal_mode=WAL` — previene `database is locked` durante demo concurrente
6. **Tables:** `events`, `alerts`, `runs` con schema comprometido (timestamp, src_ip, dst_ip, flow_id, predicted_class, confidence, risk_level, attack_type, segment)

**No entrega:** Dashboard (Phase 7), QA/reproducibility (Phase 8).
</domain>

<decisions>
## Implementation Decisions — Claude's Discretion

### Submódulo `src/ids/storage/`

```
src/ids/storage/
    __init__.py              # Re-exporta: init_db, insert_event, insert_alert, list_events, get_run_stats
    db.py                    # connection manager, PRAGMA journal_mode=WAL + foreign_keys=ON
    schema.py                # SQL CREATE TABLE statements para events, alerts, runs
    queries.py               # insert/select funciones parametrizadas (no SQLAlchemy; stdlib sqlite3 per CLAUDE.md)
```

### Pydantic schemas `src/ids/api/schemas.py`

```python
class FlowIn(BaseModel): ...  # input de /classify
class AlertRecord(BaseModel):
    flow_id: str
    label: str
    confidence: float
    attack_type: str
    segment: Literal["LAN", "WLAN"]
    risk_level: Literal["bajo", "medio", "alto", "crítico"] | None
    timestamp: datetime
class EventFilter(BaseModel): ...  # query params de /events
class MetricsOut(BaseModel): ...   # /metrics response
```

### `src/ids/inference.py`

```python
from functools import lru_cache
from ids.models.bundle import load_model_bundle
from ids.risk.scorer import score
from ids.storage.queries import insert_alert
from ids.features.segment import add_segment

@lru_cache(maxsize=1)
def _load_winner():
    return load_model_bundle(Path("data/models/winner.pkl"))

def classify_flows(df: pd.DataFrame, persist: bool = True, segment: str = "LAN") -> list[AlertRecord]:
    bundle = _load_winner()
    X = df[bundle["feature_names"]]
    # pipeline[:-2] para saltar SMOTE + encoder en predict
    probs = bundle["model"].predict_proba(X)
    preds = bundle["model"].predict(X)
    records = []
    for flow, pred, prob in zip(df.itertuples(), preds, probs):
        confidence = float(prob.max())
        label = bundle["label_encoder"].inverse_transform([pred])[0]
        risk = score(label, confidence, attack_type=label)
        if risk is None:  # benign → no alerta
            continue
        record = AlertRecord(
            flow_id=flow.flow_id, label=label, confidence=confidence,
            attack_type=label, segment=segment, risk_level=risk,
            timestamp=datetime.utcnow(),
        )
        if persist:
            insert_alert(record)
        records.append(record)
    return records
```

Fallback si `winner.pkl` no existe (típico en dev host sin entrenamiento): usar `MockWinnerBundle` que retorna predicciones determinísticas sobre columnas de feature_names. Test-friendly.

### FastAPI app

```python
# src/ids/api/main.py
from fastapi import FastAPI, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="IDS - ProyectoRedes", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:8501"])

@app.on_event("startup")
async def startup():
    init_db()  # crea tablas si no existen
    _load_winner()  # pre-calienta el cache

@app.post("/classify")
async def classify(flows: list[FlowIn]) -> list[AlertRecord]: ...
@app.post("/upload")
async def upload(file: UploadFile) -> list[AlertRecord]: ...
@app.get("/events")
async def events(attack_type: str | None = None, segment: str | None = None, page: int = 1): ...
@app.get("/metrics")
async def metrics() -> MetricsOut: ...
```

### Runtime gates

- Tests usan FastAPI `TestClient` (no requiere servidor corriendo)
- `@skip_if_no_winner_pkl` — tests que requieren modelo entrenado (dev host sin dataset)
- `@skip_if_no_pandas` — tests de /classify que requieren pandas

### Cross-platform

- SQLite es cross-platform nativo
- FastAPI funciona idéntico Windows/Mac
- pathlib para rutas a `data/ids.db`
- Port 8000 binding a 127.0.0.1 solamente

### Scripts/runners

- `run.py run` ya existe de Phase 1 — debe delegar a `uvicorn src.ids.api.main:app --host 127.0.0.1 --port 8000`
</decisions>

<canonical_refs>
- Paper IEEE §IV (arquitectura), §VII (integración)
- REQUIREMENTS.md (API-01..05, STORAGE-01..03, INFER-01..02)
- src/ids/models/__init__.py (load_model_bundle)
- src/ids/risk/scorer.py (score function)
- src/ids/features/__init__.py (extract_flows_from_pcap, add_segment)
- src/ids/eda/__init__.py (drop_leakage_features)
</canonical_refs>

<specifics>
- SQLite schema con FK de alerts → runs para auditar qué run produjo qué alerta
- `/events` con paginación tamaño 50 default
- `/metrics` lee archivo `docs/model_metrics.md` y parsea la tabla markdown (sin dep externa)
- Uvicorn arranca con `--reload=False` en producción
- Log startup debe imprimir "Model loaded from data/models/winner.pkl" o "Fallback mock winner loaded" si falta
</specifics>

<deferred>
- Auth (JWT, API key) → fuera del scope académico
- Rate limiting → fuera del scope
- WebSocket streaming → fuera del scope (alcance batch)
- Docker → constraint explícita del proyecto (no Docker)
</deferred>

---

*Phase: 06-despliegue-a-fachada-de-inferencia-api-rest-y-persistencia*
