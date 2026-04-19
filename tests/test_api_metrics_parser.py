"""Tests de ids.api.metrics_parser.

El parser lee ``docs/model_metrics.md`` (generado por el notebook 04_evaluation
de Phase 5) y extrae métricas del modelo ganador para servirlas en
GET /metrics (API-05). Debe ser tolerante a placeholders ``{WINNER_TYPE}``
sin poblar (dev host sin venv lab UD) para no romper el endpoint.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from ids.api.metrics_parser import parse_model_metrics


@pytest.fixture(autouse=True)
def _clear_cache():
    """Aísla tests — ``lru_cache`` sobre ``parse_model_metrics`` podría ensuciar."""
    parse_model_metrics.cache_clear()
    yield
    parse_model_metrics.cache_clear()


def _write_metrics_md(path: Path, *, populated: bool) -> None:
    """Escribe una fixture local de ``model_metrics.md``.

    El archivo real del repo usa placeholders ``{WINNER_TYPE}`` etc. hasta que
    el notebook 04_evaluation los puebla en el venv lab UD. Aquí simulamos ambas
    formas para verificar el contrato del parser.
    """
    if populated:
        path.write_text(
            "# Métricas del modelo ganador — CRISP-DM Fase 5\n\n"
            "**Modelo ganador:** `XGBoost`\n\n"
            "## Métricas globales (holdout 20%) — MODEL-EVAL-01\n\n"
            "| Métrica | RF | XGBoost | AE |\n"
            "|---------|---:|--------:|---:|\n"
            "| Precision (macro) | 0.82 | 0.88 | 0.55 |\n"
            "| Recall (macro)    | 0.80 | 0.87 | 0.52 |\n"
            "| F1 (macro)        | 0.81 | 0.875 | 0.53 |\n"
            "| Accuracy          | 0.90 | 0.94 | 0.70 |\n"
            "| **FPR** (macro)   | 0.04 | 0.02 | 0.15 |\n",
            encoding="utf-8",
        )
    else:
        path.write_text(
            "# Métricas del modelo ganador — CRISP-DM Fase 5\n\n"
            "**Modelo ganador:** `{WINNER_TYPE}`\n\n"
            "## Métricas globales (holdout 20%) — MODEL-EVAL-01\n\n"
            "| Métrica | RF | XGBoost | AE |\n"
            "|---------|---:|--------:|---:|\n"
            "| Precision (macro) | `{P_RF}` | `{P_XGB}` | `{P_AE}` |\n"
            "| Recall (macro)    | `{R_RF}` | `{R_XGB}` | `{R_AE}` |\n"
            "| F1 (macro)        | `{F1_RF}` | `{F1_XGB}` | `{F1_AE}` |\n"
            "| Accuracy          | `{A_RF}` | `{A_XGB}` | `{A_AE}` |\n"
            "| **FPR** (macro)   | `{FPR_RF}` | `{FPR_XGB}` | `{FPR_AE}` |\n",
            encoding="utf-8",
        )


def test_parse_populated_file(tmp_path: Path) -> None:
    p = tmp_path / "m.md"
    _write_metrics_md(p, populated=True)
    m = parse_model_metrics(p)
    assert m["winner_type"] == "XGBoost"
    assert m["f1"] == pytest.approx(0.875)
    assert m["precision"] == pytest.approx(0.88)
    assert m["recall"] == pytest.approx(0.87)
    assert m["accuracy"] == pytest.approx(0.94)
    # FPR toma el mínimo (ganador = menor FPR; paper §VI-E)
    assert m["fpr"] == pytest.approx(0.02)
    assert m["source_path"] == str(p)


def test_parse_placeholder_file(tmp_path: Path) -> None:
    """Archivo con placeholders ``{X}`` retorna None para todos los nums,
    pero NO lanza — el endpoint sirve un JSON válido con null."""
    p = tmp_path / "m.md"
    _write_metrics_md(p, populated=False)
    m = parse_model_metrics(p)
    assert m["winner_type"] is None
    assert m["f1"] is None
    assert m["precision"] is None
    assert m["recall"] is None
    assert m["accuracy"] is None
    assert m["fpr"] is None
    assert m["source_path"] == str(p)


def test_parse_missing_file_raises(tmp_path: Path) -> None:
    """FileNotFoundError con mensaje informativo (endpoint lo traduce a 503)."""
    with pytest.raises(FileNotFoundError) as exc_info:
        parse_model_metrics(tmp_path / "nowhere.md")
    assert "model_metrics" in str(exc_info.value).lower()


def test_parse_mixed_populated_and_placeholder(tmp_path: Path) -> None:
    """Caso intermedio: winner_type poblado, métricas con placeholders."""
    p = tmp_path / "m.md"
    p.write_text(
        "**Modelo ganador:** `RandomForest`\n\n"
        "## Métricas globales\n\n"
        "| Métrica | RF | XGB | AE |\n"
        "|---|---|---|---|\n"
        "| F1 (macro) | `{F1_RF}` | 0.85 | `{F1_AE}` |\n"
        "| Precision (macro) | 0.90 | 0.88 | `{P_AE}` |\n",
        encoding="utf-8",
    )
    m = parse_model_metrics(p)
    assert m["winner_type"] == "RandomForest"
    # F1: un solo valor numérico (0.85) → max([0.85]) = 0.85
    assert m["f1"] == pytest.approx(0.85)
    # Precision: dos numéricos (0.90, 0.88) → max = 0.90
    assert m["precision"] == pytest.approx(0.90)


def test_parse_real_docs_file() -> None:
    """El archivo docs/model_metrics.md versionado DEBE parsearse sin crash.

    Probablemente tenga placeholders (notebook no corrido en dev host) — el
    parser devuelve None sin explotar, garantizando que GET /metrics responde
    incluso antes de que Phase 5 popule el archivo.
    """
    path = Path(__file__).resolve().parent.parent / "docs" / "model_metrics.md"
    if not path.exists():
        pytest.skip("docs/model_metrics.md no existe aún")
    m = parse_model_metrics(path)
    assert "winner_type" in m
    assert "f1" in m
    assert "source_path" in m
    assert m["source_path"] == str(path)


def test_parse_is_cached(tmp_path: Path) -> None:
    """lru_cache evita releer el archivo en cada request — performance test."""
    p = tmp_path / "m.md"
    _write_metrics_md(p, populated=True)
    m1 = parse_model_metrics(p)
    # Mutar el archivo después — el cache debería retornar lo viejo
    p.write_text("**Modelo ganador:** `Changed`\n", encoding="utf-8")
    m2 = parse_model_metrics(p)
    assert m1 is m2 or m1 == m2  # cache hit (dict can be same object or equal)
    parse_model_metrics.cache_clear()
    m3 = parse_model_metrics(p)
    assert m3["winner_type"] == "Changed"
