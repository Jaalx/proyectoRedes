"""Tests de ``dashboard.api_client.IDSClient`` (DASH-07, gate arquitectónico).

Estrategia de aislamiento: ``httpx.MockTransport`` — no requiere uvicorn
corriendo. Cada test instancia un handler ``(request) -> Response`` que
inspecciona método/URL/params/body y retorna el canonical response del
endpoint FastAPI de Phase 6 (ver ``src/ids/api/schemas.py``).

Gate DASH-07 (paper §VII): el último test del archivo lee el source de
``dashboard/api_client.py`` línea por línea y asserta que NO contiene
``from ids.inference`` ni ``import ids.inference``. Si apareciera, el API
REST se convertiría en dead code y la separación de capas prometida en
sustentación colapsaría. Patrón heredado de 06-02
``test_classify_flows_does_not_import_fastapi``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import pytest

from dashboard.api_client import (
    APIConnectionError,
    APIValidationError,
    IDSClient,
)


# ---- Helpers --------------------------------------------------------


def _make_client(handler) -> IDSClient:
    """Construye un IDSClient con MockTransport inyectado.

    El handler recibe un ``httpx.Request`` y retorna un ``httpx.Response``;
    equivalente a un server FastAPI de 1 línea.
    """
    transport = httpx.MockTransport(handler)
    return IDSClient(base_url="http://127.0.0.1:8000", transport=transport)


_ALERT_CANONICAL: dict[str, Any] = {
    "flow_id": "f1",
    "label": "DoS",
    "confidence": 0.9,
    "attack_type": "DoS",
    "segment": "LAN",
    "risk_level": "alto",
    "timestamp": "2026-04-18T12:00:00Z",
}


# ---- Test 1: classify happy path ------------------------------------


def test_classify_posts_flows_and_returns_alerts() -> None:
    """``IDSClient.classify([{...}])`` envía POST /classify y retorna list[dict]."""

    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["body"] = request.content.decode("utf-8")
        return httpx.Response(200, json=[_ALERT_CANONICAL])

    with _make_client(handler) as client:
        result = client.classify([{"flow_id": "f1"}])

    assert captured["method"] == "POST"
    assert captured["url"].endswith("/classify")
    # Cuerpo es list[FlowIn] serializado a JSON
    assert '"flow_id"' in captured["body"]
    assert '"f1"' in captured["body"]
    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]["flow_id"] == "f1"
    assert result[0]["risk_level"] == "alto"


# ---- Test 2: upload happy path --------------------------------------


def test_upload_sends_multipart_pcap_bytes() -> None:
    """``IDSClient.upload(bytes, filename)`` envía multipart con field `file`."""

    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        # Content-Type multipart incluye boundary
        captured["content_type"] = request.headers.get("content-type", "")
        # El cuerpo crudo contiene el filename y los bytes del pcap
        captured["body"] = request.content
        return httpx.Response(200, json=[_ALERT_CANONICAL])

    pcap_bytes = b"FAKE_PCAP_BYTES_\x00\x01\x02\x03"
    with _make_client(handler) as client:
        result = client.upload(pcap_bytes, "sample.pcap")

    assert captured["method"] == "POST"
    assert "/upload" in captured["url"]
    assert captured["content_type"].startswith("multipart/form-data")
    # El body debe contener el filename y los bytes literales
    assert b"sample.pcap" in captured["body"]
    assert b"FAKE_PCAP_BYTES_" in captured["body"]
    # Segment default LAN → query param
    assert "segment=LAN" in captured["url"]
    assert isinstance(result, list)
    assert result[0]["flow_id"] == "f1"


# ---- Test 3: events pagination --------------------------------------


def test_events_propagates_query_params_exactly() -> None:
    """``client.events(attack_type=..., segment=..., page=2, page_size=25)``
    serializa los filtros en query string; keys omitidas (None) no aparecen.
    """

    captured_params: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        # httpx.URL.params es Multidict-like
        captured_params.update(dict(request.url.params))
        return httpx.Response(
            200,
            json={
                "items": [],
                "total": 0,
                "page": 2,
                "page_size": 25,
                "total_pages": 0,
            },
        )

    with _make_client(handler) as client:
        result = client.events(
            attack_type="DoS",
            segment="LAN",
            page=2,
            page_size=25,
        )

    # Params enviados exactamente como los declaramos
    assert captured_params["attack_type"] == "DoS"
    assert captured_params["segment"] == "LAN"
    assert captured_params["page"] == "2"
    assert captured_params["page_size"] == "25"
    # None keys NO viajan (risk_level, date_from, date_to, run_id omitidos)
    assert "risk_level" not in captured_params
    assert "date_from" not in captured_params
    assert "run_id" not in captured_params

    # Respuesta tiene las 5 keys de EventsPage
    assert set(result.keys()) >= {"items", "total", "page", "page_size", "total_pages"}


# ---- Test 4: metrics happy path -------------------------------------


def test_metrics_returns_full_metrics_dict_with_nones_tolerated() -> None:
    """``client.metrics()`` hace GET /metrics y retorna el dict completo.

    Los campos numéricos pueden ser None (placeholders `{WINNER_TYPE}`).
    """

    metrics_payload = {
        "winner_type": "random_forest",
        "f1": 0.95,
        "precision": 0.93,
        "recall": 0.97,
        "fpr": 0.04,
        "accuracy": 0.96,
        "source_path": "docs/model_metrics.md",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/metrics"
        return httpx.Response(200, json=metrics_payload)

    with _make_client(handler) as client:
        result = client.metrics()

    assert result["winner_type"] == "random_forest"
    assert result["f1"] == 0.95
    assert result["source_path"] == "docs/model_metrics.md"


def test_metrics_tolerates_null_values() -> None:
    """Placeholders en model_metrics.md → endpoint retorna None, cliente no rompe."""

    metrics_payload = {
        "winner_type": None,
        "f1": None,
        "precision": None,
        "recall": None,
        "fpr": None,
        "accuracy": None,
        "source_path": "docs/model_metrics.md",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=metrics_payload)

    with _make_client(handler) as client:
        result = client.metrics()

    assert result["winner_type"] is None
    assert result["f1"] is None
    assert result["source_path"] == "docs/model_metrics.md"


# ---- Test 5: connect error → APIConnectionError ---------------------


def test_connect_error_translates_to_domain_exception() -> None:
    """httpx.ConnectError → APIConnectionError con URL en el mensaje."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with _make_client(handler) as client:
        with pytest.raises(APIConnectionError) as exc_info:
            client.classify([{"flow_id": "f1"}])

    msg = str(exc_info.value)
    # El mensaje debe referenciar la URL base (127.0.0.1:8000) para
    # ser accionable para el operador
    assert "127.0.0.1:8000" in msg or "/classify" in msg


