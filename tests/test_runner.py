"""Tests de regresión del runner multiplataforma `run.py` (D-03, D-04, D-05).

No invocamos los subcomandos reales (cmd_setup crearía un venv real, cmd_demo
levantaría uvicorn real). Solo validamos la forma del CLI.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
RUN_PY = ROOT / "run.py"


def _load_run_module():
    spec = importlib.util.spec_from_file_location("run_runner", RUN_PY)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_run_py_help_succeeds():
    # --help debe salir con código 0
    result = subprocess.run(
        [sys.executable, str(RUN_PY), "--help"],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0
    assert "setup" in result.stdout
    assert "demo" in result.stdout


def test_run_py_without_subcommand_fails():
    result = subprocess.run(
        [sys.executable, str(RUN_PY)],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode != 0


def test_run_py_exposes_all_six_subcommands():
    module = _load_run_module()
    parser = module._build_parser()
    subparsers_action = next(
        a for a in parser._actions
        if isinstance(a, module.argparse._SubParsersAction)
    )
    available = set(subparsers_action.choices.keys())
    expected = {"setup", "download-data", "train", "test", "run", "demo"}
    assert available == expected, f"falta/sobra subcomando: {available ^ expected}"


def test_run_py_exports_command_functions():
    module = _load_run_module()
    for fn in ("cmd_setup", "cmd_download_data", "cmd_train",
               "cmd_test", "cmd_run", "cmd_demo"):
        assert callable(getattr(module, fn)), f"run.py no exporta {fn}"


def test_run_py_platform_flag_matches_os():
    module = _load_run_module()
    assert module.IS_WINDOWS == (os.name == "nt")
