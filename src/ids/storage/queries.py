"""CRUD parametrizado para events / alerts / runs (STORE-02, STORE-03).

Regla de oro: NUNCA concatenar strings para SQL con datos del usuario.
Usar siempre parámetros posicionales (``?``) — previene SQL injection
y bugs de quoting. Las únicas f-strings permitidas aquí son para insertar
la cláusula WHERE ya construida (cadena estática) y los nombres de
columna (estáticos, no del usuario). Los valores siempre van vía ``?``.

Firma contractual de filtros (consumida por ``/events`` en 06-03):

    list_events(conn, *, attack_type=None, segment=None, risk_level=None,
                date_from=None, date_to=None, run_id=None,
                page=1, page_size=50) -> list[dict]

Sin paginación cursor-based: ``OFFSET`` es O(n) pero para demo académica
con <10k filas es suficiente (CLAUDE.md Variant A "Ship Fast").
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional


# ---- helpers ---------------------------------------------------


def _utcnow_iso() -> str:
    """ISO-8601 UTC string — formato aceptado por SQLite ``datetime()``.

    Usamos ``timezone.utc`` explícito en lugar de ``datetime.utcnow()`` porque
    ``utcnow()`` está deprecated en Python 3.12+.
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Convierte ``sqlite3.Row`` (acceso por índice + nombre) a dict plano."""
    return {k: row[k] for k in row.keys()}


# ---- runs ------------------------------------------------------


def create_run(conn: sqlite3.Connection, source: str, n_flows: int) -> int:
    """Abre un run — ``status='running'``. Retorna ``run_id`` (rowid)."""
    cur = conn.execute(
        "INSERT INTO runs (started_at, source, n_flows, status) "
        "VALUES (?, ?, ?, 'running');",
        (_utcnow_iso(), source, int(n_flows)),
    )
    return int(cur.lastrowid)


def finish_run(
    conn: sqlite3.Connection,
    run_id: int,
    n_alerts: int,
    status: str = "ok",
) -> None:
    """Cierra un run previamente abierto con ``create_run``.

    Args:
        conn: conexión activa.
        run_id: rowid retornado por ``create_run``.
        n_alerts: contador de alertas generadas por el run.
        status: ``'ok'`` o ``'error'``. Cualquier otro valor lanza ``ValueError``.

    Raises:
        ValueError: si ``status`` no es ``'ok'`` ni ``'error'``.
    """
    if status not in ("ok", "error"):
        raise ValueError(f"status must be 'ok' or 'error', got {status!r}")
    conn.execute(
        "UPDATE runs SET finished_at=?, n_alerts=?, status=? WHERE id=?;",
        (_utcnow_iso(), int(n_alerts), status, int(run_id)),
    )


def get_run_stats(conn: sqlite3.Connection, run_id: int) -> Optional[dict[str, Any]]:
    """Retorna fila de ``runs`` por ``id`` como dict, o ``None`` si no existe."""
    row = conn.execute(
        "SELECT * FROM runs WHERE id=?;", (int(run_id),)
    ).fetchone()
    return _row_to_dict(row) if row else None


# ---- events ----------------------------------------------------

# Orden fijo de columnas para el INSERT — estáticas, NO vienen del usuario,
# por eso es seguro interpolarlas en la f-string del SQL.
_EVENT_COLS = (
    "run_id", "timestamp", "flow_id", "src_ip", "dst_ip",
    "predicted_class", "confidence", "attack_type", "segment", "risk_level",
)


def insert_event(conn: sqlite3.Connection, event: dict[str, Any]) -> int:
    """Inserta una fila en ``events``. Campos faltantes → NULL (salvo ``timestamp``
    que se auto-rellena con ``_utcnow_iso()`` si no se provee).

    Args:
        conn: ``sqlite3.Connection`` obtenida de ``get_connection()``.
        event: dict con keys de ``_EVENT_COLS`` (otras ignoradas).

    Returns:
        rowid del evento insertado.
    """
    event.setdefault("timestamp", _utcnow_iso())
    values = tuple(event.get(k) for k in _EVENT_COLS)
    placeholders = ", ".join(["?"] * len(_EVENT_COLS))
    cols = ", ".join(_EVENT_COLS)
    cur = conn.execute(
        f"INSERT INTO events ({cols}) VALUES ({placeholders});",
        values,
    )
    return int(cur.lastrowid)


# ---- alerts ----------------------------------------------------

_ALERT_COLS = (
    "run_id", "timestamp", "flow_id", "label", "confidence",
    "attack_type", "segment", "risk_level",
)


def insert_alert(conn: sqlite3.Connection, alert: dict[str, Any]) -> int:
    """Inserta una fila en ``alerts``.

    Requiere ``flow_id, label, confidence, attack_type, segment, risk_level``.
    Los CHECK constraints del schema rechazarán ``segment`` no ∈ {LAN,WLAN}
    y ``risk_level`` no ∈ {bajo,medio,alto,crítico} con ``sqlite3.IntegrityError``.

    Returns:
        rowid de la alerta insertada.
    """
    alert.setdefault("timestamp", _utcnow_iso())
    values = tuple(alert.get(k) for k in _ALERT_COLS)
    placeholders = ", ".join(["?"] * len(_ALERT_COLS))
    cols = ", ".join(_ALERT_COLS)
    cur = conn.execute(
        f"INSERT INTO alerts ({cols}) VALUES ({placeholders});",
        values,
    )
    return int(cur.lastrowid)


# ---- list (events/alerts) con filtros ---------------------------


def _build_where(
    *,
    attack_type: Optional[str],
    segment: Optional[str],
    risk_level: Optional[str],
    date_from: Optional[str],
    date_to: Optional[str],
    run_id: Optional[int] = None,
) -> tuple[str, list[Any]]:
    """Construye cláusula WHERE parametrizada. Devuelve ``(sql, params)``.

    Las claves de cláusula son estáticas (nombres de columna del schema),
    por lo que las interpolamos en el f-string; los VALORES siempre van
    vía ``?`` en la lista ``params``.
    """
    clauses: list[str] = []
    params: list[Any] = []
    if attack_type is not None:
        clauses.append("attack_type = ?")
        params.append(attack_type)
    if segment is not None:
        clauses.append("segment = ?")
        params.append(segment)
    if risk_level is not None:
        clauses.append("risk_level = ?")
        params.append(risk_level)
    if date_from is not None:
        clauses.append("timestamp >= ?")
        params.append(date_from)
    if date_to is not None:
        clauses.append("timestamp <= ?")
        params.append(date_to)
    if run_id is not None:
        clauses.append("run_id = ?")
        params.append(int(run_id))
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params


def _validate_pagination(page: int, page_size: int) -> None:
    if page < 1:
        raise ValueError(f"page must be >=1, got {page}")
    if page_size < 1 or page_size > 1000:
        raise ValueError(f"page_size must be 1..1000, got {page_size}")


def list_events(
    conn: sqlite3.Connection,
    *,
    attack_type: Optional[str] = None,
    segment: Optional[str] = None,
    risk_level: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    run_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 50,
) -> list[dict[str, Any]]:
    """Lista eventos paginados con filtros opcionales (API-04).

    Orden: ``timestamp DESC, id DESC`` (recientes primero, empate → última ingesta).
    """
    _validate_pagination(page, page_size)
    where, params = _build_where(
        attack_type=attack_type, segment=segment, risk_level=risk_level,
        date_from=date_from, date_to=date_to, run_id=run_id,
    )
    offset = (page - 1) * page_size
    sql = (
        f"SELECT * FROM events {where} "
        "ORDER BY timestamp DESC, id DESC "
        "LIMIT ? OFFSET ?;"
    )
    rows = conn.execute(sql, (*params, page_size, offset)).fetchall()
    return [_row_to_dict(r) for r in rows]


def list_alerts(
    conn: sqlite3.Connection,
    *,
    attack_type: Optional[str] = None,
    segment: Optional[str] = None,
    risk_level: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    run_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 50,
) -> list[dict[str, Any]]:
    """Lista alertas paginadas con filtros opcionales (STORE-03 consumer)."""
    _validate_pagination(page, page_size)
    where, params = _build_where(
        attack_type=attack_type, segment=segment, risk_level=risk_level,
        date_from=date_from, date_to=date_to, run_id=run_id,
    )
    offset = (page - 1) * page_size
    sql = (
        f"SELECT * FROM alerts {where} "
        "ORDER BY timestamp DESC, id DESC "
        "LIMIT ? OFFSET ?;"
    )
    rows = conn.execute(sql, (*params, page_size, offset)).fetchall()
    return [_row_to_dict(r) for r in rows]


def count_events(
    conn: sqlite3.Connection,
    *,
    attack_type: Optional[str] = None,
    segment: Optional[str] = None,
    risk_level: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    run_id: Optional[int] = None,
) -> int:
    """Cuenta total (para cálculo de ``total_pages`` en ``/events`` — API-04)."""
    where, params = _build_where(
        attack_type=attack_type, segment=segment, risk_level=risk_level,
        date_from=date_from, date_to=date_to, run_id=run_id,
    )
    sql = f"SELECT COUNT(*) FROM events {where};"
    return int(conn.execute(sql, params).fetchone()[0])


__all__ = [
    "create_run",
    "finish_run",
    "get_run_stats",
    "insert_event",
    "insert_alert",
    "list_events",
    "list_alerts",
    "count_events",
]
