"""Tests CRUD para ids.storage.queries (STORE-02, STORE-03)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from ids.storage import (
    count_events,
    create_run,
    finish_run,
    get_connection,
    init_db,
    insert_alert,
    insert_event,
    list_alerts,
    list_events,
)


@pytest.fixture()
def db(tmp_path: Path) -> Path:
    p = tmp_path / "t.db"
    init_db(p)
    return p


def _make_alert(**overrides):
    base = dict(
        flow_id="fl-001",
        label="DoS",
        confidence=0.92,
        attack_type="dos",
        segment="LAN",
        risk_level="medio",
    )
    base.update(overrides)
    return base


def _make_event(**overrides):
    base = dict(
        flow_id="fl-001",
        src_ip="10.0.0.1",
        dst_ip="10.0.0.2",
        predicted_class="DoS",
        confidence=0.92,
        attack_type="dos",
        segment="LAN",
        risk_level="medio",
    )
    base.update(overrides)
    return base


# -- insert + roundtrip ---------------------------------------------------


def test_insert_and_list_alert_roundtrip(db: Path) -> None:
    with get_connection(db) as conn:
        insert_alert(conn, _make_alert())
    with get_connection(db) as conn:
        rows = list_alerts(conn)
    assert len(rows) == 1
    assert rows[0]["flow_id"] == "fl-001"
    assert rows[0]["label"] == "DoS"
    assert rows[0]["segment"] == "LAN"
    assert rows[0]["risk_level"] == "medio"


def test_insert_event_persists_all_columns(db: Path) -> None:
    with get_connection(db) as conn:
        insert_event(conn, _make_event())
    with get_connection(db) as conn:
        rows = list_events(conn)
    assert rows[0]["src_ip"] == "10.0.0.1"
    assert rows[0]["dst_ip"] == "10.0.0.2"
    assert rows[0]["predicted_class"] == "DoS"
    assert rows[0]["attack_type"] == "dos"
    assert rows[0]["segment"] == "LAN"


# -- filters --------------------------------------------------------------


@pytest.mark.parametrize("filter_key,filter_val,expected_n", [
    ("attack_type", "dos", 1),
    ("segment", "WLAN", 1),
    ("risk_level", "crítico", 1),
])
def test_list_events_filters(
    db: Path, filter_key: str, filter_val: str, expected_n: int
) -> None:
    with get_connection(db) as conn:
        insert_event(conn, _make_event(attack_type="dos"))
        insert_event(conn, _make_event(
            attack_type="evil_twin", segment="WLAN", risk_level="crítico",
        ))
    with get_connection(db) as conn:
        rows = list_events(conn, **{filter_key: filter_val})
    assert len(rows) == expected_n


def test_list_events_filter_by_date_range(db: Path) -> None:
    with get_connection(db) as conn:
        insert_event(conn, _make_event(timestamp="2025-01-01T00:00:00Z"))
        insert_event(conn, _make_event(timestamp="2026-01-01T00:00:00Z"))
        insert_event(conn, _make_event(timestamp="2027-01-01T00:00:00Z"))
    with get_connection(db) as conn:
        rows = list_events(
            conn,
            date_from="2025-06-01T00:00:00Z",
            date_to="2026-12-31T23:59:59Z",
        )
    assert len(rows) == 1


# -- pagination -----------------------------------------------------------


def test_list_events_pagination(db: Path) -> None:
    with get_connection(db) as conn:
        for i in range(120):
            insert_event(conn, _make_event(flow_id=f"fl-{i:03d}"))
    with get_connection(db) as conn:
        page1 = list_events(conn, page=1, page_size=50)
        page2 = list_events(conn, page=2, page_size=50)
        page3 = list_events(conn, page=3, page_size=50)
    assert len(page1) == 50
    assert len(page2) == 50
    assert len(page3) == 20
    # sin duplicados entre páginas
    ids = {r["id"] for r in page1} | {r["id"] for r in page2} | {r["id"] for r in page3}
    assert len(ids) == 120


def test_list_events_pagination_rejects_bad_args(db: Path) -> None:
    with get_connection(db) as conn:
        with pytest.raises(ValueError):
            list_events(conn, page=0)
        with pytest.raises(ValueError):
            list_events(conn, page_size=0)
        with pytest.raises(ValueError):
            list_events(conn, page_size=10_000)


def test_count_events_matches_list(db: Path) -> None:
    with get_connection(db) as conn:
        for _ in range(7):
            insert_event(conn, _make_event(attack_type="ddos"))
        for _ in range(3):
            insert_event(conn, _make_event(attack_type="dos"))
    with get_connection(db) as conn:
        assert count_events(conn) == 10
        assert count_events(conn, attack_type="ddos") == 7
        assert count_events(conn, attack_type="dos") == 3


# -- runs lifecycle -------------------------------------------------------


def test_create_and_finish_run(db: Path) -> None:
    with get_connection(db) as conn:
        rid = create_run(conn, source="api:/classify", n_flows=42)
    assert rid > 0
    with get_connection(db) as conn:
        finish_run(conn, rid, n_alerts=5, status="ok")
    with get_connection(db) as conn:
        row = conn.execute("SELECT * FROM runs WHERE id=?;", (rid,)).fetchone()
    assert row["finished_at"] is not None
    assert row["n_alerts"] == 5
    assert row["status"] == "ok"


def test_finish_run_rejects_bad_status(db: Path) -> None:
    with get_connection(db) as conn:
        rid = create_run(conn, source="t", n_flows=1)
    with get_connection(db) as conn:
        with pytest.raises(ValueError):
            finish_run(conn, rid, n_alerts=0, status="???")


# -- CHECK constraints ----------------------------------------------------


@pytest.mark.parametrize("bad_segment", ["BAD", "wlan", ""])
def test_insert_alert_rejects_bad_segment(db: Path, bad_segment: str) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        with get_connection(db) as conn:
            insert_alert(conn, _make_alert(segment=bad_segment))


@pytest.mark.parametrize("bad_risk", ["super", "low", ""])
def test_insert_alert_rejects_bad_risk_level(db: Path, bad_risk: str) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        with get_connection(db) as conn:
            insert_alert(conn, _make_alert(risk_level=bad_risk))


# -- transactionality (STORE-03) -----------------------------------------


def test_transactional_batch_insert_rolls_back(db: Path) -> None:
    with pytest.raises(RuntimeError):
        with get_connection(db) as conn:
            insert_alert(conn, _make_alert(flow_id="fl-A"))
            insert_alert(conn, _make_alert(flow_id="fl-B"))
            raise RuntimeError("boom")
    with get_connection(db) as conn:
        assert count_events(conn) == 0  # no events were touched either
        n = conn.execute("SELECT COUNT(*) FROM alerts;").fetchone()[0]
    assert n == 0  # STORE-03: transaccionalidad completa


# -- ordering -------------------------------------------------------------


def test_list_events_orders_by_timestamp_desc(db: Path) -> None:
    with get_connection(db) as conn:
        insert_event(conn, _make_event(timestamp="2026-01-01T00:00:00Z", flow_id="A"))
        insert_event(conn, _make_event(timestamp="2026-03-01T00:00:00Z", flow_id="C"))
        insert_event(conn, _make_event(timestamp="2026-02-01T00:00:00Z", flow_id="B"))
    with get_connection(db) as conn:
        rows = list_events(conn)
    assert [r["flow_id"] for r in rows] == ["C", "B", "A"]


# -- run_id FK wiring -----------------------------------------------------


def test_insert_alert_with_run_id_links_to_runs(db: Path) -> None:
    with get_connection(db) as conn:
        rid = create_run(conn, source="api:/classify", n_flows=2)
        insert_alert(conn, _make_alert(run_id=rid, flow_id="fl-A"))
    with get_connection(db) as conn:
        rows = list_alerts(conn, run_id=rid)
    assert len(rows) == 1
    assert rows[0]["run_id"] == rid
