"""Tests de Pydantic v2 schemas (ids.api.schemas).

Contratos cubiertos (API-02, API-04, API-05):

- ``FlowIn``: requiere ``flow_id``, acepta features extra (CICIDS2017 78-col).
- ``ClassifyRequest``: valida ``segment`` Literal["LAN","WLAN"].
- ``AlertOut``: Literals en ``segment`` + ``risk_level``; ``confidence`` ∈ [0,1].
- ``EventsPage``: pagination metadata (items + total + page + page_size + total_pages).
- ``MetricsOut``: tolera placeholders (todos los campos numéricos Optional).

Defense-in-depth: los Literals + Field constraints son un gate extra sobre el
CHECK constraint del schema de ``ids.storage`` (06-01). Cualquier mutación a
los valores canónicos (``{"LAN","WLAN"}``, ``{"bajo","medio","alto","crítico"}``)
debe sincronizar TRES archivos: este schemas.py + tests/test_api_schemas.py +
schema SQLite en ``src/ids/storage/schema.py``.
"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from ids.api.schemas import (
    AlertOut,
    ClassifyRequest,
    EventOut,
    EventsPage,
    FlowIn,
    MetricsOut,
)


# ---- FlowIn ---------------------------------------------------------


def test_flow_in_requires_flow_id() -> None:
    with pytest.raises(ValidationError):
        FlowIn()  # type: ignore[call-arg]


def test_flow_in_accepts_extra_features() -> None:
    """Pydantic v2 ``extra='allow'`` preserva features arbitrarias.

    CICIDS2017 tiene ~78 columnas; no las listamos en el schema. El bundle del
    modelo (``bundle['feature_names']``) es la fuente de verdad en inference.
    """
    f = FlowIn(flow_id="x1", **{"Flow Bytes/s": 500.0, "Flow Packets/s": 10.0})
    assert f.flow_id == "x1"
    dumped = f.model_dump()
    assert dumped["Flow Bytes/s"] == 500.0
    assert dumped["Flow Packets/s"] == 10.0


def test_flow_in_accepts_optional_ip_fields() -> None:
    f = FlowIn(flow_id="x1", src_ip="10.0.0.1", dst_ip="10.0.0.2")
    assert f.src_ip == "10.0.0.1"
    assert f.dst_ip == "10.0.0.2"


def test_flow_in_rejects_empty_flow_id() -> None:
    with pytest.raises(ValidationError):
        FlowIn(flow_id="")


# ---- ClassifyRequest ------------------------------------------------


def test_classify_request_default_segment_is_lan() -> None:
    req = ClassifyRequest(flows=[])
    assert req.segment == "LAN"


def test_classify_request_validates_segment() -> None:
    with pytest.raises(ValidationError):
        ClassifyRequest(flows=[], segment="GSM")  # type: ignore[arg-type]


def test_classify_request_rejects_too_many_flows() -> None:
    # max_length=10_000 — sanidad defensiva
    flows = [FlowIn(flow_id=f"f{i}") for i in range(10_001)]
    with pytest.raises(ValidationError):
        ClassifyRequest(flows=flows)


# ---- AlertOut -------------------------------------------------------


def test_alert_out_all_fields_present() -> None:
    a = AlertOut(
        flow_id="x1",
        label="dos",
        confidence=0.9,
        attack_type="dos",
        segment="LAN",
        risk_level="medio",
        timestamp="2026-04-19T00:00:00Z",
    )
    dumped = a.model_dump()
    assert set(dumped.keys()) == {
        "flow_id", "label", "confidence", "attack_type",
        "segment", "risk_level", "timestamp",
    }


@pytest.mark.parametrize("bad_segment", ["BAD", "wlan", ""])
def test_alert_out_rejects_invalid_segment(bad_segment: str) -> None:
    with pytest.raises(ValidationError):
        AlertOut(
            flow_id="x",
            label="dos",
            confidence=0.5,
            attack_type="dos",
            segment=bad_segment,  # type: ignore[arg-type]
            risk_level="medio",
            timestamp="2026-04-19T00:00:00Z",
        )


@pytest.mark.parametrize("bad_risk", ["super", "LOW", "none", "crítico "])
def test_alert_out_rejects_invalid_risk(bad_risk: str) -> None:
    with pytest.raises(ValidationError):
        AlertOut(
            flow_id="x",
            label="dos",
            confidence=0.5,
            attack_type="dos",
            segment="LAN",
            risk_level=bad_risk,  # type: ignore[arg-type]
            timestamp="2026-04-19T00:00:00Z",
        )


@pytest.mark.parametrize("bad_conf", [-0.1, 1.1, 2.0])
def test_alert_out_rejects_confidence_out_of_range(bad_conf: float) -> None:
    with pytest.raises(ValidationError):
        AlertOut(
            flow_id="x",
            label="dos",
            confidence=bad_conf,
            attack_type="dos",
            segment="LAN",
            risk_level="medio",
            timestamp="t",
        )


@pytest.mark.parametrize("risk", ["bajo", "medio", "alto", "crítico"])
def test_alert_out_accepts_all_canonical_risk_levels(risk: str) -> None:
    a = AlertOut(
        flow_id="x",
        label="dos",
        confidence=0.5,
        attack_type="dos",
        segment="LAN",
        risk_level=risk,  # type: ignore[arg-type]
        timestamp="t",
    )
    assert a.risk_level == risk


# ---- EventOut -------------------------------------------------------


def test_event_out_accepts_optional_risk_level_none() -> None:
    """events table tiene risk_level NULLABLE (benignos no tienen alerta)."""
    e = EventOut(
        id=1,
        run_id=1,
        timestamp="2026-04-19T00:00:00Z",
        flow_id="x1",
        predicted_class="benign",
        confidence=0.95,
        attack_type=None,
        segment="LAN",
        risk_level=None,
    )
    assert e.risk_level is None


def test_event_out_rejects_bad_segment() -> None:
    with pytest.raises(ValidationError):
        EventOut(
            id=1,
            run_id=1,
            timestamp="t",
            flow_id="x1",
            predicted_class="dos",
            confidence=0.9,
            attack_type="dos",
            segment="ETHERNET",  # type: ignore[arg-type]
            risk_level="medio",
        )


# ---- EventsPage -----------------------------------------------------


def test_events_page_shape() -> None:
    p = EventsPage(items=[], total=0, page=1, page_size=50, total_pages=0)
    assert p.total == 0
    assert p.page == 1
    assert p.total_pages == 0


def test_events_page_rejects_invalid_pagination() -> None:
    with pytest.raises(ValidationError):
        EventsPage(items=[], total=-1, page=1, page_size=50, total_pages=0)
    with pytest.raises(ValidationError):
        EventsPage(items=[], total=0, page=0, page_size=50, total_pages=0)
    with pytest.raises(ValidationError):
        EventsPage(items=[], total=0, page=1, page_size=0, total_pages=0)
    with pytest.raises(ValidationError):
        EventsPage(items=[], total=0, page=1, page_size=1001, total_pages=0)


# ---- MetricsOut -----------------------------------------------------


def test_metrics_out_accepts_none_placeholders() -> None:
    """Archivo con placeholders ``{WINNER_TYPE}`` → todos los nums son None."""
    m = MetricsOut(source_path="docs/model_metrics.md")
    assert m.winner_type is None
    assert m.f1 is None
    assert m.precision is None
    assert m.recall is None
    assert m.fpr is None
    assert m.accuracy is None
    assert m.source_path == "docs/model_metrics.md"


def test_metrics_out_accepts_populated_values() -> None:
    m = MetricsOut(
        winner_type="XGBoost",
        f1=0.88,
        precision=0.90,
        recall=0.87,
        fpr=0.02,
        accuracy=0.94,
        source_path="docs/model_metrics.md",
    )
    assert m.winner_type == "XGBoost"
    assert m.f1 == 0.88


def test_metrics_out_requires_source_path() -> None:
    """source_path es obligatorio para trazabilidad (debe aparecer en respuesta)."""
    with pytest.raises(ValidationError):
        MetricsOut()  # type: ignore[call-arg]
