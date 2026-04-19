"""Tests para train_autoencoder (MODEL-TRAIN-03, 04-03).

TODOS los tests gated con @skip_if_no_tensorflow. TF/Keras ~500MB puede
faltar en dev host macOS; lab UD Python 3.11 Windows tiene todo instalado.

Fixture sintético N=500 con 80% benign + 20% DoS. Tras filtro benign,
~400 filas → 70/15/15 = 280/60/60 train/val/test. epochs=2 + batch_size=64
mantiene cada test <10s.

Import pattern: `from tests.conftest import skip_if_no_tensorflow` (no
`from conftest import ...`) — pytest carga `conftest.py` como plugin, no
como módulo importable directo. Patrón heredado de Phase 3 02-02 y
confirmado en Phase 4 04-01.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from tests.conftest import skip_if_no_tensorflow


def _make_dataset(n: int = 500, seed: int = 42) -> tuple[pd.DataFrame, pd.Series]:
    """Dataset sintético 80% benign / 20% DoS con 5 features numéricas."""
    rng = np.random.default_rng(seed)
    X = pd.DataFrame(
        {
            "feat_a": rng.standard_normal(n),
            "feat_b": rng.uniform(0, 100, n),
            "feat_c": rng.integers(0, 10, n).astype(float),
            "feat_d": rng.standard_normal(n),
            "feat_e": rng.uniform(-1, 1, n),
        }
    )
    # 80% benign para tener >=280 filas tras split 70/15/15
    y = pd.Series(np.where(rng.random(n) < 0.8, "BENIGN", "DoS"), name="Label")
    return X, y


@skip_if_no_tensorflow
def test_train_autoencoder_fits_only_on_benign_rows():
    """El autoencoder se entrena EXCLUSIVAMENTE sobre y=='BENIGN' (MODEL-TRAIN-03 criterio #3).

    Validación: contamos las filas benign en el fixture; el trainer expone
    atributos custom `n_train_benign_`, `n_val_benign_`, `n_test_benign_`
    que deben sumar exactamente el conteo de filas BENIGN (ninguna DoS
    entra al training set).
    """
    from ids.models.autoencoder import train_autoencoder

    X, y = _make_dataset()
    n_benign = int((y == "BENIGN").sum())

    model, threshold, history = train_autoencoder(
        X,
        y,
        val_split=0.15,
        test_split=0.15,
        threshold_percentile=95.0,
        epochs=2,
        batch_size=64,
    )

    # `history` es un dict de keras.callbacks.History.history con 'loss' y 'val_loss'
    assert "loss" in history
    assert "val_loss" in history
    assert len(history["loss"]) >= 1  # al menos 1 epoch (EarlyStopping puede cortar)

    # train_autoencoder debe haber rechazado las filas DoS del training set.
    # El trainer expone atributos custom (patrón análogo a `pipe.label_encoder_`
    # de 04-02 train_xgb).
    assert hasattr(model, "n_train_benign_")
    assert hasattr(model, "n_val_benign_")
    assert hasattr(model, "n_test_benign_")
    n_used = model.n_train_benign_ + model.n_val_benign_ + model.n_test_benign_
    # Tras split 70/15/15, todas las filas benign se distribuyen — ninguna DoS entra
    assert n_used == n_benign, (
        f"autoencoder usó {n_used} filas; esperado {n_benign} (solo benign)"
    )


@skip_if_no_tensorflow
@pytest.mark.parametrize("percentile", [95.0, 99.0])
def test_train_autoencoder_threshold_is_percentile_of_val_errors(percentile):
    """El threshold es np.percentile(reconstruction_error(val), percentile).

    Se valida recomputando el error sobre val manualmente y comparando.
    """
    from ids.models.autoencoder import reconstruction_error, train_autoencoder

    X, y = _make_dataset()

    model, threshold, _ = train_autoencoder(
        X,
        y,
        val_split=0.15,
        test_split=0.15,
        threshold_percentile=percentile,
        epochs=2,
        batch_size=64,
    )

    assert isinstance(threshold, float)
    assert threshold > 0.0  # MSE siempre positivo tras entrenamiento no-degenerado

    # Validación cruzada: recuperar X_val del atributo custom del model
    assert hasattr(model, "X_val_benign_")
    X_val = np.asarray(model.X_val_benign_)
    errs_val = reconstruction_error(model, X_val)
    expected_threshold = float(np.percentile(errs_val, percentile))
    # Tolerancia por floating-point (model.predict puede tener non-determinismo residual)
    assert abs(threshold - expected_threshold) < 1e-6


@skip_if_no_tensorflow
def test_reconstruction_error_returns_per_row_mse():
    """`reconstruction_error(model, X)` retorna ndarray shape (n,) con floats >= 0."""
    from ids.models.autoencoder import reconstruction_error, train_autoencoder

    X, y = _make_dataset()
    model, _, _ = train_autoencoder(
        X,
        y,
        val_split=0.15,
        test_split=0.15,
        threshold_percentile=95.0,
        epochs=2,
        batch_size=64,
    )

    X_sample = X.values[:30]  # 30 filas
    errs = reconstruction_error(model, X_sample)

    assert isinstance(errs, np.ndarray)
    assert errs.shape == (30,)
    assert errs.dtype.kind == "f"
    assert np.all(errs >= 0.0)


@skip_if_no_tensorflow
def test_autoencoder_bundle_roundtrip_keras_format(tmp_path):
    """Save → load .keras + sidecar JSON preserva el modelo y el threshold."""
    from pathlib import Path

    import keras  # type: ignore[import-not-found]

    from ids.models.autoencoder import reconstruction_error, train_autoencoder
    from ids.models.bundle import load_model_bundle, save_model_bundle

    X, y = _make_dataset()
    model, threshold, _ = train_autoencoder(
        X,
        y,
        val_split=0.15,
        test_split=0.15,
        threshold_percentile=95.0,
        epochs=2,
        batch_size=64,
    )

    bundle = {
        "model": model,
        "model_type": "autoencoder",
        "label_encoder": None,
        "feature_names": list(X.columns),
        "sklearn_version": keras.__version__,
        "threshold": threshold,
        "saved_at": "2026-04-19T00:00:00+00:00",
        "cv_mean_f1": None,
    }
    path: Path = tmp_path / "autoencoder.keras"
    save_model_bundle(bundle, path)
    assert path.exists()
    assert (tmp_path / "autoencoder.meta.json").exists()

    loaded = load_model_bundle(path)
    assert loaded["model_type"] == "autoencoder"
    assert loaded["threshold"] is not None
    assert abs(loaded["threshold"] - threshold) < 1e-6
    assert loaded["feature_names"] == list(X.columns)

    # Validación funcional: el modelo recargado reconstruye con mismo error aprox
    errs_before = reconstruction_error(model, X.values[:20])
    errs_after = reconstruction_error(loaded["model"], X.values[:20])
    np.testing.assert_allclose(errs_before, errs_after, rtol=1e-5)
