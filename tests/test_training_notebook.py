"""Test de ejecución end-to-end del notebook de training (MODEL-TRAIN-01/02/03).

Gate: ``NBTEST=1`` (por default el test hace skip — no ralentiza
``pytest tests/``).

Requiere (sólo cuando ``NBTEST=1``): sklearn + imblearn + xgboost + tensorflow
+ keras + jupyter + nbconvert instalados (pin Phase 1 ``requirements.txt``).

Modo: el notebook usa ``load_or_synth`` → si no hay dataset real en
``data/raw/cicids2017/``, corre sobre el fixture sintético (N=5000, reproducible
con SEED=42). Por tanto este test pasa tanto en CI/dev (si las deps ML están
instaladas) como en el venv lab UD Windows.

Duración esperada (modo synth N=5000):

- RF: ~5-15 s (``n_estimators=100``, 5-fold CV ≈ 500 fits)
- XGB: ~30-90 s (``tree_method='hist'``, 500 fits CV + 1 final)
- AE: ~20-40 s (20 epochs × 1-2 s/epoch con EarlyStopping cortando ~10)
- Serialize + summary: <5 s
- TOTAL estimado: 60-150 s (timeout del test = 300 s con margen)

Uso opt-in (desde venv con todas las deps ML)::

    NBTEST=1 pytest tests/test_training_notebook.py -v --timeout=600

Uso default (sin env var)::

    pytest tests/test_training_notebook.py -v
    # Esperado: 1 skipped
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

NOTEBOOK = Path(__file__).resolve().parent.parent / "notebooks" / "03_training.ipynb"


@pytest.mark.skipif(
    os.environ.get("NBTEST") != "1",
    reason="Notebook execution test — set NBTEST=1 para ejecutarlo (~1-3 min en modo synth)",
)
def test_notebook_executes_end_to_end(tmp_path):
    """Ejecuta el notebook de training headless; falla si alguna celda lanza excepción."""
    assert NOTEBOOK.exists(), f"Notebook no encontrado en {NOTEBOOK}"
    output_path = tmp_path / "03_training_executed.ipynb"
    result = subprocess.run(
        [
            sys.executable, "-m", "jupyter", "nbconvert",
            "--execute", "--to", "notebook",
            "--ExecutePreprocessor.timeout=300",
            "--output", str(output_path),
            str(NOTEBOOK),
        ],
        capture_output=True, text=True, timeout=420,
    )
    assert result.returncode == 0, (
        f"nbconvert falló (exit={result.returncode}).\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )
    assert output_path.exists(), "El notebook ejecutado no fue emitido"
