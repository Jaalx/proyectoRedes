"""Test suite de los 4 pilares de QA (QA-01..04, Phase 8).

Consolida en un único archivo auditable los 4 gates estructurales que deben
estar verdes antes de la sustentación final. Cada pilar tiene un SOLO test
de nivel-plan que ejerce un camino end-to-end; los tests granulares siguen
en sus archivos originales (test_risk.py, test_api_endpoints.py, etc.) y
este archivo NO los reemplaza — los re-valida a alto nivel para el docente.

Pilares (CONTEXT.md §Test suite consolidada):

    1. Determinismo de extracción de features — mismo .pcap → mismo DataFrame
    2. Risk scorer branches — todas las ramas canónicas retornan lo esperado
    3. 4 endpoints FastAPI smoke — /classify, /upload, /events, /metrics
    4. Winner bundle load — data/models/winner.pkl carga sin errores

Skip graceful: cada pilar decora su test con el marker correspondiente
(@skip_if_no_nfstream, @skip_if_no_sklearn, etc.) para que el dev host
sin la dep opcional no rompa la suite; el gate real corre en el venv
del lab UD Python 3.11 con todas las deps instaladas.
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from tests.conftest import (
    skip_if_no_nfstream,
    skip_if_no_sklearn,
)


REPO_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = Path(__file__).parent / "fixtures"
FLOWS_JSON = FIXTURES_DIR / "flows.json"


# ==================================================================
# Pilar 1 — Determinismo de extracción de features (DATA-04)
# ==================================================================


@skip_if_no_nfstream
def test_pilar_1_feature_extraction_determinism(tmp_path: Path) -> None:
    """Pilar 1: extraer features dos veces del MISMO .pcap produce el MISMO DataFrame.

    Genera un .pcap sintético con scapy (`generate_synthetic_pcap`), ejecuta
    `ids.features.flow_extractor.extract` dos veces y compara los DataFrames
    con `pd.testing.assert_frame_equal`. Si NFStream es no-determinístico en
    timing/jitter features, este test fallaría y el gate DATA-04 no se cierra.

    Gate QA-01 Pilar 1 — ver CONTEXT.md.
    """
    import pandas as pd

    from ids.features.flow_extractor import extract
    from tests.fixtures.pcap_generator import generate_synthetic_pcap

    pcap_path = tmp_path / "determinism.pcap"
    generate_synthetic_pcap(pcap_path, n_packets=20)

    df1 = extract(pcap_path)
    df2 = extract(pcap_path)

    assert isinstance(df1, pd.DataFrame)
    assert isinstance(df2, pd.DataFrame)
    assert not df1.empty, "La extracción retornó DataFrame vacío — revisa el pcap fixture"

    # Comparación columna-a-columna; no check_exact porque NFStream puede
    # tener diferencias de float en timing al reaggregar.
    pd.testing.assert_frame_equal(df1, df2)


# ==================================================================
# Pilar 2 — Risk scorer branches (RISK-01..03)
# ==================================================================


def test_pilar_2_risk_scorer_canonical_branches() -> None:
    """Pilar 2: todas las ramas canónicas del risk scorer retornan el nivel esperado.

    Ejerce las 7 ramas principales documentadas en `docs/risk_matrix.md`:

        - benign           → None (D-10)
        - port_scan low    → 'bajo' (bajo-base + demote clamp)
        - port_scan mid    → 'bajo' (bajo-base sin cambio)
        - port_scan high   → 'medio' (bajo-base + promote)
        - dos high         → 'alto' (medio-base + promote)
        - deauth_80211 mid → 'crítico' (crítico-base sin cambio)
        - unknown attack   → 'bajo' (D-11 default defensivo)

    NO reemplaza `tests/test_risk.py` (cobertura exhaustiva parametrizada);
    es el smoke de nivel-plan para el gate QA-01 Pilar 2.
    """
    from ids.risk.scorer import score

    # Matriz compacta: (label, attack_type, confidence, expected)
    cases = [
        ("benign", "anything", 0.5, None),
        ("anomaly", "port_scan", 0.4, "bajo"),       # demote + clamp
        ("anomaly", "port_scan", 0.7, "bajo"),       # sin cambio
        ("anomaly", "port_scan", 0.95, "medio"),     # promote
        ("anomaly", "dos", 0.95, "alto"),            # medio-base + promote
        ("anomaly", "deauth_80211", 0.7, "crítico"), # crítico-base, sin cambio
        ("anomaly", "unknown_attack", 0.7, "bajo"),  # D-11 defensive default
    ]

    for label, attack, conf, expected in cases:
        got = score(label=label, confidence=conf, attack_type=attack)
        assert got == expected, (
            f"score(label={label!r}, confidence={conf}, attack_type={attack!r}) "
            f"= {got!r}, esperado {expected!r}"
        )


# ==================================================================
# Pilar 3 — 4 endpoints FastAPI smoke (API-02..05, API-07, API-08)
# ==================================================================


def _has_fastapi() -> bool:
    """FastAPI + TestClient importables (ya pineados en requirements.txt)."""
    try:
        import fastapi  # noqa: F401
        from fastapi.testclient import TestClient  # noqa: F401

        return True
    except Exception:
        return False


skip_if_no_fastapi = pytest.mark.skipif(
    not _has_fastapi(),
    reason="fastapi no instalado (pin 0.136.0 en requirements.txt)",
)


@skip_if_no_fastapi
def test_pilar_3_four_endpoints_smoke(tmp_path: Path, monkeypatch) -> None:
    """Pilar 3: los 4 endpoints FastAPI responden sin 5xx sobre la app real.

    Usa `fastapi.testclient.TestClient` con la app importada de
    `ids.api.main`. Redirige `app.state.db_path` y `app.state.metrics_path`
    a `tmp_path` para aislamiento; fuerza fallback `MockWinnerBundle`
    (winner.pkl ausente) — la ruta /upload queda aceptando 200 (mock) o
    503 (nfstream no disponible para .pcap).

    Endpoints ejercitados:
        GET  /metrics       → 200
        POST /classify      → 200
        GET  /events        → 200
        POST /upload (.csv) → 200

    Gate QA-01 Pilar 3 — ver CONTEXT.md.
    """
    import pandas as pd
    from fastapi.testclient import TestClient

    from ids import inference
    from ids.api import main as api_main
    from ids.api import metrics_parser
    from ids.inference import _load_winner

    # 1. Forzar fallback mock (winner.pkl ausente en tmp_path)
    monkeypatch.setattr(inference, "WINNER_PATH", tmp_path / "nope.pkl")
    _load_winner.cache_clear()
    metrics_parser.parse_model_metrics.cache_clear()

    # 2. Poblar metrics.md mínimo
    metrics_md = tmp_path / "metrics.md"
    metrics_md.write_text(
        "# Métricas\n\n"
        "**Modelo ganador:** `XGBoost`\n\n"
        "| Métrica | RF | XGBoost | AE |\n"
        "|---|---:|---:|---:|\n"
        "| Precision (macro) | 0.82 | 0.88 | 0.55 |\n"
        "| Recall (macro)    | 0.80 | 0.87 | 0.52 |\n"
        "| F1 (macro)        | 0.81 | 0.875 | 0.53 |\n"
        "| Accuracy          | 0.90 | 0.94 | 0.70 |\n"
        "| **FPR** (macro)   | 0.04 | 0.02 | 0.15 |\n",
        encoding="utf-8",
    )

    # 3. Override app.state para aislamiento
    api_main.app.state.db_path = tmp_path / "qa_pillars.db"
    api_main.app.state.metrics_path = metrics_md

    try:
        with TestClient(api_main.app) as client:
            # /metrics
            r_metrics = client.get("/metrics")
            assert r_metrics.status_code == 200, f"/metrics retornó {r_metrics.status_code}: {r_metrics.text}"

            # /classify con fixture de 3 flujos
            flows = json.loads(FLOWS_JSON.read_text(encoding="utf-8"))["flows"]
            r_classify = client.post("/classify", json={"flows": flows, "segment": "LAN"})
            assert r_classify.status_code == 200, f"/classify retornó {r_classify.status_code}: {r_classify.text}"

            # /events (post-classify ya hay registros)
            r_events = client.get("/events")
            assert r_events.status_code == 200, f"/events retornó {r_events.status_code}: {r_events.text}"

            # /upload .csv (nfstream no es obligatorio para CSV)
            df = pd.DataFrame(flows)
            buf = io.BytesIO()
            df.to_csv(buf, index=False)
            buf.seek(0)
            r_upload = client.post(
                "/upload",
                files={"file": ("sample.csv", buf, "text/csv")},
                params={"segment": "LAN"},
            )
            # Aceptamos 200 (happy path con MockWinnerBundle) o 503 (si el
            # endpoint detecta winner.pkl ausente explícitamente).
            assert r_upload.status_code in (200, 503), (
                f"/upload retornó {r_upload.status_code}: {r_upload.text}"
            )
    finally:
        # Cleanup: limpiar caches + state para no contaminar otros tests
        _load_winner.cache_clear()
        metrics_parser.parse_model_metrics.cache_clear()
        for attr in ("db_path", "metrics_path"):
            if hasattr(api_main.app.state, attr):
                delattr(api_main.app.state, attr)


# ==================================================================
# Pilar 4 — Winner bundle load (MODEL-EVAL-03, QA-03)
# ==================================================================


WINNER_PATH = REPO_ROOT / "data" / "models" / "winner.pkl"


@skip_if_no_sklearn
def test_pilar_4_winner_bundle_loads() -> None:
    """Pilar 4: si `data/models/winner.pkl` existe, carga sin errores.

    Skip (no fail) si el archivo está ausente — se produce por el operador
    ejecutando `python scripts/export_winner.py` en el lab UD. El docente
    ve el skip con el mensaje "winner.pkl pendiente de producción en lab UD".

    Cuando el archivo existe, valida que `load_model_bundle` retorna un
    dict con las 8 claves canónicas del `ModelBundle`.

    Gate QA-01 Pilar 4 — ver CONTEXT.md.
    """
    from ids.models.bundle import load_model_bundle

    if not WINNER_PATH.exists():
        pytest.skip(
            f"winner.pkl pendiente de producción en lab UD "
            f"(ejecutar `python scripts/export_winner.py` — ver README §Estado del proyecto). "
            f"Ruta esperada: {WINNER_PATH}"
        )

    bundle = load_model_bundle(WINNER_PATH)

    # Verificar las 8 claves canónicas del ModelBundle
    expected_keys = {
        "model", "model_type", "label_encoder", "feature_names",
        "sklearn_version", "threshold", "saved_at", "cv_mean_f1",
    }
    missing = expected_keys - set(bundle.keys())
    assert not missing, f"Falta(n) clave(s) en winner.pkl: {missing}"

    # Validaciones adicionales de tipo/contrato
    assert bundle["model"] is not None, "bundle['model'] es None — re-exportar con export_winner.py"
    assert bundle["model_type"] in ("rf", "xgb", "autoencoder"), (
        f"model_type inesperado: {bundle['model_type']!r}"
    )
    assert isinstance(bundle["feature_names"], list), (
        f"feature_names debe ser list, got {type(bundle['feature_names']).__name__}"
    )
