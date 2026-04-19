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


# ---- classify_flows -------------------------------------------------


def test_classify_flows_returns_alert_records(monkeypatch, tmp_path) -> None:
    """3 flujos (1 benign + 2 attacks) → 2 AlertRecords (benigno skippeado)."""
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False)
    assert len(alerts) == 2
    assert all(isinstance(a, AlertRecord) for a in alerts)


def test_classify_flows_skips_benign(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False)
    assert all(a.label != "benign" for a in alerts)


def test_classify_flows_risk_levels(monkeypatch, tmp_path) -> None:
    """scorer.score contracts:

    - dos con conf ~0.9 → base "medio" + promote → "alto"
    - deauth_80211 con conf >=0.9 → base "crítico" + promote clamp → "crítico"
    """
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False)
    by_label = {a.label: a for a in alerts}
    assert by_label["dos"].risk_level == "alto"
    assert by_label["deauth_80211"].risk_level == "crítico"


def test_classify_flows_attaches_segment_wlan(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False, segment="WLAN")
    assert all(a.segment == "WLAN" for a in alerts)


def test_classify_flows_default_segment_is_lan(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False)
    assert all(a.segment == "LAN" for a in alerts)


def test_classify_flows_timestamp_iso8601(monkeypatch, tmp_path) -> None:
    from datetime import datetime

    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False)
    for a in alerts:
        # Python 3.11+ fromisoformat acepta 'Z' sufijo; en 3.12 lo normalizamos
        parsed = datetime.fromisoformat(a.timestamp.replace("Z", "+00:00"))
        assert parsed is not None


def test_classify_flows_confidence_is_probability(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False)
    for a in alerts:
        assert 0.0 <= a.confidence <= 1.0


def test_classify_flows_persist_false_no_db_created(monkeypatch, tmp_path) -> None:
    db = tmp_path / "never.db"
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        inference.classify_flows(df, persist=False, db_path=db)
    assert not db.exists()


def test_classify_flows_persist_true_inserts_alerts(monkeypatch, tmp_path) -> None:
    """persist=True abre tx, inserta alerts, cierra run con status='ok'."""
    from ids.storage import get_connection, list_alerts

    db = tmp_path / "t.db"
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=True, db_path=db, segment="LAN")
    assert len(alerts) == 2
    with get_connection(db) as conn:
        persisted = list_alerts(conn)
    assert len(persisted) == 2
    labels = {r["label"] for r in persisted}
    assert labels == {"dos", "deauth_80211"}


def test_classify_flows_persist_true_creates_run(monkeypatch, tmp_path) -> None:
    from ids.storage import get_connection

    db = tmp_path / "t.db"
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        inference.classify_flows(
            df, persist=True, db_path=db, source="api:/classify"
        )
    with get_connection(db) as conn:
        rows = conn.execute("SELECT * FROM runs;").fetchall()
    assert len(rows) == 1
    assert rows[0]["source"] == "api:/classify"
    assert rows[0]["n_flows"] == 3
    assert rows[0]["n_alerts"] == 2
    assert rows[0]["status"] == "ok"
    assert rows[0]["finished_at"] is not None


def test_classify_flows_persist_records_events_including_benign(
    monkeypatch, tmp_path
) -> None:
    """Todos los flujos van a `events` (incluso benign), solo ataques van a `alerts`."""
    from ids.storage import get_connection, count_events

    db = tmp_path / "t.db"
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        inference.classify_flows(df, persist=True, db_path=db)
    with get_connection(db) as conn:
        assert count_events(conn) == 3


def test_classify_flows_empty_df_returns_empty_list(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    empty = pd.DataFrame()
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(empty, persist=False)
    assert alerts == []


def test_classify_flows_injects_missing_features_as_zero(
    monkeypatch, tmp_path
) -> None:
    """Si el DF no tiene f3/f4, se rellenan con 0 y la inferencia procede."""
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = pd.DataFrame(
        {
            "flow_id": ["x1"],
            "f1": [0.95],
            "f2": [500.0],
        }
    )
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False)
    assert len(alerts) == 1
    assert alerts[0].label == "dos"