def test_read_timeout_translates_to_domain_exception() -> None:
    """httpx.ReadTimeout → APIConnectionError (timeouts largos en /upload)."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("read timed out")

    with _make_client(handler) as client:
        with pytest.raises(APIConnectionError):
            client.classify([{"flow_id": "f1"}])


# ---- Test 6: 4xx → APIValidationError -------------------------------


def test_422_response_translates_to_validation_error() -> None:
    """422 con ``{'detail': '...'}`` → APIValidationError con detail expuesto."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json={"detail": "flow_id requerido"})

    with _make_client(handler) as client:
        with pytest.raises(APIValidationError) as exc_info:
            client.classify([{}])

    msg = str(exc_info.value)
    assert "flow_id requerido" in msg
    assert "422" in msg


def test_400_without_detail_still_raises_validation_error() -> None:
    """Aun sin key 'detail', 4xx sigue siendo APIValidationError (no 500)."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, text="Bad Request body")

    with _make_client(handler) as client:
        with pytest.raises(APIValidationError) as exc_info:
            client.classify([{"flow_id": "x"}])

    msg = str(exc_info.value)
    assert "400" in msg


# ---- Test 7: anti-drift gate DASH-07 --------------------------------


def test_api_client_does_not_import_ids_inference() -> None:
    """Gate arquitectónico DASH-07 (paper §VII).

    ``dashboard.api_client`` NUNCA importa ``ids.inference``. Si apareciera,
    el API REST se convertiría en dead code y la separación de capas
    prometida en sustentación colapsaría.

    Check line-by-line + strip → ignora comentarios y docstrings que
    mencionen ``ids.inference`` (este mismo archivo lo menciona en el
    docstring del módulo). Patrón heredado de 06-02
    ``test_classify_flows_does_not_import_fastapi``.
    """
    src = Path("dashboard/api_client.py").read_text(encoding="utf-8")
    offending: list[str] = []
    for line in src.splitlines():
        stripped = line.strip()
        # Ignora líneas vacías, comentarios y docstrings
        if not stripped:
            continue
        if stripped.startswith("#") or stripped.startswith('"') or stripped.startswith("'"):
            continue
        if stripped.startswith("from ids.inference") or stripped.startswith(
            "import ids.inference"
        ):
            offending.append(line)

    assert not offending, (
        "DASH-07 gate violado: dashboard/api_client.py importa ids.inference. "
        f"Líneas ofensivas: {offending}"
    )
