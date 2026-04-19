"""Tests de FastAPI endpoints con TestClient (API-02..08).

Usa ``fastapi.testclient.TestClient`` — NO requiere un servidor uvicorn
corriendo. TestClient ejerce los handlers directo sobre la ASGI app y dispara
los hooks ``startup``/``shutdown`` al entrar/salir del ``with`` block.

Estrategia de aislamiento:

- Cada test usa un ``tmp_path`` fresco para la DB (``app.state.db_path``).
- ``WINNER_PATH`` se monkeypatchea a una ruta inexistente → fallback
  ``MockWinnerBundle`` (determinístico sobre columna f1).
- ``_load_winner`` + ``parse_model_metrics`` caches se limpian antes/después
  de cada test para evitar contaminación cross-test.
- ``app.state.metrics_path`` redirige ``/metrics`` a un fixture ``metrics.md``
  poblado en ``tmp_path`` (evita depender de que el notebook 04_evaluation
  haya corrido en el venv).

El fixture ``flows.json`` de 06-02 se reutiliza para los 3 flujos (1 benign +
2 attacks) → el mock clasifica idéntico en TODAS las rutas que invocan
``classify_flows``.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "flows.json"


@pytest.fixture()
def app_with_tmp_state(tmp_path: Path, monkeypatch):
    """Redirige DB + metrics.md + winner.pkl a tmp_path (aislamiento total).

    Retorna la app FastAPI importada de ``ids.api.main`` con:
    - ``app.state.db_path = tmp_path / 'test.db'``
    - ``app.state.metrics_path = tmp_path / 'metrics.md'`` (ya poblado)
    - ``WINNER_PATH`` redirigido a ``tmp_path / 'nope.pkl'`` (force mock).

    Limpia caches de ``_load_winner`` y ``parse_model_metrics`` antes y después.
    """
    from ids import inference
    from ids.api import main as api_main
    from ids.api import metrics_parser
    from ids.inference import _load_winner

    # 1. Forzar fallback mock (sin winner.pkl en tmp_path)
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    _load_winner.cache_clear()
    metrics_parser.parse_model_metrics.cache_clear()

    # 2. Override paths en app.state (inyección sin DI boilerplate)
    api_main.app.state.db_path = tmp_path / "test.db"

    metrics_md = tmp_path / "metrics.md"
    metrics_md.write_text(
        "# Métricas\n\n"
        "**Modelo ganador:** `XGBoost`\n\n"
        "| Métrica | RF | XGBoost | AE |\n"
        "|---|---:|---:|---:|\n"
        "| Precision (macro) | 0.82 | 0.88 | 0.55 |\n"
        "| Recall (macro)    | 0.80 | 0.87 | 0.52 |\n"
        "| F1 (macro)        | 0.81 | 0.875 | 0.53 |\n"
        "| Accuracy          | 0.90 | 0.94 | 0.70 |\n"
        "| **FPR** (macro)   | 0.04 | 0.02 | 0.15 |\n",
        encoding="utf-8",
    )
    api_main.app.state.metrics_path = metrics_md

    yield api_main.app

    # Cleanup: restaurar caches limpios para el siguiente test
    _load_winner.cache_clear()
    metrics_parser.parse_model_metrics.cache_clear()
    # Limpiar state (evita fuga a otros tests que no usen este fixture)
    for attr in ("db_path", "metrics_path"):
        if hasattr(api_main.app.state, attr):
            delattr(api_main.app.state, attr)


@pytest.fixture()
def client(app_with_tmp_state):
    """TestClient con startup/shutdown hooks activos (context manager)."""
    with TestClient(app_with_tmp_state) as c:
        yield c


# ---- Startup + OpenAPI (API-07, API-08) -----------------------------


def test_startup_initializes_db(client) -> None:
    """Al entrar en TestClient(app) context, startup crea la DB."""
    db = client.app.state.db_path
    assert Path(db).exists()


def test_openapi_docs_available(client) -> None:
    """GET /docs retorna HTML de Swagger UI (API-08)."""
    r = client.get("/docs")
    assert r.status_code == 200
    body = r.text.lower()
    assert "swagger" in body or "openapi" in body


def test_openapi_schema_lists_four_endpoints(client) -> None:
    """OpenAPI schema debe contener los 4 endpoints comprometidos por paper §VI-F."""
    r = client.get("/openapi.json")
    assert r.status_code == 200
    paths = r.json()["paths"]
    for ep in ["/classify", "/upload", "/events", "/metrics"]:
        assert ep in paths, f"missing endpoint in OpenAPI: {ep}"


# ---- POST /classify (API-02) ----------------------------------------


def test_classify_happy_path(client) -> None:
    """POST /classify con 3 flujos → 200 + 2 AlertOut (benign filtrado)."""
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    with pytest.warns(RuntimeWarning):
        r = client.post("/classify", json={"flows": flows, "segment": "LAN"})
    assert r.status_code == 200, r.text
    alerts = r.json()
    assert len(alerts) == 2  # benigno skippeado (risk_level=None)
    for a in alerts:
        assert set(a.keys()) >= {
            "flow_id", "label", "confidence", "attack_type",
            "segment", "risk_level", "timestamp",
        }
        assert a["segment"] == "LAN"


def test_classify_accepts_direct_list(client) -> None:
    """El endpoint acepta list[FlowIn] directo además de {flows:[...]}."""
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    with pytest.warns(RuntimeWarning):
        r = client.post("/classify", json=flows)
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_classify_empty_list(client) -> None:
    """Lista vacía → 200 + []. El warning del mock fallback aún se emite."""
    with pytest.warns(RuntimeWarning):
        r = client.post("/classify", json=[])
    assert r.status_code == 200
    assert r.json() == []


def test_classify_rejects_malformed_body(client) -> None:
    """Body no-JSON → 422 (Pydantic validation error)."""
    r = client.post(
        "/classify",
        content="not-json",
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 422


def test_classify_rejects_invalid_segment(client) -> None:
    r = client.post("/classify", json={"flows": [], "segment": "GSM"})
    assert r.status_code == 422


def test_classify_with_wlan_segment(client) -> None:
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    with pytest.warns(RuntimeWarning):
        r = client.post("/classify", json={"flows": flows, "segment": "WLAN"})
    assert r.status_code == 200
    alerts = r.json()
    assert all(a["segment"] == "WLAN" for a in alerts)


# ---- POST /upload (API-03) ------------------------------------------


def test_upload_csv_happy_path(client) -> None:
    """CSV con 3 flujos → 200 + 2 alerts."""
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    df = pd.DataFrame(flows)
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    with pytest.warns(RuntimeWarning):
        r = client.post(
            "/upload",
            files={"file": ("sample.csv", buf, "text/csv")},
            params={"segment": "LAN"},
        )
    assert r.status_code == 200, r.text
    assert len(r.json()) == 2


def test_upload_rejects_unknown_extension(client) -> None:
    r = client.post(
        "/upload",
        files={"file": ("bad.xyz", b"garbage", "application/octet-stream")},
    )
    assert r.status_code == 400
    detail = r.json()["detail"].lower()
    assert "extensión" in detail or "extension" in detail


def test_upload_pcap_returns_503_without_nfstream(client) -> None:
    """Dev host sin nfstream → 503 (gate claro, no 500 opaco)."""
    try:
        import nfstream  # noqa: F401

        pytest.skip("nfstream instalado — este test valida el fallback sin nfstream")
    except ImportError:
        pass
    r = client.post(
        "/upload",
        files={"file": ("sample.pcap", b"\x00\x01\x02\x03", "application/octet-stream")},
    )
    assert r.status_code == 503
    assert "nfstream" in r.json()["detail"].lower()


def test_upload_rejects_invalid_segment_param(client) -> None:
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    df = pd.DataFrame(flows)
    buf = io.BytesIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    r = client.post(
        "/upload",
        files={"file": ("sample.csv", buf, "text/csv")},
        params={"segment": "GSM"},
    )
    assert r.status_code == 422


# ---- GET /events (API-04) -------------------------------------------


def test_events_empty_initially(client) -> None:
    r = client.get("/events")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 0
    assert body["items"] == []
    assert body["page"] == 1
    assert body["page_size"] == 50
    assert body["total_pages"] == 0


def test_events_populated_after_classify(client) -> None:
    """Tras /classify, los 3 flujos (incluso benign) aparecen en /events."""
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    with pytest.warns(RuntimeWarning):
        client.post("/classify", json={"flows": flows, "segment": "LAN"})
    r = client.get("/events")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3  # incluye benigno
    assert len(body["items"]) == 3


def test_events_filter_by_segment(client) -> None:
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    with pytest.warns(RuntimeWarning):
        client.post("/classify", json={"flows": flows, "segment": "LAN"})
        client.post("/classify", json={"flows": flows, "segment": "WLAN"})
    r = client.get("/events", params={"segment": "WLAN"})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3
    assert all(it["segment"] == "WLAN" for it in body["items"])


def test_events_filter_by_attack_type(client) -> None:
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    with pytest.warns(RuntimeWarning):
        client.post("/classify", json={"flows": flows})
    r = client.get("/events", params={"attack_type": "dos"})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["items"][0]["attack_type"] == "dos"


def test_events_filter_by_risk_level(client) -> None:
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    with pytest.warns(RuntimeWarning):
        client.post("/classify", json={"flows": flows})
    r = client.get("/events", params={"risk_level": "alto"})
    assert r.status_code == 200
    body = r.json()
    # El flujo 'dos' debe mapear a risk_level='alto' (mock tier f1=0.95 → conf=0.92)
    assert body["total"] == 1
    assert body["items"][0]["risk_level"] == "alto"


def test_events_pagination(client) -> None:
    flows = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["flows"]
    with pytest.warns(RuntimeWarning):
        for _ in range(3):
            client.post("/classify", json={"flows": flows})
    # total = 9 events (3 classify × 3 flows)
    r1 = client.get("/events", params={"page": 1, "page_size": 4})
    r2 = client.get("/events", params={"page": 2, "page_size": 4})
    r3 = client.get("/events", params={"page": 3, "page_size": 4})
    assert r1.status_code == r2.status_code == r3.status_code == 200
    b1, b2, b3 = r1.json(), r2.json(), r3.json()
    assert b1["total"] == 9
    assert b1["total_pages"] == 3  # ceil(9/4) = 3
    assert len(b1["items"]) == 4
    assert len(b2["items"]) == 4
    assert len(b3["items"]) == 1


def test_events_rejects_bad_segment(client) -> None:
    r = client.get("/events", params={"segment": "GSM"})
    assert r.status_code == 422


def test_events_rejects_bad_risk(client) -> None:
    r = client.get("/events", params={"risk_level": "super"})
    assert r.status_code == 422


def test_events_rejects_bad_pagination(client) -> None:
    r = client.get("/events", params={"page": 0})
    assert r.status_code == 422
    r = client.get("/events", params={"page_size": 10000})
    assert r.status_code == 422


# ---- GET /metrics (API-05) ------------------------------------------


def test_metrics_returns_parsed(client) -> None:
    r = client.get("/metrics")
    assert r.status_code == 200
    body = r.json()
    assert body["winner_type"] == "XGBoost"
    assert body["f1"] == pytest.approx(0.875)
    assert body["precision"] == pytest.approx(0.88)
    assert body["fpr"] == pytest.approx(0.02)


def test_metrics_returns_503_when_missing(client, tmp_path) -> None:
    """Si ``docs/model_metrics.md`` no existe → 503 (no 500)."""
    client.app.state.metrics_path = tmp_path / "nowhere.md"
    from ids.api.metrics_parser import parse_model_metrics

    parse_model_metrics.cache_clear()
    r = client.get("/metrics")
    assert r.status_code == 503
    assert "model_metrics" in r.json()["detail"]


# ---- CORS (Phase 7 dashboard origin) --------------------------------


def test_cors_allows_streamlit_origin(client) -> None:
    """Preflight desde ``http://127.0.0.1:8501`` (Streamlit dashboard) → allow."""
    r = client.options(
        "/classify",
        headers={
            "Origin": "http://127.0.0.1:8501",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert r.status_code in (200, 204)
    assert r.headers.get("access-control-allow-origin") == "http://127.0.0.1:8501"


# ---- Bind 127.0.0.1 via run.py (API-07) -----------------------------


def test_run_py_invokes_uvicorn_with_127_0_0_1() -> None:
    """API-07: run.py run debe delegar a uvicorn con --host 127.0.0.1."""
    run_py = (Path(__file__).resolve().parent.parent / "run.py").read_text(encoding="utf-8")
    assert "--host" in run_py
    assert "127.0.0.1" in run_py
    assert "ids.api.main:app" in run_py


# ---- Anti-drift (paper §VII) ----------------------------------------


def test_main_imports_classify_flows_from_inference() -> None:
    """La API DEBE delegar en ``ids.inference.classify_flows`` (fachada única)."""
    main_src = (
        Path(__file__).resolve().parent.parent / "src" / "ids" / "api" / "main.py"
    ).read_text(encoding="utf-8")
    assert "from ids.inference import" in main_src
    assert "classify_flows" in main_src


def test_main_does_not_import_streamlit() -> None:
    """Anti-drift: la API no debe importar ni depender de streamlit."""
    main_src = (
        Path(__file__).resolve().parent.parent / "src" / "ids" / "api" / "main.py"
    ).read_text(encoding="utf-8")
    for line in main_src.splitlines():
        stripped = line.strip()
        assert not stripped.startswith(("import streamlit", "from streamlit")), (
            f"main.py importa streamlit — drift: {stripped!r}"
        )