def test_classify_flows_generates_flow_id_if_missing(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = pd.DataFrame({"f1": [0.2, 0.95, 0.99], "f2": [10.0, 20.0, 30.0]})
    with pytest.warns(RuntimeWarning):
        alerts = inference.classify_flows(df, persist=False)
    flow_ids = [a.flow_id for a in alerts]
    assert all(fid.startswith("flow-") for fid in flow_ids)


def test_classify_flows_does_not_import_fastapi() -> None:
    """Anti-drift: inference.py NO depende de FastAPI ni de Streamlit.

    Si este test falla, alguien agregó ``import fastapi`` o ``import streamlit``
    al módulo — romper el gate anti-drift del paper §VII. Checkeamos los
    statements literales (no la palabra suelta, que puede aparecer en
    docstrings describiendo la arquitectura).
    """
    src = Path("src/ids/inference.py").read_text(encoding="utf-8")
    lines = [ln.strip() for ln in src.splitlines()]
    for stmt in ("import fastapi", "from fastapi", "import streamlit", "from streamlit"):
        matches = [ln for ln in lines if ln.lower().startswith(stmt)]
        assert not matches, f"Forbidden import in inference.py: {matches}"


def test_classify_flows_storage_import_is_lazy_when_persist_false(
    monkeypatch, tmp_path
) -> None:
    """persist=False NO debe importar ids.storage (test con spy en get_connection)."""
    import ids.storage

    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    original = ids.storage.get_connection
    calls = {"n": 0}

    def tracked(*args, **kwargs):
        calls["n"] += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(ids.storage, "get_connection", tracked)

    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        inference.classify_flows(df, persist=False)
    assert calls["n"] == 0  # persist=False → storage intocado


def test_classify_flows_rollbacks_on_insert_failure(monkeypatch, tmp_path) -> None:
    """Si insert_alert lanza, la transacción rollbackea — 0 filas persistidas.

    El context manager ``get_connection`` ejecuta ``rollback()`` en cualquier
    excepción (STORE-03). Tanto ``alerts`` como ``events`` y ``runs`` creados
    en la misma tx deben desaparecer.
    """
    from ids.storage import get_connection
    import ids.storage.queries as queries_mod

    db = tmp_path / "t.db"
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")

    def broken_insert_alert(conn, alert):
        raise RuntimeError("simulated DB failure")

    # Parchar al nivel del submódulo `queries` porque `classify_flows` hace
    # `from ids.storage import insert_alert` — pero el módulo `ids.storage`
    # re-exporta directamente el nombre desde `queries`, y `classify_flows`
    # re-resuelve el símbolo cada call via lazy import.
    monkeypatch.setattr(queries_mod, "insert_alert", broken_insert_alert)
    import ids.storage as storage_pkg

    monkeypatch.setattr(storage_pkg, "insert_alert", broken_insert_alert)

    df = _flows_df()
    with pytest.warns(RuntimeWarning), pytest.raises(RuntimeError):
        inference.classify_flows(df, persist=True, db_path=db)

    # La conexión se cerró con rollback → no filas persistidas. init_db()
    # crea el schema en una tx separada (ya committeada) por lo que el archivo
    # existe, pero las tablas están vacías.
    assert db.exists()
    with get_connection(db) as conn:
        n_alerts = conn.execute("SELECT COUNT(*) FROM alerts;").fetchone()[0]
        n_runs = conn.execute("SELECT COUNT(*) FROM runs;").fetchone()[0]
    assert n_alerts == 0
    # El run tambien se rollbackea por estar en la misma tx
    assert n_runs == 0


def test_classify_flows_uses_cached_model_across_calls(monkeypatch, tmp_path) -> None:
    """Dos calls a classify_flows reutilizan el mismo bundle cacheado (API-06)."""
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    calls = {"n": 0}
    original = inference._make_mock_bundle

    def tracked():
        calls["n"] += 1
        return original()

    monkeypatch.setattr(inference, "_make_mock_bundle", tracked)
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        inference.classify_flows(df, persist=False)
        inference.classify_flows(df, persist=False)
    assert calls["n"] == 1


def test_classify_flows_source_recorded_in_run(monkeypatch, tmp_path) -> None:
    """El parámetro `source` se persiste en runs.source para auditoría."""
    from ids.storage import get_connection

    db = tmp_path / "t.db"
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    df = _flows_df()
    with pytest.warns(RuntimeWarning):
        inference.classify_flows(
            df, persist=True, db_path=db, source="api:/upload:sample.pcap"
        )
    with get_connection(db) as conn:
        source = conn.execute("SELECT source FROM runs;").fetchone()[0]
    assert source == "api:/upload:sample.pcap"
