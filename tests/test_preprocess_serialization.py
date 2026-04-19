"""Tests unitarios de serialización del pipeline (MODEL-PREP-02).

Contrato en RESEARCH §Pattern 3 (Serialization with Metadata Bundle).
Bundle dict previene pickle-version-mismatch silencioso (PITFALLS §10):
al cargar en una venv con sklearn diferente, el consumidor compara
`bundle['sklearn_version']` vs `sklearn.__version__` y puede emitir warning.

`feature_names` se persiste para que la inferencia (Phase 6) reordene
las columnas del DataFrame de entrada: `X = X[bundle['feature_names']]`
(PITFALLS §14 — feature-name mismatch).

Los tests usan `tmp_path` de pytest para I/O aislado, sin escrituras reales
en `data/models/`.
"""
from __future__ import annotations

import datetime
from pathlib import Path

import joblib
import pytest

from ids.preprocess.pipeline import build_preprocess_pipeline
from ids.preprocess.serialization import load_pipeline, save_pipeline


def _make_pipe():
    """Fixture: pipeline construido con numeric=[a,b] y categorical=[segment]."""
    return build_preprocess_pipeline(["a", "b"], ["segment"])


def test_save_pipeline_creates_file(tmp_path: Path) -> None:
    """save_pipeline escribe el archivo destino (.pkl) en disco."""
    out = tmp_path / "out.pkl"
    save_pipeline(_make_pipe(), out, feature_names=["a", "b", "segment"])
    assert out.exists()
    assert out.is_file()


def test_save_pipeline_creates_parent_directory(tmp_path: Path) -> None:
    """Si el directorio padre no existe, save_pipeline lo crea (mkdir parents=True)."""
    out = tmp_path / "nested" / "dir" / "out.pkl"
    save_pipeline(_make_pipe(), out, feature_names=["a", "b", "segment"])
    assert out.exists()
    assert out.parent.is_dir()


def test_save_load_round_trip_bundle_keys(tmp_path: Path) -> None:
    """Bundle cargado contiene las 4 claves del contrato (PITFALLS §10)."""
    out = tmp_path / "out.pkl"
    save_pipeline(_make_pipe(), out, feature_names=["a", "b", "segment"])
    bundle = load_pipeline(out)
    assert isinstance(bundle, dict)
    assert {"pipeline", "sklearn_version", "feature_names", "saved_at"}.issubset(
        bundle.keys()
    )


def test_load_pipeline_rejects_bare_object(tmp_path: Path) -> None:
    """load_pipeline lanza ValueError ante archivos sin estructura de bundle."""
    out = tmp_path / "bad.pkl"
    joblib.dump({"not_a_pipeline": True}, out)
    with pytest.raises(ValueError, match="pipeline"):
        load_pipeline(out)


def test_load_pipeline_rejects_non_dict(tmp_path: Path) -> None:
    """load_pipeline lanza ValueError si el objeto serializado no es dict."""
    out = tmp_path / "bad2.pkl"
    joblib.dump(["not", "a", "dict"], out)
    with pytest.raises(ValueError, match="pipeline"):
        load_pipeline(out)


def test_load_pipeline_preserves_feature_names(tmp_path: Path) -> None:
    """feature_names round-trip preserva orden y tipo (list) — PITFALLS §14."""
    out = tmp_path / "out.pkl"
    names = ["a", "b", "segment"]
    save_pipeline(_make_pipe(), out, feature_names=names)
    bundle = load_pipeline(out)
    assert bundle["feature_names"] == names
    assert isinstance(bundle["feature_names"], list)


def test_save_pipeline_saved_at_is_iso8601_utc(tmp_path: Path) -> None:
    """`saved_at` es un timestamp ISO-8601 parseable con timezone UTC."""
    out = tmp_path / "out.pkl"
    save_pipeline(_make_pipe(), out, feature_names=["a", "b", "segment"])
    bundle = load_pipeline(out)
    ts = bundle["saved_at"]
    # datetime.fromisoformat acepta "+00:00" y "Z" en Python 3.11+
    parsed = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    assert parsed.tzinfo is not None
