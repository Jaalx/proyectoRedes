"""Test de ejecución end-to-end del notebook de evaluación (MODEL-EVAL-01..06).

Gate: ``NBTEST=1`` (por default el test hace skip — no ralentiza
``pytest tests/``).

Requiere (sólo cuando ``NBTEST=1``): los 3 bundles existentes en
``data/models/`` (producidos por ``03_training.ipynb``) + sklearn +
imblearn + xgboost + tensorflow + keras + scipy + (opcional) shap +
jupyter + nbconvert instalados (pin Phase 1 ``requirements.txt``).

Modo:

- **Synth:** si no hay dataset real en ``data/raw/cicids2017/``, el notebook
  carga los 3 bundles pero re-construye ``X_test`` desde el fixture sintético
  (N=5000, ``SEED=42``). Re-score sobre 1000 filas es rápido.
- **Real:** si ``data/raw/cicids2017/`` tiene CSVs, ``X_test`` viene del split
  80/20 real (idéntico ``SEED`` que training → bit-a-bit mismo holdout).

Duración esperada (modo synth):

- Load 3 bundles: <5 s
- Scoring RF + XGB + AE sobre X_test: ~15-30 s
- Confusion matrices + ROC + PR (6 displays): ~10-20 s
- Paired t-test (5-fold CV re-score con pipes cargados): ~30-60 s
- SHAP (si instalado, opcional): ~20-40 s
- Segment breakdown + cross-dataset: <15 s
- Winner export + summary: <5 s
- TOTAL estimado: 60-180 s (timeout del test = 300 s con margen)

Uso opt-in (desde venv con todas las deps ML)::

    NBTEST=1 pytest tests/test_evaluation_notebook.py -v --timeout=600

Uso default (sin env var)::

    pytest tests/test_evaluation_notebook.py -v
    # Esperado: 1 skipped
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

NOTEBOOK = Path(__file__).resolve().parent.parent / "notebooks" / "04_evaluation.ipynb"


@pytest.mark.skipif(
    os.environ.get("NBTEST") != "1",
    reason="Notebook execution test — set NBTEST=1 para ejecutarlo (~1-3 min en modo synth)",
)
def test_evaluation_notebook_executes_end_to_end(tmp_path):
    """Ejecuta el notebook de evaluación headless; falla si alguna celda lanza excepción."""
    assert NOTEBOOK.exists(), f"Notebook no encontrado en {NOTEBOOK}"
    output_path = tmp_path / "04_evaluation_executed.ipynb"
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
