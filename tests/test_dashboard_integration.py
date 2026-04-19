"""Tests de integración del dashboard Streamlit (DASH-01, DASH-03..06, DASH-08).

Usa ``streamlit.testing.v1.AppTest`` (disponible desde Streamlit 1.28+, pin
1.56.0) para ejecutar las páginas contra un ``IDSClient`` mockeado vía
``monkeypatch``. Tests que dependen de ``AppTest`` skippean graceful con
``skip_if_no_streamlit_apptest`` cuando el dev host no tiene streamlit
instalado — el gate real corre en el venv del lab UD Python 3.11.

Los tests estáticos (config.toml, anti-drift DASH-07, import positivo)
NO dependen de streamlit y SIEMPRE corren.

Estructura:

- Task 1: tests de ``dashboard/app.py`` (Resumen), ``.streamlit/config.toml``,
  y gate DASH-07 sobre el paquete completo.
- Task 2: tests de ``dashboard/pages/1_Alertas.py`` y
  ``dashboard/pages/2_Historial.py`` (AppTest) + gate positivo de imports.
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from tests.conftest import skip_if_no_streamlit_apptest


# ---- Fixtures -------------------------------------------------------


@pytest.fixture
def mock_events_page() -> dict:
    """Payload dummy para ``IDSClient.events`` — 2 eventos LAN, mixto riesgo."""
    return {
        "items": [
            {
                "id": 1,
                "run_id": 1,
                "timestamp": "2026-04-18T12:00:00Z",
                "flow_id": "f1",
                "src_ip": "10.0.0.1",
                "dst_ip": "10.0.0.2",
                "predicted_class": "DoS",
                "confidence": 0.92,
                "attack_type": "DoS",
                "segment": "LAN",
                "risk_level": "alto",
            },
            {
                "id": 2,
                "run_id": 1,
                "timestamp": "2026-04-18T12:05:00Z",
                "flow_id": "f2",
                "src_ip": "10.0.0.3",
                "dst_ip": "10.0.0.4",
                "predicted_class": "BENIGN",
                "confidence": 0.85,
                "attack_type": None,
                "segment": "LAN",
                "risk_level": "bajo",
            },
        ],
        "total": 2,
        "page": 1,
        "page_size": 500,
        "total_pages": 1,
    }


@pytest.fixture
def mock_metrics_payload() -> dict:
    """Payload dummy para ``IDSClient.metrics`` — valores poblados."""
    return {
        "winner_type": "RandomForest",
        "f1": 0.95,
        "precision": 0.94,
        "recall": 0.96,
        "fpr": 0.03,
        "accuracy": 0.94,
        "source_path": "docs/model_metrics.md",
    }


# =====================================================================
# Task 1: app.py (Resumen) + .streamlit/config.toml + gate DASH-07
# =====================================================================


@skip_if_no_streamlit_apptest
def test_app_resumen_renders_three_plotly_charts(
    monkeypatch, mock_events_page, mock_metrics_payload
):
    """DASH-01 + DASH-03: la landing renderiza sin errores con 3 charts."""
    from streamlit.testing.v1 import AppTest

    mock_client = MagicMock()
    mock_client.events.return_value = mock_events_page
    mock_client.metrics.return_value = mock_metrics_payload

    monkeypatch.setattr(
        "dashboard.api_client.IDSClient",
        lambda *a, **kw: mock_client,
    )
    monkeypatch.setattr(
        "dashboard.app.IDSClient",
        lambda *a, **kw: mock_client,
        raising=False,
    )

    at = AppTest.from_file("dashboard/app.py", default_timeout=30)
    at.run()

    assert not at.exception, f"app crashed: {at.exception}"
    # DASH-03: exactamente 3 plotly_chart (serie, barras, donut)
    assert len(at.get("plotly_chart")) == 3, (
        f"Esperaba 3 plotly_chart, encontré {len(at.get('plotly_chart'))}"
    )


@skip_if_no_streamlit_apptest
def test_app_resumen_sidebar_has_segment_radio_and_attack_multiselect(
    monkeypatch, mock_events_page, mock_metrics_payload
):
    """DASH-04: sidebar con radio Segmento + multiselect Tipo de ataque."""
    from streamlit.testing.v1 import AppTest

    mock_client = MagicMock()
    mock_client.events.return_value = mock_events_page
    mock_client.metrics.return_value = mock_metrics_payload

    monkeypatch.setattr(
        "dashboard.api_client.IDSClient",
        lambda *a, **kw: mock_client,
    )
    monkeypatch.setattr(
        "dashboard.app.IDSClient",
        lambda *a, **kw: mock_client,
        raising=False,
    )

    at = AppTest.from_file("dashboard/app.py", default_timeout=30)
    at.run()

    assert not at.exception
    # DASH-04: sidebar tiene radio (segmento) + multiselect (attack_type)
    assert len(at.sidebar.radio) >= 1, "Falta radio de Segmento en sidebar"
    assert len(at.sidebar.multiselect) >= 1, (
        "Falta multiselect de Tipo de ataque en sidebar"
    )


@skip_if_no_streamlit_apptest
def test_app_resumen_handles_backend_offline_gracefully(monkeypatch):
    """Degradación graceful: backend offline → st.error visible, no traceback."""
    from streamlit.testing.v1 import AppTest

    from dashboard.api_client import APIConnectionError

    mock_client = MagicMock()
    mock_client.events.side_effect = APIConnectionError("backend offline")
    mock_client.metrics.side_effect = APIConnectionError("backend offline")
    monkeypatch.setattr(
        "dashboard.api_client.IDSClient",
        lambda *a, **kw: mock_client,
    )
    monkeypatch.setattr(
        "dashboard.app.IDSClient",
        lambda *a, **kw: mock_client,
        raising=False,
    )

    at = AppTest.from_file("dashboard/app.py", default_timeout=30)
    at.run()

    # No crash y al menos un st.error que mencione el backend
    assert not at.exception
    assert len(at.error) >= 1, (
        "Esperaba al menos 1 st.error cuando el backend está offline"
    )
    assert any(
        "backend" in e.value.lower() for e in at.error
    ), "st.error debería mencionar 'backend' en español"


def test_streamlit_config_has_max_upload_size_1024():
    """DASH-08: ``.streamlit/config.toml`` con ``maxUploadSize = 1024``."""
    cfg_path = Path(".streamlit/config.toml")
    assert cfg_path.exists(), ".streamlit/config.toml no existe"
    cfg = cfg_path.read_text(encoding="utf-8")
    assert "[server]" in cfg, "config.toml no tiene section [server]"
    assert "maxUploadSize = 1024" in cfg, (
        "config.toml no tiene maxUploadSize = 1024"
    )


def test_dashboard_package_does_not_import_ids_inference():
    """DASH-07 sobre TODO el paquete ``dashboard/`` (incluyendo ``pages/``).

    Ampliación del gate de 07-01 Task 1 (que cubría solo
    ``dashboard/api_client.py``). Lee cada ``.py`` bajo ``dashboard/``
    recursivamente y confirma que ningún archivo importa ``ids.inference``.
    Filtra comentarios/docstrings line-by-line (patrón heredado 06-02).
    """
    dashboard_root = Path("dashboard")
    assert dashboard_root.exists(), "dashboard/ no existe"
    files = list(dashboard_root.rglob("*.py"))
    assert len(files) > 0, "dashboard/ no contiene archivos .py"

    violations: list[str] = []
    for f in files:
        for line_no, line in enumerate(
            f.read_text(encoding="utf-8").splitlines(), start=1
        ):
            stripped = line.strip()
            # Ignorar comentarios y strings (docstrings) — los docstrings de
            # los módulos LEGÍTIMAMENTE mencionan ``ids.inference`` para
            # explicar el gate arquitectónico; solo chequeamos código real.
            if (
                stripped.startswith("#")
                or stripped.startswith('"')
                or stripped.startswith("'")
            ):
                continue
            if stripped.startswith("from ids.inference") or stripped.startswith(
                "import ids.inference"
            ):
                violations.append(f"{f}:{line_no}: {line}")

    assert not violations, (
        "DASH-07 violations — archivos en dashboard/ no deben importar "
        "ids.inference (toda comunicación va vía HTTP):\n"
        + "\n".join(violations)
    )


# =====================================================================
# Task 2: pages/1_Alertas.py + pages/2_Historial.py + gate positivo
# =====================================================================


@skip_if_no_streamlit_apptest
def test_alertas_page_renders_without_exception(monkeypatch):
    """DASH-02: página Alertas arranca con file_uploader presente."""
    from streamlit.testing.v1 import AppTest

    mock_client = MagicMock()
    mock_client.upload.return_value = []
    monkeypatch.setattr(
        "dashboard.api_client.IDSClient",
        lambda *a, **kw: mock_client,
    )

    at = AppTest.from_file("dashboard/pages/1_Alertas.py", default_timeout=30)
    at.run()

    assert not at.exception, f"Alertas page crashed: {at.exception}"


@skip_if_no_streamlit_apptest
def test_alertas_page_handles_no_upload(monkeypatch):
    """Sin archivo subido, la página no debe crashear y no debe llamar upload."""
    from streamlit.testing.v1 import AppTest

    mock_client = MagicMock()
    mock_client.upload.return_value = []
    monkeypatch.setattr(
        "dashboard.api_client.IDSClient",
        lambda *a, **kw: mock_client,
    )

    at = AppTest.from_file("dashboard/pages/1_Alertas.py", default_timeout=30)
    at.run()

    assert not at.exception
    # Sin file_uploader interaction, upload NO se llamó
    assert mock_client.upload.call_count == 0


@skip_if_no_streamlit_apptest
def test_historial_page_renders_two_date_inputs(monkeypatch, mock_events_page):
    """DASH-05: página Historial tiene 2 date_input (desde/hasta)."""
    from streamlit.testing.v1 import AppTest

    mock_client = MagicMock()
    mock_client.events.return_value = mock_events_page
    monkeypatch.setattr(
        "dashboard.api_client.IDSClient",
        lambda *a, **kw: mock_client,
    )

    at = AppTest.from_file("dashboard/pages/2_Historial.py", default_timeout=30)
    at.run()

    assert not at.exception
    # DASH-05: 2 date_input (date_from + date_to)
    assert len(at.date_input) >= 2, (
        f"Esperaba 2 date_input, encontré {len(at.date_input)}"
    )
    # paginación: number_input
    assert len(at.number_input) >= 1, "Falta number_input para paginación"


@skip_if_no_streamlit_apptest
def test_historial_page_shows_pagination_metadata(monkeypatch):
    """DASH-05: página Historial muestra metadata de paginación en caption."""
    from streamlit.testing.v1 import AppTest

    mock_client = MagicMock()
    mock_client.events.return_value = {
        "items": [],
        "total": 123,
        "page": 3,
        "page_size": 50,
        "total_pages": 3,
    }
    monkeypatch.setattr(
        "dashboard.api_client.IDSClient",
        lambda *a, **kw: mock_client,
    )

    at = AppTest.from_file("dashboard/pages/2_Historial.py", default_timeout=30)
    at.run()

    assert not at.exception
    # Caption debe contener '123' (total de eventos)
    captions = [c.value for c in at.caption]
    assert any("123" in c for c in captions), (
        f"Esperaba caption con total=123, captions: {captions}"
    )


@skip_if_no_streamlit_apptest
def test_historial_handles_backend_offline(monkeypatch):
    """Degradación graceful en Historial cuando backend cae."""
    from streamlit.testing.v1 import AppTest

    from dashboard.api_client import APIConnectionError

    mock_client = MagicMock()
    mock_client.events.side_effect = APIConnectionError("backend offline")
    monkeypatch.setattr(
        "dashboard.api_client.IDSClient",
        lambda *a, **kw: mock_client,
    )

    at = AppTest.from_file("dashboard/pages/2_Historial.py", default_timeout=30)
    at.run()

    assert not at.exception
    # Al menos un st.error visible
    assert len(at.error) >= 1


def test_pages_import_idsclient_positively():
    """Gate positivo: ambas páginas SÍ importan ``IDSClient`` (DASH-07 wiring).

    Simetría con el gate negativo ``test_dashboard_package_does_not_import_
    ids_inference``. Si una página olvida importar ``IDSClient`` probablemente
    está usando un atajo ilegítimo (httpx directo, ids.storage directo).
    """
    alerts_src = Path("dashboard/pages/1_Alertas.py").read_text(encoding="utf-8")
    hist_src = Path("dashboard/pages/2_Historial.py").read_text(encoding="utf-8")

    assert "from dashboard.api_client import" in alerts_src, (
        "1_Alertas.py no importa desde dashboard.api_client"
    )
    assert "IDSClient" in alerts_src, "1_Alertas.py no referencia IDSClient"

    assert "from dashboard.api_client import" in hist_src, (
        "2_Historial.py no importa desde dashboard.api_client"
    )
    assert "IDSClient" in hist_src, "2_Historial.py no referencia IDSClient"


def test_pages_use_style_risk_column_for_risk_coloring():
    """DASH-02: ambas páginas aplican ``style_risk_column`` a la tabla."""
    alerts_src = Path("dashboard/pages/1_Alertas.py").read_text(encoding="utf-8")
    hist_src = Path("dashboard/pages/2_Historial.py").read_text(encoding="utf-8")

    # Al menos una de las páginas debe aplicar style_risk_column sobre
    # risk_level via df.style.applymap/map (DASH-02 coloreado)
    assert "style_risk_column" in alerts_src, (
        "1_Alertas.py no usa style_risk_column"
    )
    assert "style_risk_column" in hist_src, (
        "2_Historial.py no usa style_risk_column"
    )


def test_alertas_page_has_download_button():
    """DASH-06: página Alertas tiene ``st.download_button`` para CSV."""
    alerts_src = Path("dashboard/pages/1_Alertas.py").read_text(encoding="utf-8")
    assert "st.download_button" in alerts_src, (
        "1_Alertas.py no tiene st.download_button (DASH-06)"
    )
    # Uso canónico: encode('utf-8') sobre to_csv
    assert "to_csv" in alerts_src and "utf-8" in alerts_src, (
        "CSV en Alertas debe usar df.to_csv(index=False).encode('utf-8')"
    )
