"""Esquema SQLite para events / alerts / runs (STORE-02).

Las 3 tablas capturan el flujo de inferencia documentado en el paper §VI-F:
- ``runs``    : una fila por invocación a ``classify_flows()`` (batch o upload)
- ``events``  : una fila por flujo procesado (todos, incluso benignos)
- ``alerts``  : una fila por flujo clasificado como NO-benigno (subset de events)

FK ``alerts.run_id -> runs.id`` permite auditar qué run produjo qué alerta
(útil para ``/events?run_id=N`` durante sustentación).

INDEX creados en columnas de filtrado típico de ``/events`` (attack_type,
segment, risk_level, timestamp) para que la paginación no haga full-scan
cuando crezca el historial.

Cualquier cambio a este esquema requiere bumpear un campo de versión del
bundle de metadata en ``docs/architecture.md`` (DOC-03, Phase 5) — pero en
esta fase NO agregamos migrations porque es demo académica (CLAUDE.md
"What NOT to Use: SQLAlchemy / Alembic").

CHECK constraints:
- ``segment IN ('LAN','WLAN')``       — alineado con ``ids.features.segment.add_segment``
- ``risk_level IN ('bajo','medio','alto','crítico')`` — alineado con
  ``ids.risk.scorer`` (Phase 1 01-02, 4 niveles en español por audiencia
  académica colombiana). Guard-rail barato contra typos en 06-02.
"""
from __future__ import annotations

CREATE_RUNS = """
CREATE TABLE IF NOT EXISTS runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT    NOT NULL,           -- ISO-8601 UTC
    finished_at TEXT,                       -- NULL mientras corre
    source      TEXT    NOT NULL,           -- 'api:/classify' | 'api:/upload:<name>' | 'notebook'
    n_flows     INTEGER NOT NULL DEFAULT 0,
    n_alerts    INTEGER NOT NULL DEFAULT 0,
    status      TEXT    NOT NULL DEFAULT 'running'   -- 'running' | 'ok' | 'error'
);
"""

CREATE_EVENTS = """
CREATE TABLE IF NOT EXISTS events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          INTEGER,
    timestamp       TEXT    NOT NULL,                    -- ISO-8601 UTC
    flow_id         TEXT    NOT NULL,
    src_ip          TEXT,
    dst_ip          TEXT,
    predicted_class TEXT    NOT NULL,
    confidence      REAL    NOT NULL,
    attack_type     TEXT,
    segment         TEXT    NOT NULL CHECK (segment IN ('LAN','WLAN')),
    risk_level      TEXT    CHECK (risk_level IN ('bajo','medio','alto','crítico') OR risk_level IS NULL),
    FOREIGN KEY (run_id) REFERENCES runs(id) ON DELETE CASCADE
);
"""

CREATE_ALERTS = """
CREATE TABLE IF NOT EXISTS alerts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          INTEGER,
    timestamp       TEXT    NOT NULL,
    flow_id         TEXT    NOT NULL,
    label           TEXT    NOT NULL,           -- clase predicha (p.ej. 'DoS','PortScan')
    confidence      REAL    NOT NULL,
    attack_type     TEXT    NOT NULL,
    segment         TEXT    NOT NULL CHECK (segment IN ('LAN','WLAN')),
    risk_level      TEXT    NOT NULL CHECK (risk_level IN ('bajo','medio','alto','crítico')),
    FOREIGN KEY (run_id) REFERENCES runs(id) ON DELETE CASCADE
);
"""

CREATE_INDEXES = """
CREATE INDEX IF NOT EXISTS idx_events_attack  ON events(attack_type);
CREATE INDEX IF NOT EXISTS idx_events_segment ON events(segment);
CREATE INDEX IF NOT EXISTS idx_events_risk    ON events(risk_level);
CREATE INDEX IF NOT EXISTS idx_events_ts      ON events(timestamp);
CREATE INDEX IF NOT EXISTS idx_alerts_attack  ON alerts(attack_type);
CREATE INDEX IF NOT EXISTS idx_alerts_segment ON alerts(segment);
CREATE INDEX IF NOT EXISTS idx_alerts_risk    ON alerts(risk_level);
CREATE INDEX IF NOT EXISTS idx_alerts_ts      ON alerts(timestamp);
"""

ALL_DDL = "\n".join([CREATE_RUNS, CREATE_EVENTS, CREATE_ALERTS, CREATE_INDEXES])

__all__ = [
    "CREATE_RUNS",
    "CREATE_EVENTS",
    "CREATE_ALERTS",
    "CREATE_INDEXES",
    "ALL_DDL",
]
