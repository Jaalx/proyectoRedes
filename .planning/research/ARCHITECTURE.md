# Architecture Research

**Domain:** Academic ML-based Network Intrusion Detection System (NIDS) for LAN/WLAN — batch `.pcap`/CSV ingestion, offline-trained classifier, FastAPI + Streamlit demo, SQLite persistence.
**Researched:** 2026-04-18
**Confidence:** HIGH

## Executive Summary

The paper proposes three layers (captura → procesamiento+IA → presentación). That abstraction is correct for a reference architecture but under-specifies the *code* organization. This document refines it into a concrete, single-repo, `pip install`-friendly layout with six concrete modules (`features`, `models`, `risk`, `storage`, `api`, `dashboard`) plus a `notebooks/` tree for the CRISP-DM phases 2-5. The repo is a standard `src/`-layout Python package so the same `ids.inference.classify_flow()` function is callable from a notebook, the FastAPI endpoint, and (optionally) directly from Streamlit.

**Key recommendation (Streamlit ↔ FastAPI):** for the academic demo, **run them as two separate local processes and have Streamlit talk to FastAPI over HTTP (`http://localhost:8000`)**. Rationale below in "Integration Points". The cost is a second `uvicorn` process launched from a `Makefile`/`run.py` helper; the benefit is that the architecture in the code matches the architecture in the paper (Figure 2 shows `API REST` and `Dashboard` as two distinct boxes), and the student can demo `curl`-ing the API during sustentación without touching the dashboard.

## Validation of the Paper's 3-Layer Architecture

| Paper layer | Verdict | Refinement for code |
|-------------|---------|---------------------|
| **Capa de captura** (sniffers + CICIDS2017) | Valid as a conceptual layer, but **belongs outside the web app**. Sniffers (`tcpdump`, `Wireshark`) run on the lab equipment, not inside the Python package. The web app's "capture layer" is reduced to **`.pcap`/CSV upload** + **feature extraction**. | Collapse into an `ingestion/` + `features/` module that owns parsing uploads and turning packets/flows into the 80-feature vector that matches CICIDS2017. |
| **Capa de procesamiento + IA** | Valid. Three sub-components (preprocesamiento, motor ML, clasificador de riesgo) map cleanly to three code modules. | Split into `preprocess/` (pipeline.pkl with scaler + encoders), `models/` (loader + `predict()` wrapper around the `.pkl`), and `risk/` (rule-based scoring that turns `(label, confidence, attack_type)` into `{bajo, medio, alto, crítico}`). |
| **Capa de presentación** (API + Dashboard) | Valid and well-scoped. Two processes, clean separation. | Keep as two entry points: `src/ids/api/main.py` (FastAPI) and `dashboard/app.py` (Streamlit). Add a `storage/` module shared by both so SQLite writes happen in the API and SQLite reads serve both API history endpoints and the Streamlit history view. |

**Refinement summary:** the paper's three layers become **six code modules** plus two entry points. This is still three logical layers, just decomposed to the granularity a Python package needs.

