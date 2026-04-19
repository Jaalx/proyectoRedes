#!/usr/bin/env python
"""Runner multiplataforma para el paquete `ids`.

Único entry point humano del proyecto (D-03 — no se usa Makefile).
Funciona en Windows (lab UD), macOS (desarrollo) y Linux.

Uso:
    python run.py setup            # crea .venv + instala deps + pip install -e .
    python run.py download-data    # descarga LYCOS-IDS2017 y valida hash
    python run.py train            # ejecuta notebooks de entrenamiento (Phase 4)
    python run.py test             # pytest tests/ -v
    python run.py run              # uvicorn (solo API, Phase 6+)
    python run.py demo             # uvicorn + streamlit con Ctrl+C limpio (D-05)
"""
from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IS_WINDOWS = os.name == "nt"


# ---------------------------------------------------------------- commands


def cmd_setup(args: argparse.Namespace) -> None:
    """Crear .venv, instalar requirements.txt y hacer pip install -e ."""
    venv = ROOT / ".venv"
    if not venv.exists():
        print(f"[run.py] creando venv en {venv}")
        subprocess.check_call([sys.executable, "-m", "venv", str(venv)])
    py = venv / ("Scripts" if IS_WINDOWS else "bin") / ("python.exe" if IS_WINDOWS else "python")
    subprocess.check_call([str(py), "-m", "pip", "install", "--upgrade", "pip"])
    subprocess.check_call([str(py), "-m", "pip", "install", "-r", "requirements.txt"])
    req_dev = ROOT / "requirements-dev.txt"
    if req_dev.exists():
        subprocess.check_call([str(py), "-m", "pip", "install", "-r", str(req_dev)])
    subprocess.check_call([str(py), "-m", "pip", "install", "-e", "."])
    print("[run.py] setup completo.")
    if IS_WINDOWS:
        print(r"       Activa el venv con:  .venv\Scripts\activate")
    else:
        print("       Activa el venv con:  source .venv/bin/activate")


def cmd_download_data(args: argparse.Namespace) -> None:
    """Delegar en scripts/download_data.py (lo crea PLAN-03)."""
    script = ROOT / "scripts" / "download_data.py"
    if not script.exists():
        print(f"[run.py] {script} aún no existe — lo crea PLAN-03 de la Phase 1.")
        sys.exit(2)
    subprocess.check_call([sys.executable, str(script)])


def cmd_train(args: argparse.Namespace) -> None:
    """Ejecutar el notebook de entrenamiento (existe desde Phase 4)."""
    notebook = ROOT / "notebooks" / "03_training.ipynb"
    if not notebook.exists():
        print(f"[run.py] {notebook} aún no existe — se crea en Phase 4.")
        sys.exit(2)
    subprocess.check_call([
        sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook",
        "--execute", "--inplace", str(notebook),
    ])


def cmd_test(args: argparse.Namespace) -> None:
    """Correr pytest."""
    subprocess.check_call([sys.executable, "-m", "pytest", "tests/", "-v"])


def cmd_run(args: argparse.Namespace) -> None:
    """Levantar la API FastAPI (solo). El módulo ids.api.main se crea en Phase 6."""
    subprocess.check_call([
        sys.executable, "-m", "uvicorn", "ids.api.main:app",
        "--host", "127.0.0.1", "--port", "8000",
    ])


def cmd_demo(args: argparse.Namespace) -> None:
    """Lanzar uvicorn + streamlit con shutdown limpio en Ctrl+C (D-05)."""
    popen_kwargs: dict = {}
    if IS_WINDOWS:
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    api = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "ids.api.main:app",
         "--host", "127.0.0.1", "--port", "8000"],
        **popen_kwargs,
    )
    time.sleep(2)
    dashboard_path = ROOT / "dashboard" / "app.py"
    dash = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(dashboard_path),
         "--server.address=127.0.0.1", "--server.port=8501"],
        **popen_kwargs,
    )

    procs = [("streamlit", dash), ("uvicorn", api)]

    def _shutdown(signum, frame):
        print("\n[run.py] shutting down demo...")
        for name, p in procs:
            if p.poll() is None:
                try:
                    if IS_WINDOWS:
                        p.send_signal(signal.CTRL_BREAK_EVENT)
                    else:
                        p.terminate()
                except Exception as e:
                    print(f"[run.py] {name} signal failed: {e}")
        for name, p in procs:
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                print(f"[run.py] {name} no cerró, killing")
                p.kill()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    if not IS_WINDOWS:
        signal.signal(signal.SIGTERM, _shutdown)

    try:
        api.wait()
    except KeyboardInterrupt:
        _shutdown(None, None)


# --------------------------------------------------------------- entrypoint


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="run.py", description="ids project runner")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup",         help="Create venv and install dependencies")
    sub.add_parser("download-data", help="Download CICIDS2017 (LYCOS) and validate hash")
    sub.add_parser("train",         help="Execute training notebooks")
    sub.add_parser("test",          help="Run pytest")
    sub.add_parser("run",           help="Launch FastAPI only")
    sub.add_parser("demo",          help="Launch FastAPI + Streamlit")
    return parser


def main(argv=None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    dispatch = {
        "setup": cmd_setup,
        "download-data": cmd_download_data,
        "train": cmd_train,
        "test": cmd_test,
        "run": cmd_run,
        "demo": cmd_demo,
    }
    dispatch[args.command](args)


if __name__ == "__main__":
    main()
