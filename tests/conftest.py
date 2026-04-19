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


# --- Markers Phase 4 (04-01) -----------------------------------------
# Mismo patrón que `skip_if_no_nfstream`: dev host sin la dep skipea graceful;
# lab UD Python 3.11 con todas las deps instaladas corre los tests en verde.

def _has_sklearn() -> bool:
    """sklearn siempre debería estar disponible en el venv (Phase 1 pin 1.8.0);
    el marker existe por simetría + safety en CI/entornos atípicos."""
    try:
        import sklearn  # noqa: F401
        return True
    except ImportError:
        return False


def _has_xgboost() -> bool:
    """xgboost 3.2.0 requiere libomp + c-deps (falla en macOS arm64 sin brew libomp).

    `import xgboost` puede lanzar `xgboost.core.XGBoostError` (NO ImportError)
    cuando el paquete está instalado pero `libomp.dylib` no existe — el
    __init__.py de xgboost importa `.tracker` que dispara `_load_lib()` y
    crashea antes de que se complete el import top-level. Capturamos `Exception`
    para que el skip marker degrade graceful en macOS arm64 sin brew install libomp.
    """
    try:
        import xgboost  # noqa: F401
        return True
    except Exception:
        return False


def _has_tensorflow() -> bool:
    """tensorflow 2.21 es ~500MB; probable que falte en dev host.
    Keras 3 usa TF backend por default, así que este gate también protege Keras.

    Capturamos `Exception` (no solo ImportError) por simetría con `_has_xgboost`:
    TF puede lanzar excepciones no-ImportError al import (CPU-feature mismatch,
    CUDA runtime faltante, etc.). El skip marker debe degradar graceful en
    cualquier fallo de carga de la librería nativa.
    """
    try:
        import tensorflow  # noqa: F401
        return True
    except Exception:
        return False


skip_if_no_sklearn = pytest.mark.skipif(
    not _has_sklearn(),
    reason="sklearn no instalado (pin 1.8.0 en requirements.txt)",
)

skip_if_no_xgboost = pytest.mark.skipif(
    not _has_xgboost(),
    reason="xgboost no instalado (pin 3.2.0; requiere libomp en macOS)",
)

skip_if_no_tensorflow = pytest.mark.skipif(
    not _has_tensorflow(),
    reason="tensorflow no instalado (pin 2.21.0; ~500MB, probable que falte en dev host)",
)


# --- Markers Phase 5 (05-02) -----------------------------------------
# SHAP 0.51.0 es opcional según decisiones de 05-CONTEXT: `docs/limitaciones.md`
# documenta que el Autoencoder no tiene SHAP explainer estándar.
#
# Mismo patrón que los markers anteriores: dev host sin la dep skipea graceful;
# lab UD Python 3.11 con todas las deps instaladas corre los tests en verde.

def _has_shap() -> bool:
    """shap 0.51.0; requiere numpy/numba compilados.

    Puede faltar en dev host macOS arm64 o en Windows lab UD si no se instaló
    explícitamente (shap está en requirements-dev.txt, no en requirements.txt).

    Capturamos ``Exception`` (no solo ``ImportError``) por simetría con
    ``_has_xgboost`` y ``_has_tensorflow`` — shap puede fallar al import con
    errores de numba/llvmlite en Pythons recientes.
    """
    try:
        import shap  # noqa: F401
        return True
    except Exception:
        return False


skip_if_no_shap = pytest.mark.skipif(
    not _has_shap(),
    reason="shap no instalado (opcional; pip install shap==0.51.0 para activarlo)",
)


# --- Markers Phase 7 (07-01) -----------------------------------------
# Dashboard Streamlit consume 4 endpoints FastAPI via httpx + renderiza 3
# figures Plotly. Aunque plotly está pineado a 6.7.0 en requirements.txt, el
# marker existe por simetría con los otros (permite que dev hosts sin plotly
# todavía corran el resto del suite sin colectar error).
#
# Mismo patrón que los markers anteriores: dev host sin la dep skipea graceful;
# lab UD Python 3.11 con todas las deps instaladas corre los tests en verde.

def _has_plotly() -> bool:
    """plotly 6.7.0; puro Python pero pesado (~10 MB). Puede faltar en dev
    host minimal o entornos CI acotados.

    Capturamos ``Exception`` por simetría con los markers anteriores aunque
    plotly rara vez lanza no-ImportError al import.
    """
    try:
        import plotly  # noqa: F401
        return True
    except Exception:
        return False


skip_if_no_plotly = pytest.mark.skipif(
    not _has_plotly(),
    reason="plotly no instalado (pin 6.7.0 en requirements.txt)",
)


# --- Markers Phase 7 (07-02) -----------------------------------------
# ``streamlit.testing.v1.AppTest`` (disponible desde Streamlit 1.28+, pin
# 1.56.0) permite ejecutar páginas Streamlit headless contra mocks del
# IDSClient. El marker skippea graceful cuando el host dev no tiene
# streamlit instalado (dev host macOS arm64 suele correr sin streamlit;
# el gate real corre en el venv del lab UD Python 3.11).
#
# Patrón análogo a ``skip_if_no_plotly`` y a los markers de Phase 4
# (tensorflow / xgboost): ``except Exception`` por simetría, aunque
# streamlit.testing.v1 rara vez lanza no-ImportError al import.

def _has_streamlit_apptest() -> bool:
    """Detecta si ``streamlit.testing.v1.AppTest`` está importable.

    Retorna ``False`` si streamlit no está instalado o si la versión
    pineada no expone el submódulo ``testing.v1`` (edge case de pin
    1.56.0 en algunos dev hosts).
    """
    try:
        from streamlit.testing.v1 import AppTest  # noqa: F401

        return True
    except Exception:
        return False


skip_if_no_streamlit_apptest = pytest.mark.skipif(
    not _has_streamlit_apptest(),
    reason=(
        "streamlit.testing.v1.AppTest no importable "
        "(pin 1.56.0 en requirements.txt)"
    ),
)
