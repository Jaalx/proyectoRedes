"""Submódulo storage (STORE-01..04).

Persistencia SQLite stdlib para eventos, alertas y runs de inferencia.
Consumido por ``ids.inference.classify_flows`` (06-02) y por los endpoints
de ``ids.api`` (06-03).

Decisión arquitectónica (CLAUDE.md "What NOT to Use"): NO SQLAlchemy.
``sqlite3`` stdlib es suficiente para 3 tablas de demo académica y
mantiene el constraint de instalación (``pip install -r requirements.txt``
sin dependencias extra).

Task 1 de 06-01 expone ``init_db`` + ``get_connection``.
Task 2 de 06-01 amplía con ``insert_event``, ``insert_alert``,
``list_events``, ``list_alerts``, ``count_events``, ``create_run``,
``finish_run``, ``get_run_stats``.
"""
from ids.storage.db import get_connection, init_db

__all__ = [
    "init_db",
    "get_connection",
]
