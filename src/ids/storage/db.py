"""Connection management para SQLite (STORE-01, STORE-04).

``get_connection(path)`` retorna un context manager con:
- PRAGMA journal_mode=WAL   (permite concurrent readers durante demo)
- PRAGMA foreign_keys=ON    (SQLite las tiene OFF por default — silent footgun)
- row_factory=sqlite3.Row   (acceso por nombre: ``row['flow_id']``)
- ``commit()`` al exit limpio; ``rollback()`` en excepción (STORE-03)

Patrón lazy: ``init_db()`` crea el archivo + esquema sólo cuando se llama —
no al import — para permitir que tests instancien DB en ``tmp_path`` sin
contaminar ``data/ids.db`` del repo.

CLAUDE.md §"What NOT to Use" explícito: NO SQLAlchemy, NO aiosqlite —
sqlite3 stdlib con connection-per-operation es suficiente para demo
académica (<100 rows/s, 3 tablas). FastAPI 06-03 usará ``def`` (no
``async def``) para los endpoints que tocan SQLite.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from ids.config import DB_PATH
from ids.storage.schema import ALL_DDL


def _configure_connection(conn: sqlite3.Connection) -> None:
    """Aplica PRAGMAs que deben correr en cada conexión nueva.

    - ``journal_mode=WAL`` persiste a nivel archivo (sticky tras el primer
      set) pero lo ejecutamos en cada conexión por idempotencia — SQLite
      retorna el modo actual si ya estaba en WAL, no re-crea archivo.
    - ``foreign_keys=ON`` es PER-CONNECTION en SQLite (no persiste). Sin
      esto la FK ``alerts.run_id -> runs.id`` sería declarativa pero
      no enforced — silent footgun.
    - ``row_factory=sqlite3.Row`` habilita acceso por nombre de columna
      (``row['flow_id']``) además del acceso posicional por índice.
    """
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.row_factory = sqlite3.Row


@contextmanager
def get_connection(path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    """Context manager para una conexión SQLite configurada.

    Commitea al salir normalmente; rollbackea en cualquier excepción
    (transaccionalidad — STORE-03).

    Args:
        path: ruta al archivo .db. Si ``None`` usa ``ids.config.DB_PATH``.

    Yields:
        ``sqlite3.Connection`` con PRAGMAs aplicados y ``row_factory=Row``.
    """
    target = Path(path) if path is not None else DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    # ``isolation_level="DEFERRED"`` (default): las transacciones se abren
    # en el primer INSERT/UPDATE y el context manager controla commit/rollback.
    conn = sqlite3.connect(str(target), isolation_level="DEFERRED")
    _configure_connection(conn)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(path: Optional[Path] = None) -> Path:
    """Crea archivo SQLite + esquema si no existen. Idempotente.

    Args:
        path: ruta al archivo .db. Si ``None`` usa ``ids.config.DB_PATH``.

    Returns:
        ``Path`` absoluto al archivo DB inicializado. Útil para loguearlo
        al arranque de FastAPI (``@app.on_event('startup')``).
    """
    target = Path(path) if path is not None else DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with get_connection(target) as conn:
        conn.executescript(ALL_DDL)
    return target


__all__ = ["get_connection", "init_db"]
