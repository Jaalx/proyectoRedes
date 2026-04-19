"""Tests de ids.storage.db (STORE-01, STORE-02, STORE-04)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from ids.storage.db import get_connection, init_db


def test_init_db_creates_file(tmp_path: Path) -> None:
    p = tmp_path / "t.db"
    assert not p.exists()
    out = init_db(p)
    assert out == p
    assert p.exists()


def test_init_db_enables_wal(tmp_path: Path) -> None:
    p = tmp_path / "t.db"
    init_db(p)
    with get_connection(p) as conn:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
    assert mode.lower() == "wal"


def test_init_db_enables_foreign_keys(tmp_path: Path) -> None:
    p = tmp_path / "t.db"
    init_db(p)
    with get_connection(p) as conn:
        fk = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
    assert fk == 1


def test_init_db_idempotent(tmp_path: Path) -> None:
    p = tmp_path / "t.db"
    init_db(p)
    init_db(p)  # no debe lanzar — IF NOT EXISTS
    with get_connection(p) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;"
        ).fetchall()
    names = {r[0] for r in rows}
    assert {"alerts", "events", "runs"}.issubset(names)


def test_init_db_creates_three_tables(tmp_path: Path) -> None:
    p = tmp_path / "t.db"
    init_db(p)
    with get_connection(p) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name;"
        ).fetchall()
    names = [r[0] for r in rows]
    assert names == ["alerts", "events", "runs"]


@pytest.mark.parametrize("table,required", [
    ("events", {"timestamp", "src_ip", "dst_ip", "flow_id", "predicted_class",
                "confidence", "risk_level", "attack_type", "segment", "run_id"}),
    ("alerts", {"timestamp", "flow_id", "label", "confidence", "attack_type",
                "segment", "risk_level", "run_id"}),
    ("runs",   {"id", "started_at", "finished_at", "source", "n_flows",
                "n_alerts", "status"}),
])
def test_table_schemas(tmp_path: Path, table: str, required: set[str]) -> None:
    p = tmp_path / "t.db"
    init_db(p)
    with get_connection(p) as conn:
        cols = conn.execute(f"PRAGMA table_info({table});").fetchall()
    col_names = {c[1] for c in cols}
    missing = required - col_names
    assert not missing, f"{table} missing columns: {missing}"


def test_get_connection_row_factory(tmp_path: Path) -> None:
    p = tmp_path / "t.db"
    init_db(p)
    with get_connection(p) as conn:
        assert conn.row_factory is sqlite3.Row


def test_get_connection_rolls_back_on_exception(tmp_path: Path) -> None:
    p = tmp_path / "t.db"
    init_db(p)
    # Intentar insertar con runtime error dentro del with
    with pytest.raises(RuntimeError):
        with get_connection(p) as conn:
            conn.execute(
                "INSERT INTO runs (started_at, source) VALUES (?, ?);",
                ("2026-04-19T00:00:00Z", "test"),
            )
            raise RuntimeError("simulated failure")
    # La fila no debe existir — rollback ocurrió
    with get_connection(p) as conn:
        n = conn.execute("SELECT COUNT(*) FROM runs;").fetchone()[0]
    assert n == 0
