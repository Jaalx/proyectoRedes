"""Marker compartido para tests que requieren nfstream (DATA-04).

nfstream 6.6 tiene dependencias C nativas que pueden fallar en Python 3.14
(dev host macOS arm64). `skip_if_no_nfstream` permite que el gate formal
corra en el venv del lab UD (Python 3.11 con nfstream instalado) y skipee
graceful en dev.

Patrón análogo a `NBTEST=1` gate de Phase 2 (`tests/test_eda_notebook.py`):
el gate real corre en el venv del lab; dev host pasa graceful con skip.
"""
from __future__ import annotations

import pytest


def _has_nfstream() -> bool:
    """Detecta si nfstream está importable en el intérprete actual.

    Retorna False si faltan las C deps (libpcap en macOS arm64, etc).
    """
    try:
        import nfstream  # noqa: F401
        return True
    except ImportError:
        return False


skip_if_no_nfstream = pytest.mark.skipif(
    not _has_nfstream(),
    reason="nfstream no instalado en este host (C deps pueden fallar en Python 3.14)",
)
