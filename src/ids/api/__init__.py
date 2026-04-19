"""Submódulo FastAPI app (API-01..08) — CRISP-DM Fase 6 Despliegue A.

Arquitectura:

    ids.api.main            → FastAPI app + 4 endpoints (/classify, /upload,
                              /events, /metrics) + startup hook
    ids.api.schemas         → Pydantic v2 schemas (FlowIn, AlertOut,
                              EventsPage, MetricsOut, ...)
    ids.api.metrics_parser  → parser markdown read-only de docs/model_metrics.md
                              (tolerante a placeholders {WINNER_TYPE})

Consumidores típicos::

    # Runtime:
    uvicorn ids.api.main:app --host 127.0.0.1 --port 8000

    # Tests (FastAPI TestClient, sin servidor real):
    from fastapi.testclient import TestClient
    from ids.api.main import app
    with TestClient(app) as client:
        r = client.post("/classify", json={"flows": [...], "segment": "LAN"})

Anti-drift (paper §VII): este módulo NO re-implementa lógica de inferencia —
delega en ``ids.inference.classify_flows`` (fachada única, 06-02). El módulo
NO importa streamlit ni expone lógica de dashboard — esa es Phase 7.
"""
