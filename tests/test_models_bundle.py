"""Tests de serialización bundle ModelBundle (MODEL-TRAIN-04, 04-01).

Los tests NO requieren xgboost ni tensorflow: el test de round-trip usa
un RandomForestClassifier entrenado sobre 20 filas dummy; el test de
rejected-extension usa Path sin importar modelos.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from tests.conftest import skip_if_no_sklearn


@skip_if_no_sklearn
def test_bundle_roundtrip_pkl_preserves_metadata(tmp_path: Path):
    """Save → load .pkl reconstituye las 8 keys del ModelBundle."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import LabelEncoder

    from ids.models.bundle import load_model_bundle, save_model_bundle

    rng = np.random.default_rng(42)
    X = rng.standard_normal((20, 3))
    y = np.where(rng.random(20) < 0.5, "BENIGN", "DoS")
    le = LabelEncoder().fit(y)
    clf = RandomForestClassifier(n_estimators=5, random_state=42).fit(X, le.transform(y))

    bundle = {
        "model": clf,
        "model_type": "rf",
        "label_encoder": le,
        "feature_names": ["a", "b", "c"],
        "sklearn_version": "1.8.0",
        "threshold": None,
        "saved_at": "2026-04-19T00:00:00+00:00",
        "cv_mean_f1": 0.92,
    }
    path = tmp_path / "sub" / "rf.pkl"  # fuerza mkdir de padre

    save_model_bundle(bundle, path)
    assert path.exists()

    loaded = load_model_bundle(path)
    # 8 keys presentes
    expected_keys = {
        "model", "model_type", "label_encoder", "feature_names",
        "sklearn_version", "threshold", "saved_at", "cv_mean_f1",
    }
    assert set(loaded.keys()) >= expected_keys
    assert loaded["model_type"] == "rf"
    assert loaded["feature_names"] == ["a", "b", "c"]
    assert loaded["label_encoder"] is not None
    assert loaded["threshold"] is None
    assert loaded["cv_mean_f1"] == 0.92


def test_save_model_bundle_rejects_unknown_extension(tmp_path: Path):
    """Extensión distinta a .pkl/.keras → ValueError explícito."""
    from ids.models.bundle import save_model_bundle

    bundle = {
        "model": object(),
        "model_type": "rf",
        "label_encoder": None,
        "feature_names": [],
        "sklearn_version": "1.8.0",
        "threshold": None,
        "saved_at": "2026-04-19T00:00:00+00:00",
        "cv_mean_f1": None,
    }
    with pytest.raises(ValueError, match=r"(?i)unsupported|extension|\.pkl|\.keras"):
        save_model_bundle(bundle, tmp_path / "rf.h5")


def test_load_model_bundle_rejects_malformed_pkl(tmp_path: Path):
    """Bundle sin clave 'model' o 'model_type' → ValueError explícito (fail loud)."""
    import joblib

    from ids.models.bundle import load_model_bundle

    path = tmp_path / "bad.pkl"
    joblib.dump({"oops": "no model key"}, path)

    with pytest.raises(ValueError, match=r"(?i)expected|model|bundle"):
        load_model_bundle(path)
