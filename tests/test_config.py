"""Tests del paquete base `ids` y su módulo de configuración."""
from pathlib import Path

import ids
from ids import config


def test_version_is_set():
    assert ids.__version__ == "0.1.0"


def test_seed_is_42():
    # SETUP-05 — la semilla central propagada a split, SMOTE, RF, XGBoost, AE
    assert config.SEED == 42
    assert isinstance(config.SEED, int)


def test_paths_are_path_instances():
    for attr in ("ROOT", "DATA", "DATA_RAW", "DATA_INTERIM",
                 "DATA_PROCESSED", "DATA_MODELS", "DATA_CICIDS", "DATA_CAPTURES"):
        assert isinstance(getattr(config, attr), Path), f"{attr} no es Path"


def test_data_subpaths_point_to_expected_locations():
    assert config.DATA_CICIDS == config.ROOT / "data" / "raw" / "cicids2017"
    assert config.DATA_CAPTURES == config.ROOT / "data" / "raw" / "captures"
    assert config.DATA_MODELS == config.ROOT / "data" / "models"


def test_risk_submodule_is_importable():
    # El módulo scorer.py lo crea PLAN-02. Aquí solo validamos que el paquete
    # `ids.risk` exista como namespace.
    import ids.risk  # noqa: F401
