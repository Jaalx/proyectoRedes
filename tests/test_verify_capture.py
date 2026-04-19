"""Tests de scripts/verify_capture.py.

No validan sobre pcaps reales (esos se verifican manualmente tras captura).
Validan que el módulo se importa, expone las funciones esperadas y su CLI
reacciona correctamente a archivos inexistentes.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = ROOT / "scripts" / "verify_capture.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("verify_capture", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_module_exposes_expected_functions():
    mod = _load_module()
    assert callable(getattr(mod, "main"))
    assert callable(getattr(mod, "count_deauth_frames"))
    assert callable(getattr(mod, "has_80211_frames"))


def test_cli_fails_on_nonexistent_file(tmp_path):
    missing = tmp_path / "nope.pcap"
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), str(missing), "--mode", "any"],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 1
    assert "no existe" in result.stdout.lower() or "no existe" in result.stderr.lower()


def test_cli_help_succeeds():
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--help"],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0
    assert "--mode" in result.stdout
