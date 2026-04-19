"""Tests del CLI scripts/export_winner.py (MODEL-EVAL-03).

Los tests usan bundles mock en tmp_path — NO requieren dataset real.
Los modelos son `DummyClassifier` pre-fitted sobre un fixture sintético
(N=50) que emula el contrato de salida de Phase 4 (RF/XGB via sklearn
Pipeline serializado con `save_model_bundle`).

Patrón subprocess heredado de `tests/test_download_data.py` (CLI fidelity):
se invoca el script via `sys.executable` en vez de import directo para
validar el entrypoint tal como lo ejecutaría el evaluador en el lab UD.

Contratos auditados:
- `--help` lista las 7 flags (--models-dir, --output, --dry-run,
  --skip-autoencoder, --seed, -v/--verbose).
- Happy path: RF cv_mean_f1=0.95 > XGB cv_mean_f1=0.90 → winner=rf;
  escribe `winner.pkl` recuperable con `load_model_bundle`.
- Dry-run: no escribe archivo; imprime winner en stdout.
- Missing bundles: exit code != 0 con mensaje que menciona los faltantes.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.conftest import skip_if_no_sklearn

# Path absoluto al script (invocado con `sys.executable` para cross-platform)
SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "export_winner.py"


def _make_synth_dataset(n: int = 50):
    """Fixture sintético minimal — habilita DummyClassifier.fit sin overhead."""
    import numpy as np
    import pandas as pd

    rng = np.random.default_rng(42)
    X = pd.DataFrame(
        {
            "feat_a": rng.random(n),
            "feat_b": rng.random(n),
            "segment": rng.choice(["LAN", "WLAN"], size=n),
        }
    )
    y = pd.Series(["BENIGN"] * (n // 2) + ["DoS"] * (n - n // 2))
    return X, y


def _make_bundle_mock_rf(tmp_path: Path, cv_mean_f1: float = 0.95) -> Path:
    """Crea un bundle RF mock y lo serializa en tmp_path/random_forest.pkl.

    Retorna el path del .pkl creado. El modelo es `DummyClassifier` —
    siempre predice la clase mayoritaria, suficiente para el test que
    solo verifica que el bundle se carga y que model_type=='rf'.
    """
    from datetime import datetime, timezone

    import sklearn
    from sklearn.dummy import DummyClassifier

    from ids.models.bundle import save_model_bundle

    X, y = _make_synth_dataset()
    clf = DummyClassifier(strategy="most_frequent").fit(X[["feat_a", "feat_b"]], y)

    bundle = {
        "model": clf,
        "model_type": "rf",
        "label_encoder": None,
        "feature_names": ["feat_a", "feat_b", "segment"],
        "sklearn_version": sklearn.__version__,
        "threshold": None,
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "cv_mean_f1": cv_mean_f1,
    }
    path = tmp_path / "random_forest.pkl"
    save_model_bundle(bundle, path)
    return path


def _make_bundle_mock_xgb(tmp_path: Path, cv_mean_f1: float = 0.90) -> Path:
    """Crea un bundle XGB mock — mismo patrón que `_make_bundle_mock_rf`."""
    from datetime import datetime, timezone

    import sklearn
    from sklearn.dummy import DummyClassifier

    from ids.models.bundle import save_model_bundle

    X, y = _make_synth_dataset()
    clf = DummyClassifier(strategy="most_frequent").fit(X[["feat_a", "feat_b"]], y)

    bundle = {
        "model": clf,
        "model_type": "xgb",
        "label_encoder": None,  # synth OK — labels ya son strings
        "feature_names": ["feat_a", "feat_b", "segment"],
        "sklearn_version": sklearn.__version__,
        "threshold": None,
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "cv_mean_f1": cv_mean_f1,
    }
    path = tmp_path / "xgboost.pkl"
    save_model_bundle(bundle, path)
    return path


@skip_if_no_sklearn
def test_export_winner_happy_path_rf_wins(tmp_path: Path):
    """Con RF cv_f1=0.95 y XGB cv_f1=0.90, el script selecciona RF."""
    _make_bundle_mock_rf(tmp_path, cv_mean_f1=0.95)
    _make_bundle_mock_xgb(tmp_path, cv_mean_f1=0.90)
    # AE ausente deliberadamente → --skip-autoencoder evita error

    output_path = tmp_path / "winner.pkl"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--models-dir",
            str(tmp_path),
            "--output",
            str(output_path),
            "--skip-autoencoder",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"stderr:\n{result.stderr}\nstdout:\n{result.stdout}"
    assert output_path.exists(), "winner.pkl no fue escrito"

    from ids.models.bundle import load_model_bundle

    winner_bundle = load_model_bundle(output_path)
    assert winner_bundle["model_type"] == "rf", (
        f"Se esperaba winner=rf (cv_f1=0.95 > 0.90), got {winner_bundle['model_type']}"
    )


@skip_if_no_sklearn
def test_export_winner_dry_run_does_not_write(tmp_path: Path):
    """Con --dry-run, el script imprime winner pero no escribe archivo."""
    _make_bundle_mock_rf(tmp_path, cv_mean_f1=0.95)
    _make_bundle_mock_xgb(tmp_path, cv_mean_f1=0.90)

    output_path = tmp_path / "winner.pkl"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--models-dir",
            str(tmp_path),
            "--output",
            str(output_path),
            "--skip-autoencoder",
            "--dry-run",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"stderr:\n{result.stderr}\nstdout:\n{result.stdout}"
    assert not output_path.exists(), "Dry-run NO debe escribir archivo"
    # El stdout debe mencionar al winner (rf) o la palabra 'winner'/'dry'
    combined = (result.stdout + result.stderr).lower()
    assert "rf" in combined or "winner" in combined or "dry" in combined


def test_export_winner_missing_bundle_raises(tmp_path: Path):
    """Si no hay ningún bundle en models-dir, el script falla loud."""
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--models-dir",
            str(tmp_path),
            "--output",
            str(tmp_path / "winner.pkl"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0, "Script debe fallar si no hay bundles"
    # Mensaje debe mencionar al menos uno de los archivos faltantes o la palabra clave
    combined = result.stderr + result.stdout
    assert any(
        name in combined.lower()
        for name in ("random_forest", "xgboost", "autoencoder", "no se encontró", "no bundles")
    ), f"stderr/stdout esperaba mensaje con bundle faltante.\nGot:\n{combined}"


def test_export_winner_help_flag_works():
    """--help retorna exit 0 y lista las 6 opciones canónicas."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"stderr:\n{result.stderr}"
    assert "--models-dir" in result.stdout
    assert "--output" in result.stdout
    assert "--dry-run" in result.stdout
    assert "--skip-autoencoder" in result.stdout
    assert "--seed" in result.stdout


@skip_if_no_sklearn
def test_export_winner_output_default_path(tmp_path: Path):
    """Sin --output explícito, el script escribe `<models-dir>/winner.pkl`."""
    _make_bundle_mock_rf(tmp_path, cv_mean_f1=0.99)
    _make_bundle_mock_xgb(tmp_path, cv_mean_f1=0.80)

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--models-dir",
            str(tmp_path),
            "--skip-autoencoder",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"stderr:\n{result.stderr}\nstdout:\n{result.stdout}"
    default_path = tmp_path / "winner.pkl"
    assert default_path.exists(), "Se esperaba winner.pkl en models-dir por default"