## System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                     PRESENTATION (2 processes)                        │
│  ┌─────────────────────────────┐    ┌──────────────────────────────┐ │
│  │   Streamlit Dashboard        │    │   FastAPI REST API           │ │
│  │   `streamlit run app.py`     │───▶│   `uvicorn ids.api.main:app` │ │
│  │   port 8501                  │HTTP│   port 8000                  │ │
│  │   - Upload .pcap / CSV       │    │   - POST /classify (batch)   │ │
│  │   - Alert table              │    │   - POST /upload (pcap/csv)  │ │
│  │   - Charts (Plotly/Altair)   │    │   - GET  /events (history)   │ │
│  │   - Filters (LAN/WLAN/type)  │    │   - GET  /metrics            │ │
│  └─────────────────────────────┘    └──────────┬───────────────────┘ │
├──────────────────────────────────────────────────┼────────────────────┤
│                 PROCESSING + IA (library)        ▼                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────┐ │
│  │  ingestion/  │──▶│   features/  │──▶│  preprocess/ │──▶│ models/  │ │
│  │ pcap/csv →   │  │ flow extract │  │ scaler,      │  │ RF/XGB/AE│ │
│  │ DataFrame    │  │ (CICFlow-    │  │ encoders     │  │ .predict │ │
│  │              │  │  Meter-py)   │  │ (pipeline.pkl)│  │          │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └─────┬────┘ │
│                                                              ▼       │
│                                                        ┌──────────┐  │
│                                                        │  risk/   │  │
│                                                        │ score →  │  │
│                                                        │ bajo/…/  │  │
│                                                        │ crítico  │  │
│                                                        └─────┬────┘  │
├──────────────────────────────────────────────────────────────┼───────┤
│                          STORAGE                             ▼        │
│  ┌───────────────────────────────────────────────────────────────┐   │
│  │   SQLite (data/ids.db) via SQLAlchemy                          │   │
│  │   tables: events, alerts, runs (training metadata)             │   │
│  └───────────────────────────────────────────────────────────────┘   │
├──────────────────────────────────────────────────────────────────────┤
│                    OFFLINE (notebooks + scripts)                      │
│  notebooks/01_eda → 02_prep → 03_train → 04_eval → models/*.pkl      │
│  (CRISP-DM fases 2-5; no se ejecuta en runtime de la app)            │
└──────────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| `ids.ingestion` | Accept a file path or upload, detect format (`.pcap` vs `.csv`), return a pandas `DataFrame` of raw flows | `scapy`/`pyshark` for pcap, `pandas.read_csv` for CSV, dispatcher function `load_flows(path) -> DataFrame` |
| `ids.features` | Turn raw packets/flows into the CICIDS2017-compatible 80-feature vector | Wrap `cicflowmeter` (Python port of CICFlowMeter) for `.pcap`; pass-through for CICIDS CSVs that already have features |
| `ids.preprocess` | Apply the trained pipeline (Min-Max scaler, categorical encoders, feature selector). **Never re-fit at inference time.** | `scikit-learn` `Pipeline` serialized to `models/preprocess.pkl` — loaded once at API startup |
| `ids.models` | Load the winning `.pkl`, expose `predict(X) -> (labels, probs, attack_type)` | Thin wrapper; `joblib.load()` at startup, cache in module-level singleton |
| `ids.risk` | Map `(label, confidence, attack_type, segment)` → `{bajo, medio, alto, crítico}` | Pure-Python rule table (see Pattern 3 below). No ML; deterministic, testable. |
| `ids.storage` | Persist events/alerts to SQLite; read history for dashboard | SQLAlchemy 2.0 ORM; single `Database` class with `log_alert()`, `query_events(filters)` methods |
| `ids.api` | HTTP surface over the inference pipeline | FastAPI app with routers `classify.py`, `upload.py`, `events.py`, `metrics.py` |
| `dashboard` | Operator-facing UI | Streamlit script(s); calls FastAPI via `requests`/`httpx` — does **not** import `ids.models` directly (see rationale below) |
| `notebooks/` | CRISP-DM phases 2-5 artifacts | Jupyter; imports from `ids.*` for any reusable logic (feature extraction, scoring) |

## Recommended Project Structure

```
ProyectoRedes/
├── 20202020028_EntregaNo3 (1).pdf     # Paper IEEE — NO MODIFICAR
├── README.md                          # Instalación + demo en español
├── Makefile                           # make setup / make train / make run / make test
├── pyproject.toml                     # paquete `ids` (src-layout, PEP 621)
├── requirements.txt                   # Locked deps for lab Windows PCs
├── requirements-dev.txt               # pytest, jupyter, ruff
├── .env.example                       # DB_PATH, API_URL, MODEL_PATH
├── run.py                             # Opcional: launcher que arranca API + dashboard juntos
│
├── src/
│   └── ids/                           # Paquete instalable (pip install -e .)
│       ├── __init__.py
│       ├── config.py                  # Pydantic Settings: paths, puertos, DB
│       │
│       ├── ingestion/
│       │   ├── __init__.py
│       │   ├── pcap_loader.py         # .pcap → DataFrame (usa cicflowmeter)
│       │   └── csv_loader.py          # CICIDS2017 CSV → DataFrame
│       │
│       ├── features/
│       │   ├── __init__.py
│       │   ├── flow_extractor.py      # 80 features CICIDS-compatible
│       │   └── wlan_features.py       # RSSI, deauth count, mgmt frame rate (propios)
│       │
│       ├── preprocess/
│       │   ├── __init__.py
│       │   ├── pipeline.py            # build_pipeline() para training
│       │   └── transform.py           # apply_pipeline(df, pipeline_pkl)
│       │
│       ├── models/
│       │   ├── __init__.py
│       │   ├── registry.py            # load_model(name) con cache
│       │   ├── random_forest.py       # train_rf(X, y) — usado por notebook
│       │   ├── xgboost_model.py
│       │   └── autoencoder.py
│       │
│       ├── risk/
│       │   ├── __init__.py
│       │   └── scorer.py              # score(label, confidence, attack_type) → nivel
│       │
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── database.py            # engine, session_maker
│       │   ├── models.py              # ORM: Event, Alert, Run
│       │   └── repositories.py        # CRUD por tipo
│       │
│       ├── inference.py               # FACHADA: classify_flows(df) → List[AlertDTO]
│       │                              # Orquesta features → preprocess → model → risk → storage
│       │                              # Importable desde API y notebook
│       │
│       └── api/
│           ├── __init__.py
│           ├── main.py                # FastAPI app factory, CORS, startup hooks
│           ├── schemas.py             # Pydantic: FlowIn, AlertOut, EventFilter
│           ├── dependencies.py        # get_db, get_model
│           └── routers/
│               ├── classify.py       # POST /classify (JSON batch)
│               ├── upload.py         # POST /upload  (multipart .pcap/.csv)
│               ├── events.py         # GET  /events  (historial con filtros)
│               └── metrics.py        # GET  /metrics (modelo + conteos)
│
├── dashboard/
│   ├── app.py                         # Entry: `streamlit run dashboard/app.py`
│   ├── pages/                         # Streamlit multipage
│   │   ├── 1_📊_Resumen.py
│   │   ├── 2_🚨_Alertas.py
│   │   └── 3_📜_Historial.py
│   ├── components/
│   │   ├── uploader.py                # st.file_uploader → POST /upload
│   │   ├── alert_table.py             # Tabla con color por nivel de riesgo
│   │   └── charts.py                  # Plotly: serie temporal, pie por ataque
│   └── api_client.py                  # Wrapper httpx alrededor de FastAPI
│
├── notebooks/                         # CRISP-DM fases 2-5
│   ├── 01_eda.ipynb                   # Fase 2: distribuciones, faltantes, correl
│   ├── 02_preparation.ipynb           # Fase 3: limpieza + SMOTE + split
│   ├── 03_training.ipynb              # Fase 4: RF, XGB, AE + CV k=5
│   ├── 04_evaluation.ipynb            # Fase 5: métricas, SHAP, elegir ganador
│   └── 05_wlan_captures.ipynb         # Análisis de capturas propias del lab UD
│
├── data/                              # GITIGNORE el contenido, comitear .gitkeep
│   ├── raw/                           # CICIDS2017 CSVs + .pcap del lab
│   ├── interim/                       # post-cleanup
│   ├── processed/                     # feature matrices listas
│   ├── models/                        # RF.pkl, XGB.pkl, AE.pkl, preprocess.pkl
│   └── ids.db                         # SQLite (creado en runtime)
│
├── tests/
│   ├── test_features.py               # extracción de features es determinista
│   ├── test_risk.py                   # tabla de reglas (unit tests puros)
│   ├── test_inference.py              # end-to-end con fixture CSV
│   ├── test_api.py                    # TestClient de FastAPI
│   └── fixtures/
│       ├── sample.pcap                # 50 paquetes, benigno + deauth
│       └── sample_cicids.csv
│
└── docs/
    ├── architecture.md                # Este diseño para el anexo del informe
    ├── model_metrics.md               # DOC-02: métricas + decisiones
    └── demo.md                        # Guión de sustentación
```

### Structure Rationale

- **`src/`-layout:** Forces `pip install -e .` during development, prevents the classic bug of "imports work from repo root but break when installed". Matches modern PEP 621 Python conventions.
- **`src/ids/` is the library, `dashboard/` and `notebooks/` are consumers:** The dashboard is not installable; it's a runtime script that imports `ids`. Same for notebooks. This cleanly separates "code that gets packaged" from "code that gets demoed".
- **`inference.py` as a façade:** A single function `classify_flows(df: DataFrame) -> List[Alert]` orchestrates features → preprocess → model → risk → storage. It's the one function the API endpoint calls and the one function a notebook can call to reproduce results. This is the key to avoiding duplication between API and notebooks.
- **`models/` as both code and data:** Source module `src/ids/models/` contains training code (used by notebooks). Artifact directory `data/models/` contains the serialized `.pkl` files loaded at inference. Keep them separate and document it in the README.
- **Notebooks numbered 01-05:** Forces a reading order that mirrors CRISP-DM phases, which is explicitly required by the paper and by `DOC-02`.
- **`dashboard/pages/`:** Streamlit multipage apps need this exact folder layout. Emoji prefixes are a Streamlit convention for ordering and navigation iconography.
- **`tests/fixtures/` with tiny sample files:** Keeps tests fast and committable; full CICIDS2017 stays out of git (too large) but a 50-packet `.pcap` is fine.

## Architectural Patterns

### Pattern 1: Inference Façade (single entry point from many callers)

**What:** One `classify_flows(df)` function orchestrates the whole pipeline. API routers and notebooks both call it. Dashboard calls the API which calls it. There's exactly one code path from raw flow to classified alert.

**When to use:** Always in this project. Prevents the FastAPI endpoint and the notebook from drifting into two different implementations of "what does our system do when it sees a flow?" — which would make the paper's claims unverifiable.

**Trade-offs:** Slightly more indirection (notebooks could skip the façade and poke at internals for debugging). Worth it for reproducibility.

**Example:**
```python
# src/ids/inference.py
from pandas import DataFrame
from ids.features.flow_extractor import extract_features
from ids.preprocess.transform import apply_pipeline
from ids.models.registry import load_model
from ids.risk.scorer import score
from ids.storage.repositories import AlertRepository
from ids.schemas import Alert  # dataclass or Pydantic

def classify_flows(df: DataFrame, persist: bool = True) -> list[Alert]:
    X = extract_features(df)                  # 80 CICIDS-compatible features
    X_t = apply_pipeline(X, "preprocess.pkl") # scaler + encoders
    model = load_model("winner")              # cached singleton
    labels, probs = model.predict(X_t)        # shape (n,), (n,)
    attacks = model.infer_attack_type(X_t, labels)
    alerts = [
        Alert(
            flow_id=row.flow_id,
            label=lbl,
            confidence=float(p),
            attack_type=atk,
            segment=row.segment,          # LAN | WLAN
            risk=score(lbl, p, atk),      # bajo | medio | alto | crítico
            timestamp=row.timestamp,
        )
        for row, lbl, p, atk in zip(df.itertuples(), labels, probs, attacks)
        if lbl != "BENIGN"                # opcional: sólo persistir alertas
    ]
    if persist:
        AlertRepository().bulk_insert(alerts)
    return alerts
```

### Pattern 2: Pipeline artifact + versioned model registry

**What:** The preprocessing `Pipeline` and the classifier are serialized together (or side-by-side) in `data/models/`. A `registry.py` maps logical names (`"winner"`, `"rf"`, `"xgb"`, `"ae"`) to file paths and handles lazy loading.

**When to use:** Always when you train offline and infer online. Prevents the #1 ML bug: re-fitting a scaler at inference time because the code "just creates a new one".

**Trade-offs:** Two files to keep in sync (preprocess.pkl + model.pkl). Mitigate by saving both from the same notebook cell and checksumming.

**Example:**
```python
# src/ids/models/registry.py
from functools import lru_cache
from pathlib import Path
import joblib
from ids.config import settings

_MODEL_FILES = {
    "winner": "data/models/winner.pkl",   # alias a RF o XGB según notebook 04
    "rf":     "data/models/random_forest.pkl",
    "xgb":    "data/models/xgboost.pkl",
    "ae":     "data/models/autoencoder.pkl",
}

@lru_cache(maxsize=4)
def load_model(name: str = "winner"):
    path = Path(settings.project_root) / _MODEL_FILES[name]
    return joblib.load(path)  # Pipeline + classifier juntos
```

### Pattern 3: Rule-based risk scorer (deterministic, testable)

**What:** A pure function from `(label, confidence, attack_type, segment)` to a categorical risk level. No learning, no config file, just a decision table.

**When to use:** When the label → severity mapping is a policy decision, not a statistical one. The paper lists four levels (bajo/medio/alto/crítico) and example attacks; codify that in one place.

**Trade-offs:** Rules drift from reality and need curation. Mitigate with unit tests (every branch covered) and a short markdown table in `docs/` explaining the policy.

**Example:**
```python
# src/ids/risk/scorer.py
from typing import Literal
Risk = Literal["bajo", "medio", "alto", "crítico"]

_CRITICAL_ATTACKS = {"evil_twin", "arp_spoofing", "lateral_movement"}
_HIGH_ATTACKS     = {"deauth_80211", "dos_hulk", "port_scan", "infiltration"}

def score(label: str, confidence: float, attack_type: str) -> Risk:
    if label == "BENIGN":
        return "bajo"
    if attack_type in _CRITICAL_ATTACKS and confidence >= 0.90:
        return "crítico"
    if attack_type in _CRITICAL_ATTACKS or confidence >= 0.95:
        return "alto"
    if attack_type in _HIGH_ATTACKS or confidence >= 0.80:
        return "medio"
    return "bajo"
```

### Pattern 4: Two-process local deployment (Streamlit → HTTP → FastAPI)

**What:** `uvicorn ids.api.main:app --port 8000` and `streamlit run dashboard/app.py --server.port 8501` run side by side on the same laptop. Dashboard calls `http://localhost:8000` via `httpx`. A single `make run` target launches both with `&` backgrounding + trap on SIGINT, or a tiny `run.py` that uses `subprocess.Popen`.

**When to use:** For this project specifically — mirrors Figure 2, lets the examiner `curl` the API live, keeps the code paths honest.

**Trade-offs:** Two ports to explain; slightly more setup friction than pure Streamlit. Neither is a problem in a demo.

**Example (`run.py`):**
```python
#!/usr/bin/env python
"""Launch API and dashboard for the demo."""
import signal, subprocess, sys, time

api = subprocess.Popen([sys.executable, "-m", "uvicorn",
                        "ids.api.main:app", "--port", "8000"])
time.sleep(2)                              # let API bind
dash = subprocess.Popen([sys.executable, "-m", "streamlit", "run",
                         "dashboard/app.py", "--server.port", "8501"])

def shutdown(sig, frame):
    for p in (dash, api):
        p.terminate()
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
api.wait()
```

## Data Flow

### End-to-end flow for a `.pcap` upload

```
                   ┌─ User drops file in Streamlit uploader
                   ▼
[Streamlit dashboard]
     │ httpx.post("/upload", files={"file": pcap_bytes})
     ▼
[FastAPI router upload.py]
     │ saves to data/uploads/{uuid}.pcap
     │ calls ids.ingestion.load_flows(path)
     ▼
[ids.ingestion.pcap_loader]
     │ pyshark / cicflowmeter → DataFrame with 80 features + flow_id
     ▼
[ids.inference.classify_flows(df)]
     │    ├── features.extract  (if not already done)
     │    ├── preprocess.apply  (scaler + encoders from .pkl)
     │    ├── models.predict    (RF/XGB/AE .pkl winner)
     │    ├── risk.score        (label, conf, attack → bajo/…/crítico)
     │    └── storage.AlertRepository.bulk_insert (SQLite)
     ▼
[FastAPI returns List[AlertOut] JSON]
     ▼
[Streamlit renders]
     ├── AlertTable (color por nivel de riesgo)
     ├── Charts (tipo de ataque, serie temporal, distribución de riesgo)
     └── updates sidebar count
```

### Flow for historical query (dashboard navigation)

```
[User clicks Historial page, picks filter]
     │ httpx.get("/events?attack=deauth&segment=WLAN&from=...")
     ▼
[FastAPI events.py]
     │ AlertRepository.query(filters) — SQLAlchemy select
     ▼
[SQLite data/ids.db]
     │ returns rows
     ▼
[FastAPI serializes to List[AlertOut]]
     ▼
[Streamlit renders table + filters persisted via query params]
```

### Offline training flow (one-shot, notebooks)

```
[CICIDS2017 CSVs in data/raw/]
     ▼
[01_eda.ipynb]          → visuals, no artifacts
     ▼
[02_preparation.ipynb]  → data/interim/*.parquet + preprocess.pkl (scaler fitted)
     ▼
[03_training.ipynb]     → data/models/{rf,xgb,ae}.pkl
     ▼
[04_evaluation.ipynb]   → docs/model_metrics.md + data/models/winner.pkl (symlink/copy)
     ▼
[API picks up winner.pkl on startup]
```

### Key Data Flows

1. **Batch classification:** upload → extract → preprocess → predict → risk → persist → respond (single round-trip, synchronous, OK for `.pcap` up to ~100 MB; bigger files should be rejected with a 413 in the API).
2. **History retrieval:** filter → SQL query → serialize → render (read-only, cacheable with `@st.cache_data(ttl=30)`).
3. **Metrics retrieval:** GET `/metrics` returns model name, training date, F1, FPR, last 24h alert counts (served from `runs` table populated by notebook 04).

## Integration Points

### Streamlit ↔ FastAPI — the key decision

**Recommendation: separate processes, HTTP communication.**

**Trade-off matrix:**

| Approach | Pros | Cons | Verdict |
|----------|------|------|---------|
| **HTTP (recommended)** | Mirrors Figure 2 of the paper exactly; API demoable with `curl`/`httpie`/Postman during sustentación; enables future swap to React frontend without touching the API; forces clean DTOs (Pydantic schemas); matches how FastAPI+Streamlit is presented in every tutorial (TestDriven, NVIDIA, Pybites). | Two processes (but `make run` abstracts that); ~5 ms HTTP overhead per call (negligible at demo scale). | **Chosen.** |
| **Direct import** (Streamlit calls `ids.inference.classify_flows` directly) | One process; zero serialization cost; simpler debug. | The API becomes dead code — defeats the purpose of having FastAPI; examiner cannot distinguish "does the API work?" from "does the dashboard work?"; the paper claims a REST API, and academic integrity demands the code reflects the paper. | **Rejected.** |
| **ASGI mount (`st.App` + FastAPI)** | Single process, both served. | Experimental in Streamlit ≥1.55, undocumented edge cases, Windows stability unknown — risky for a graded demo. | **Rejected for this deliverable**; note as future work. |

**How to wire it:**

```python
# dashboard/api_client.py
import httpx
from ids.config import settings  # API_URL defaults to http://localhost:8000

class IDSClient:
    def __init__(self, base_url: str = settings.api_url):
        self.client = httpx.Client(base_url=base_url, timeout=60.0)

    def upload(self, file_bytes: bytes, filename: str) -> list[dict]:
        r = self.client.post("/upload", files={"file": (filename, file_bytes)})
        r.raise_for_status()
        return r.json()["alerts"]

    def events(self, **filters) -> list[dict]:
        r = self.client.get("/events", params=filters)
        r.raise_for_status()
        return r.json()
```

Streamlit pages import `IDSClient` — never `ids.inference` directly. This is the enforced boundary.

### External services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| CICIDS2017 dataset | Downloaded once to `data/raw/`; not fetched at runtime | Add a `make download-data` script that pulls from UNB (or documents manual download — UNB requires agreement) |
| `tcpdump`/`Wireshark` | External tools; the web app only receives their output files | Document in README: "ejecute `tcpdump -i eth0 -w captura.pcap` en el equipo de lab, suba el archivo al dashboard" |
| Cisco 2900/Catalyst 2960 lab equipment | Out of application scope | Used only for generating `.pcap` — no SNMP, no syslog integration |

### Internal boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Dashboard ↔ API | HTTP/JSON via `httpx` | Only surface Streamlit sees |
| API ↔ inference library | Python function call (same process) | `inference.classify_flows()` is the façade |
| Inference ↔ storage | Python function call | `AlertRepository.bulk_insert()` — called from inference, also from API history endpoints |
| Notebooks ↔ library | Python `import ids.*` | Works because `pip install -e .` is part of `make setup` |

## Build Order (Critical Path)

Numbered, with rationale per step and the specific phase requirement(s) each unblocks.

| Step | Deliverable | Why it's first/next | Unblocks |
|------|-------------|---------------------|----------|
| **1. Scaffolding** | `pyproject.toml`, `src/ids/` skeleton, `requirements.txt`, `Makefile`, `README.md` stub, `tests/` scaffold, `pip install -e .` working | Everything else depends on the package being importable from notebooks and scripts. 1 day. | DOC-01 |
| **2. EDA notebook** | `notebooks/01_eda.ipynb` — distributions, missingness, class imbalance, correlations on CICIDS2017 | CRISP-DM Fase 2 must come before feature/model work per the paper. Discovers problems early (e.g. infinity values in CICIDS that break scikit-learn). | MODEL-01 |
| **3. Preparation pipeline** | `notebooks/02_preparation.ipynb` + `src/ids/preprocess/pipeline.py` | Produces `preprocess.pkl` and cleaned `.parquet` that steps 4+ consume. SMOTE decisions settled here. | MODEL-02 |
| **4. Train + compare + export** | `notebooks/03_training.ipynb`, `04_evaluation.ipynb` + `data/models/{rf,xgb,ae,winner}.pkl` | CRISP-DM Fases 4-5. Produces the artifact every downstream module needs. Without this, the API has nothing to serve. | MODEL-03, MODEL-04, MODEL-05 |
| **5. Feature extraction from `.pcap`** | `src/ids/features/flow_extractor.py` (+ `wlan_features.py`) | Needed by both API and notebook 05. Must be correct (CICIDS-compatible) or all predictions are garbage. Integrate `cicflowmeter` or a known-good port; validate against a CICIDS CSV by regenerating its features from the original `.pcap` and comparing. | DATA-02 |
| **6. Inference façade** | `src/ids/inference.py` + unit tests with CSV fixture | Ties steps 3-5 together. Single function; < 100 lines. Once tests pass, API work becomes trivial. | — |
| **7. Storage layer** | `src/ids/storage/{database,models,repositories}.py` + Alembic init (or plain `Base.metadata.create_all` for simplicity) | Needed before API can persist. SQLite schema: `events`, `alerts`, `runs`. | API-03 |
| **8. FastAPI endpoints** | `src/ids/api/main.py` + four routers | Wraps the façade + storage in HTTP. With steps 6 and 7 done, this is a day. | API-01, API-02 |
| **9. Streamlit dashboard** | `dashboard/app.py` + 3 pages + components | Consumes the API. Build after the API is stable so the contract is settled. | DASH-01, DASH-02, DASH-03 |
| **10. WLAN captures + notebook 05** | Lab `.pcap` of deauth/evil twin + `notebooks/05_wlan_captures.ipynb` | Can run in parallel with steps 8-9 since it needs steps 4-5 but nothing else. Provides the differential finding for the paper. | DATA-01 |
| **11. Integration + reproducibility polish** | README (es), `make setup/train/run/test`, `.env.example`, smoke-test script, DOC-02 | Final. Must be done on a clean Windows lab PC to catch `pip`/path issues. | DOC-01, DOC-02 |

**Critical path:** 1 → 2 → 3 → 4 → 6 → 7 → 8 → 9 → 11. Steps 5 and 10 fork off parallel to 6-9 once 4 is done. Step 11 gates delivery.

**Recommended timeline (6-8 weeks):** Weeks 1-2 steps 1-3, weeks 2-3 step 4, weeks 3-4 steps 5-7, weeks 4-5 steps 8-9, weeks 5-6 step 10, weeks 6-7 step 11, week 8 buffer + sustentación dry run.

## Scaling Considerations

This is an academic demo. Real "scaling" is about not breaking the lab demo on a 4 GB Windows PC.

| Scale | Architecture Adjustments |
|-------|--------------------------|
| **Demo scale (< 1 MB `.pcap`, < 10k flows)** | Works as designed. Synchronous, no threading. |
| **Full CICIDS CSV (~ 1-5 M rows)** | Chunk reads with `pandas.read_csv(chunksize=50_000)`; batch predict; show a progress bar in Streamlit via `st.progress` updated by a generator. |
| **`.pcap` larger than 100 MB** | Reject at API with HTTP 413 and a clear error in the dashboard. Document the limit in README. Real live-capture pipelines are explicitly out of scope. |

### Scaling priorities (ordered)

1. **First bottleneck: pandas memory.** CICIDS2017 full load is ~6 GB in pandas default dtypes. Fix with dtype downcast in the loader (`int32` instead of `int64`, `category` for protocol columns) — already a known CICIDS gotcha.
2. **Second bottleneck: SQLite on concurrent writes.** Irrelevant at demo scale (single user), but if the examiner opens two browser tabs, SQLite's default journal mode serializes writes. Enable WAL at startup: `PRAGMA journal_mode=WAL`.
3. **Third bottleneck: Streamlit re-running entire script on every widget change.** Fix with `@st.cache_data` on API calls that read history, and `@st.cache_resource` on the `IDSClient` instance.

## Anti-Patterns

### Anti-Pattern 1: Fitting preprocessing at inference time

**What people do:** The API endpoint calls `StandardScaler().fit_transform(df)` on the uploaded data before passing to the model.
**Why it's wrong:** Each request gets a different scaler. Predictions become nondeterministic and don't match the scaler the model was trained with. F1 in production ≪ F1 in the notebook.
**Do this instead:** Save `preprocess.pkl` from notebook 02, load once at API startup, only call `.transform()` at inference.

### Anti-Pattern 2: Dashboard imports `ids.inference` directly

**What people do:** "Why bother with HTTP? Streamlit can just call `classify_flows(df)` — one less process."
**Why it's wrong:** The API becomes untested dead code. The paper claims a REST API (Figure 2). The examiner cannot demo "here's a curl to POST /classify" because it's bypassed. If the API breaks, the dashboard masks the bug.
**Do this instead:** Dashboard talks to API via `httpx`. Always. Enforce with a lint rule or a module-level comment.

### Anti-Pattern 3: Training from inside the API

**What people do:** Add a `POST /train` endpoint that retrains RF on an uploaded CSV.
**Why it's wrong:** Training is a 10-minute, GB-heavy, CPU-bound offline task. Putting it behind HTTP in a single-process FastAPI app will time out the request and lock the event loop. Completely out of scope per the paper (training happens in CRISP-DM fase 4, offline).
**Do this instead:** Keep training in notebooks. Training code lives in `src/ids/models/*.py` for reuse, invoked only from notebooks and `scripts/train.py` (optional CLI).

### Anti-Pattern 4: One-off feature engineering in the API endpoint

**What people do:** The upload handler parses `.pcap` with 40 lines of inline `pyshark` code.
**Why it's wrong:** Notebook 05 (WLAN captures) duplicates the same parsing and drifts. Two sources of truth. Tests get harder.
**Do this instead:** All pcap parsing lives in `src/ids/features/flow_extractor.py`. API and notebook both call `extract_features(pcap_path)`.

### Anti-Pattern 5: Committing the dataset or the models

**What people do:** `git add data/`. Repo hits GitHub's 100 MB limit.
**Why it's wrong:** CICIDS2017 is 5 GB. Even the trained `.pkl` can be tens of MB. `git clone` becomes unusable for the evaluator.
**Do this instead:** `.gitignore` all of `data/raw/`, `data/interim/`, `data/processed/`, `data/models/*.pkl`, `data/ids.db`. Document in README how to populate them (`make download-data`, `make train`). Keep `.gitkeep` files so directory structure survives.

### Anti-Pattern 6: No separation between library code and Streamlit code

**What people do:** Everything in `app.py` — Streamlit widgets, model loading, pandas processing, SQLite writes.
**Why it's wrong:** Untestable (Streamlit scripts are re-run top-to-bottom on every interaction), unmaintainable, and all your ML logic runs in the frontend.
**Do this instead:** Strict enforcement of the src-layout above. Streamlit file contains only UI: widgets, callbacks, and calls to `IDSClient`. No ML imports in `dashboard/`.

## Reproducibility Checklist

Every item below is a concrete file the roadmap should produce.

- [ ] `pyproject.toml` with `[project]` metadata and `ids` package declared; supports `pip install -e .`
- [ ] `requirements.txt` pinned (`pip freeze` output after a successful install) — crucial because `xgboost`+`scikit-learn` version pairs matter for `.pkl` loading
- [ ] `requirements-dev.txt` for `pytest`, `ruff`, `jupyter`
- [ ] `Makefile` with targets: `setup`, `download-data`, `train`, `run`, `test`, `clean`
- [ ] `README.md` in Spanish: 3-command install (`python -m venv`, `pip install -r requirements.txt`, `make run`), troubleshooting for Windows (`Microsoft Visual C++ Build Tools` often needed for XGBoost on Windows), section linking back to the paper
- [ ] `.env.example` with `DB_PATH`, `API_URL`, `MODEL_PATH`
- [ ] `run.py` or `make run` launches API + dashboard with one command
- [ ] `tests/` with at least: feature extraction determinism, risk scorer branch coverage, API smoke test (upload sample fixture → expect non-empty alerts)
- [ ] Notebooks executable top-to-bottom with `jupyter nbconvert --execute` on a clean clone (with data files placed per README)
- [ ] `docs/model_metrics.md` auto-generatable from notebook 04 (so re-runs update the numbers)
- [ ] One `.pcap` fixture ≤ 1 MB committed for tests
- [ ] `data/models/winner.pkl` is the only model the API needs to find — symlink or copy from the chosen algorithm's `.pkl`

## Sources

- [CICFlowMeter (ahlashkari) — original Java reference used to compute CICIDS2017 features](https://github.com/ahlashkari/CICFlowMeter)
- [cicflowmeter (Python port, hieulw)](https://github.com/hieulw/cicflowmeter)
- [CICFlowMeter known bugs + revised version (Engelen WTMC2021)](https://intrusion-detection.distrinet-research.be/WTMC2021/extended_doc.html)
- [CICIDS2017 dataset page — UNB](https://www.unb.ca/cic/datasets/ids-2017.html)
- [Serving a ML Model with FastAPI and Streamlit — TestDriven.io](https://testdriven.io/blog/fastapi-streamlit/)
- [Building an ML Web App with Streamlit and FastAPI — NVIDIA](https://developer.nvidia.com/blog/how-to-build-an-instant-machine-learning-web-application-with-streamlit-and-fastapi/)
- [From Backend to Frontend: Connecting FastAPI and Streamlit — Pybites](https://pybit.es/articles/from-backend-to-frontend-connecting-fastapi-and-streamlit/)
- [mafda/ml_with_fastapi_and_streamlit — reference repo layout](https://github.com/mafda/ml_with_fastapi_and_streamlit)
- [asehmi/simple-streamlit-fastapi-integration — launching FastAPI as subprocess from Streamlit](https://github.com/asehmi/simple-streamlit-fastapi-integration)
- [Streamlit FastAPI backend discussion — official forum](https://discuss.streamlit.io/t/fastapi-backend-streamlit-frontend/55460)
- [Paper IEEE `20202020028_EntregaNo3 (1).pdf` — Section VII (Diseño de Arquitectura, Figura 2) and Section VI (CRISP-DM)](./../../20202020028_EntregaNo3%20%281%29.pdf)

---
*Architecture research for: Academic ML-based NIDS (LAN/WLAN) — batch `.pcap`/CSV, FastAPI + Streamlit demo, single-repo Python package*
*Researched: 2026-04-18*
