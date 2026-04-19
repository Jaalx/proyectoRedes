"""Submódulo storage (STORE-01..04).

Persistencia SQLite stdlib para eventos, alertas y runs de inferencia.
Consumido por ``ids.inference.classify_flows`` (06-02) y por los endpoints
de ``ids.api`` (06-03).

Decisión arquitectónica (CLAUDE.md "What NOT to Use"): NO SQLAlchemy.
``sqlite3`` stdlib es suficiente para 3 tablas de demo académica y
mantiene el constraint de instalación (``pip install -r requirements.txt``
sin dependencias extra).

Public API:
    - ``init_db(path=None)``          → crea archivo + esquema (WAL, FK ON).
    - ``get_connection(path=None)``   → context manager (commit/rollback).
    - ``insert_event(conn, dict)``    → inserta en ``events`` (retorna rowid).
    - ``insert_alert(conn, dict)``    → inserta en ``alerts`` (retorna rowid).
    - ``list_events(conn, **filters)``→ paginado (attack_type/segment/risk/date/run_id).
    - ``list_alerts(conn, **filters)``→ paginado igual a events.
    - ``count_events(conn, **filters)``→ total para cálculo de total_pages.
    - ``create_run(conn, source, n)`` → abre run (status='running').
    - ``finish_run(conn, id, n, st)`` → cierra run (status='ok'|'error').
    - ``get_run_stats(conn, run_id)`` → fila de runs como dict o None.
"""
from ids.storage.db import get_connection, init_db
from ids.storage.queries import (
    count_events,
    create_run,
    finish_run,
    get_run_stats,
    insert_alert,
    insert_event,
    list_alerts,
    list_events,
)

__all__ = [
    "init_db",
    "get_connection",
    "insert_event",
    "insert_alert",
    "list_events",
    "list_alerts",
    "count_events",
    "create_run",
    "finish_run",
    "get_run_stats",
]
