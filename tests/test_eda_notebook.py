"""Test de ejecución end-to-end del notebook EDA (MODEL-EDA-01).

Gate: NBTEST=1 (por default el test hace skip — no ralentiza ``pytest tests/``).
Requiere jupyter + nbconvert + pandas + numpy + matplotlib + seaborn instalados
(venv 3.11 con ``requirements.txt`` + ``requirements-dev.txt``).

Modo: el notebook usa ``load_or_synth`` → si no hay dataset real en
``data/raw/cicids2017/``, corre sobre el fixture sintético (reproducible con
SEED=42). Por tanto este test pasa tanto en CI/dev como en lab UD.

Uso opt-in (desde venv con jupyter):

    NBTEST=1 pytest tests/test_eda_notebook.py -v

Uso default (sin env var):

    pytest tests/test_eda_notebook.py -v
    # Esperado: 1 skipped
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

NOTEBOOK = Path(__file__).resolve().parent.parent / "notebooks" / "01_eda.ipynb"


@pytest.mark.skipif(
    os.environ.get("NBTEST") != "1",
    reason="Notebook execution test — set NBTEST=1 para ejecutarlo (~30-120s)",
)
def test_notebook_executes_end_to_end(tmp_path):
    """Ejecuta el notebook en modo headless; falla si alguna celda lanza excepción."""
    assert NOTEBOOK.exists(), f"Notebook no encontrado en {NOTEBOOK}"
    output_path = tmp_path / "01_eda_executed.ipynb"
    result = subprocess.run(
        [
            sys.executable, "-m", "jupyter", "nbconvert",
            "--execute", "--to", "notebook",
            "--ExecutePreprocessor.timeout=300",
            "--output", str(output_path),
            str(NOTEBOOK),
        ],
        capture_output=True, text=True, timeout=360,
    )
    assert result.returncode == 0, (
        f"nbconvert falló (exit={result.returncode}).\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )
    assert output_path.exists(), "El notebook ejecutado no fue emitido"
