"""Tests estáticos de README.md (DOC-01).

Validan que el README contiene las secciones clave requeridas.
No validan contenido semántico — solo presencia de marcadores.
"""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"


@pytest.fixture(scope="module")
def readme_text() -> str:
    assert README.exists(), "README.md no existe en la raíz del repo"
    return README.read_text(encoding="utf-8")


def test_readme_is_in_spanish(readme_text: str):
    # Heurística: debe contener palabras en español características del proyecto
    spanish_markers = ["Instalación", "Documentación", "Tests", "Requisitos", "Capturas"]
    missing = [m for m in spanish_markers if m not in readme_text]
    assert not missing, f"Faltan secciones en español: {missing}"


def test_readme_documents_three_install_commands(readme_text: str):
    # DOC-01: 3 comandos máximo (setup / download-data / demo)
    assert "python run.py setup" in readme_text
    assert "python run.py download-data" in readme_text
    assert "python run.py demo" in readme_text


def test_readme_references_all_six_run_py_subcommands(readme_text: str):
    for cmd in ("setup", "download-data", "train", "test", "run", "demo"):
        assert f"run.py {cmd}" in readme_text, f"run.py {cmd} no mencionado en README"


def test_readme_cites_paper_and_author(readme_text: str):
    assert "20202020028" in readme_text
    assert "Javier Álvarez" in readme_text
    assert "Octavio" in readme_text  # docente
    assert "Universidad Distrital" in readme_text


def test_readme_links_phase1_docs(readme_text: str):
    assert "docs/risk_matrix.md" in readme_text
    assert "docs/capture_procedure.md" in readme_text


def test_readme_mentions_critical_pins(readme_text: str):
    # Al menos las versiones más cruciales
    required_pins = ["pandas==2.2.3", "scikit-learn==1.8.0", "tensorflow==2.21.0"]
    missing = [p for p in required_pins if p not in readme_text]
    assert not missing, f"Faltan pins críticos: {missing}"


def test_readme_mentions_python_3_11(readme_text: str):
    assert "3.11" in readme_text


def test_readme_has_troubleshooting_section(readme_text: str):
    assert "Troubleshooting" in readme_text
    assert "SETUPTOOLS_ENABLE_FEATURES" in readme_text or "legacy-editable" in readme_text


def test_readme_mentions_lycos_dataset(readme_text: str):
    assert "LYCOS" in readme_text.upper()
    assert "lycos-ids.univ-lemans.fr" in readme_text


def test_readme_minimum_length(readme_text: str):
    # DOC-01 implica una cantidad mínima de contenido útil
    assert len(readme_text.splitlines()) >= 100, "README es demasiado corto para DOC-01"


# ---------------- Cross-platform + deferred-item tests (orchestrator requirement)


def test_readme_documents_both_windows_and_unix_venv_activation(readme_text: str):
    """El README debe explicitar las dos formas de activar el venv — Windows (lab UD) y Unix (dev)."""
    assert ".venv\\Scripts\\activate" in readme_text, "Falta la activación Windows del venv"
    assert "source .venv/bin/activate" in readme_text, "Falta la activación Unix del venv"


def test_readme_mentions_windows_and_macos_linux_sections(readme_text: str):
    """El README debe tener una sección lead para Windows (lab UD) y otra paralela macOS/Linux."""
    assert "Windows" in readme_text
    # Aceptamos cualquiera de las formas comunes: "macOS / Linux", "macOS/Linux", "macOS y Linux"
    lower = readme_text.lower()
    assert "macos" in lower and "linux" in lower, "El README debe mencionar macOS y Linux"


def test_readme_documents_data02_pending_gate(readme_text: str):
    """El README debe documentar prominentemente que las capturas WLAN están pendientes (DATA-02)."""
    # Nombres de los pcaps esperados (deferidos)
    assert "deauth_80211.pcap" in readme_text
    assert "benign_wlan.pcap" in readme_text
    # Mención explícita del gate: Alfa AWUS036ACM + chipset MT7612U + Kali Live + escalación Octavio
    assert "Alfa AWUS036ACM" in readme_text, "El README debe recomendar la NIC AWUS036ACM"
    assert "MT7612U" in readme_text, "El README debe citar el chipset MT7612U (no RTL8812AU)"
    assert "Kali Live" in readme_text, "El README debe mencionar Kali Live USB (D-19)"
    assert "verify_capture.py" in readme_text, "El README debe referenciar scripts/verify_capture.py"


def test_readme_includes_dashboard_and_api_urls(readme_text: str):
    """El README debe indicar al evaluador dónde abrir la demo (127.0.0.1:8000 + 8501)."""
    assert "127.0.0.1:8000" in readme_text
    assert "127.0.0.1:8501" in readme_text


# ---------------- Phase 8 final README update (DOC-04)


def test_readme_has_estado_del_proyecto_section(readme_text: str):
    """Phase 8 DOC-04: el README debe tener la sección de cierre con las 8 fases."""
    assert "Estado del proyecto" in readme_text, "Falta la sección 'Estado del proyecto'"
    # Debe enumerar las 8 fases (1..8)
    for phase_num in range(1, 9):
        assert f"| {phase_num} |" in readme_text, (
            f"Falta la fila de Fase {phase_num} en la tabla de estado"
        )


def test_readme_lists_operator_pending_actions(readme_text: str):
    """Phase 8 DOC-04: el README debe listar las acciones pendientes del operador."""
    assert "Acciones pendientes del operador" in readme_text, (
        "Falta la sección 'Acciones pendientes del operador'"
    )
    # Debe mencionar las acciones operativas clave del lab UD
    critical_mentions = [
        "Dry-run",                        # acción 1
        "LYCOS-IDS2017",                  # acción 2 (dataset)
        "Captura física WLAN",            # acción 3
        "notebooks",                      # acción 4 (ejecutar notebooks)
        "export_winner.py",               # acción 5 (winner.pkl)
        "qa_dryrun.py",                   # acción 6 (validación pre-demo)
    ]
    missing = [m for m in critical_mentions if m not in readme_text]
    assert not missing, f"Faltan menciones operativas en 'Acciones pendientes': {missing}"


def test_readme_links_all_sustentacion_docs(readme_text: str):
    """Phase 8 DOC-04: el README debe linkear los 7 docs de sustentación."""
    expected_docs = [
        "docs/sustentacion.md",
        "docs/video_script.md",
        "docs/limitaciones.md",
        "docs/model_metrics.md",
        "docs/architecture.md",
        "docs/risk_matrix.md",
        "docs/capture_procedure.md",
    ]
    missing = [d for d in expected_docs if d not in readme_text]
    assert not missing, f"Faltan enlaces a docs/: {missing}"
