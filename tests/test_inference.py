"""Tests de ``ids.inference`` (API-01, API-06).

Task 1 cubre la estructura base: ``AlertRecord`` inmutable, ``MockWinnerBundle``
determinístico y el loader ``_load_winner`` con ``@lru_cache`` + fallback. Task 2
cubre ``classify_flows`` end-to-end (model → risk → storage opcional).

Patron de aislamiento:
- ``_clear_lru_cache`` autouse limpia el cache entre tests (evita cross-talk del
  mock cargado en un test filtrándose al siguiente).
- ``monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")`` obliga
  al fallback mock sin requerir ``data/models/winner.pkl`` en el repo.
- Tests con ``persist=False`` NO tocan SQLite; Task 2 agregará variants ``persist=True``
  sobre ``tmp_path`` para aislamiento.
"""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ids import inference
from ids.inference import (
    AlertRecord,
    WINNER_PATH,
    _MockLabelEncoder,
    _MockModel,
    _load_winner,
    _make_mock_bundle,
)


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "flows.json"


@pytest.fixture(autouse=True)
def _clear_lru_cache():
    """Garantiza que cada test vea un estado limpio del winner cache."""
    _load_winner.cache_clear()
    yield
    _load_winner.cache_clear()


def _flows_df() -> pd.DataFrame:
    raw = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    return pd.DataFrame(raw["flows"])


# ---- AlertRecord ----------------------------------------------------


def test_alert_record_is_frozen() -> None:
    rec = AlertRecord(
        flow_id="x",
        label="dos",
        confidence=0.9,
        attack_type="dos",
        segment="LAN",
        risk_level="medio",
        timestamp="2026-04-19T00:00:00Z",
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        rec.flow_id = "y"  # type: ignore[misc]


def test_alert_record_has_expected_fields() -> None:
    fields = {f.name for f in dataclasses.fields(AlertRecord)}
    assert fields == {
        "flow_id",
        "label",
        "confidence",
        "attack_type",
        "segment",
        "risk_level",
        "timestamp",
    }


# ---- MockWinnerBundle -----------------------------------------------


def test_mock_winner_predicts_three_classes() -> None:
    df = _flows_df()
    bundle = _make_mock_bundle()
    preds = bundle["model"].predict(df)
    labels = bundle["label_encoder"].inverse_transform(preds)
    # fixture tiene f1 en {0.2, 0.95, 0.99} → 3 clases distintas
    assert set(labels) == {"benign", "dos", "deauth_80211"}


def test_mock_winner_predict_proba_rows_sum_to_one() -> None:
    df = _flows_df()
    bundle = _make_mock_bundle()
    probs = bundle["model"].predict_proba(df)
    row_sums = probs.sum(axis=1)
    np.testing.assert_allclose(row_sums, np.ones(len(df)), atol=1e-6)


def test_mock_winner_deterministic() -> None:
    df = _flows_df()
    bundle = _make_mock_bundle()
    p1 = bundle["model"].predict(df)
    p2 = bundle["model"].predict(df)
    np.testing.assert_array_equal(p1, p2)


def test_mock_winner_bundle_has_all_canonical_keys() -> None:
    b = _make_mock_bundle()
    required = {
        "model",
        "model_type",
        "label_encoder",
        "feature_names",
        "sklearn_version",
        "threshold",
        "saved_at",
        "cv_mean_f1",
    }
    assert required.issubset(b.keys())
    assert b["is_mock"] is True


def test_mock_label_encoder_inverse_transform_returns_strings() -> None:
    le = _MockLabelEncoder(["benign", "dos", "deauth_80211"])
    out = le.inverse_transform(np.array([0, 2, 1]))
    assert list(out) == ["benign", "deauth_80211", "dos"]


# ---- _load_winner lru_cache + fallback ------------------------------


def test_load_winner_fallback_when_missing(monkeypatch, tmp_path) -> None:
    nowhere = tmp_path / "nonexistent.pkl"
    monkeypatch.setattr(inference, "WINNER_PATH", nowhere)
    with pytest.warns(RuntimeWarning, match="MockWinnerBundle"):
        b = _load_winner()
    assert b.get("is_mock") is True


def test_load_winner_lru_cache_hits_once(monkeypatch, tmp_path) -> None:
    """API-06: dos llamadas a _load_winner → una sola construcción del bundle."""
    nowhere = tmp_path / "nonexistent.pkl"
    monkeypatch.setattr(inference, "WINNER_PATH", nowhere)
    calls = {"n": 0}

    original = inference._make_mock_bundle

    def tracked():
        calls["n"] += 1
        return original()

    monkeypatch.setattr(inference, "_make_mock_bundle", tracked)
    with pytest.warns(RuntimeWarning):
        b1 = _load_winner()
        b2 = _load_winner()
    assert b1 is b2  # misma instancia cacheada
    assert calls["n"] == 1  # API-06: carga única


def test_winner_path_points_to_data_models_winner_pkl() -> None:
    """Contrato: WINNER_PATH apunta a data/models/winner.pkl (paper §VI-E)."""
    assert WINNER_PATH.name == "winner.pkl"
    # parts[-2] es 'models', parts[-3] es 'data' — orden desde el leaf
    assert WINNER_PATH.parts[-2] == "models"
    assert WINNER_PATH.parts[-3] == "data"


# ---- Fixture JSON ---------------------------------------------------


def test_flows_fixture_loads_as_dataframe() -> None:
    df = _flows_df()
    assert len(df) == 3
    assert "flow_id" in df.columns
    # 3 flujos con f1 distinto para ejercer las 3 ramas del mock
    assert set(df["f1"]) == {0.2, 0.95, 0.99}


def test_flows_fixture_has_required_numeric_features() -> None:
    df = _flows_df()
    for col in ("f1", "f2", "f3", "f4"):
        assert col in df.columns, f"missing column {col!r}"
    # unicidad de flow_id
    assert df["flow_id"].is_unique
