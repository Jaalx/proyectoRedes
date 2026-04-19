#!/usr/bin/env python
"""QA Dry-run — validación pre-sustentación (QA-02).

Ejecuta una serie de chequeos sobre el entorno y el código para confirmar
que el proyecto está listo para la demo del lab UD. Diseñado para correr
sobre un PC Windows limpio recién activado (`.venv\\Scripts\\activate`)
antes de `python run.py demo`.

Uso:
    python scripts/qa_dryrun.py              # checks estándar
    python scripts/qa_dryrun.py --verbose    # imprime detalle de cada check
    python scripts/qa_dryrun.py --skip-pytest  # omite pytest (más rápido)

Salida:
    Cada check imprime uno de:
        ✓ PASS — el check pasó
        ⚠ WARN — el check falló pero no es bloqueante (ej. winner.pkl ausente)
        ✗ FAIL — el check falló y es bloqueante (ej. import ids rompe)

    Al final imprime:
        === Dry-run PASSED === N checks, M warnings
        === Dry-run FAILED === N checks, M warnings, K failures

Exit codes:
    0 — PASSED (puede tener warnings pero 0 failures)
    1 — FAILED (al menos 1 check crítico falló)

Stdlib-only (argparse, subprocess, pathlib, sys, os) — 0 deps adicionales
sobre requirements.txt. Cross-platform (Windows + macOS + Linux).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

# ---------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent

# Símbolos ASCII para compatibilidad con consolas Windows sin UTF-8.
# Los símbolos unicode son equivalentes visuales; la consola de PowerShell
# en Windows 10+ los renderiza bien, pero fallback ASCII evita UnicodeEncodeError.
SYM_PASS = "[OK]"
SYM_WARN = "[WARN]"
SYM_FAIL = "[FAIL]"


@dataclass
class CheckResult:
    """Resultado de un check: estado + mensaje descriptivo."""

    name: str
    status: str  # "pass" | "warn" | "fail"
    detail: str = ""


@dataclass
class Report:
    """Agregado final de todos los checks ejecutados."""

    results: list[CheckResult] = field(default_factory=list)

    def add(self, r: CheckResult) -> None:
        self.results.append(r)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.status == "pass")

    @property
    def warnings(self) -> int:
        return sum(1 for r in self.results if r.status == "warn")

    @property
    def failures(self) -> int:
        return sum(1 for r in self.results if r.status == "fail")

    @property
    def total(self) -> int:
        return len(self.results)


# ---------------------------------------------------------------------
# Check implementations
# ---------------------------------------------------------------------


def check_python_version() -> CheckResult:
    """Verifica Python >= 3.11 (pin de PROJECT.md)."""
    ver = sys.version_info
    if ver >= (3, 11):
        return CheckResult(
            name="Python >= 3.11",
            status="pass",
            detail=f"Python {ver.major}.{ver.minor}.{ver.micro}",
        )
    return CheckResult(
        name="Python >= 3.11",
        status="fail",
        detail=(
            f"Python {ver.major}.{ver.minor}.{ver.micro} detectado. "
            "Requerido Python >= 3.11 (ver README §Requisitos)."
        ),
    )


def check_venv_active() -> CheckResult:
    """Verifica que estemos corriendo dentro de un venv (no bloqueante).

    Comparar `sys.prefix != sys.base_prefix` es la forma cross-platform
    canónica de detectar un venv activo.
    """
    in_venv = sys.prefix != sys.base_prefix
    if in_venv:
        return CheckResult(
            name="Venv activo",
            status="pass",
            detail=f"sys.prefix = {sys.prefix}",
        )
    return CheckResult(
        name="Venv activo",
        status="warn",
        detail=(
            "No estás dentro de un venv. Recomendado ejecutar "
            "`python run.py setup` + activar `.venv/` antes del dry-run."
        ),
    )


def check_ids_importable() -> CheckResult:
    """Verifica que `import ids` funcione (pip install -e . ejecutado)."""
    try:
        import ids  # noqa: F401

        version = getattr(ids, "__version__", "unknown")
        return CheckResult(
            name="`ids` importable",
            status="pass",
            detail=f"version {version}",
        )
    except ImportError as exc:
        return CheckResult(
            name="`ids` importable",
            status="fail",
            detail=(
                f"ImportError: {exc}. Ejecutar `pip install -e .` desde la "
                "raíz del repo antes del dry-run."
            ),
        )


def check_fastapi_app_importable() -> CheckResult:
    """Verifica que `ids.api.main.app` se pueda importar (no arranca uvicorn)."""
    try:
        from ids.api.main import app  # noqa: F401

        return CheckResult(
            name="FastAPI app importable",
            status="pass",
            detail="from ids.api.main import app — OK",
        )
    except Exception as exc:
        return CheckResult(
            name="FastAPI app importable",
            status="fail",
            detail=f"{type(exc).__name__}: {exc}",
        )


def check_dashboard_importable() -> CheckResult:
    """Verifica que los helpers del dashboard carguen (warn-only).

    No-bloqueante: el dev host puede no tener streamlit instalado mientras
    que el lab UD sí (patrón del resto del suite).
    """
    try:
        import dashboard.api_client  # noqa: F401
        import dashboard.plots  # noqa: F401
        import dashboard.styling  # noqa: F401

        return CheckResult(
            name="Dashboard importable",
            status="pass",
            detail="dashboard.{api_client, plots, styling} — OK",
        )
    except Exception as exc:
        return CheckResult(
            name="Dashboard importable",
            status="warn",
            detail=(
                f"{type(exc).__name__}: {exc}. "
                "Instalar dependencias opcionales con `pip install -r requirements.txt`."
            ),
        )


def check_pytest(skip_pytest: bool = False) -> CheckResult:
    """Corre `pytest tests/ -q` y valida exit code.

    Si `skip_pytest=True`, marca WARN — útil cuando el dry-run se usa como
    pre-flight rápido antes de la demo (pytest completo puede tardar minutos).
    """
    if skip_pytest:
        return CheckResult(
            name="pytest tests/ pasa",
            status="warn",
            detail="Skipped por --skip-pytest (ejecutar manualmente antes de la demo)",
        )
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/", "-q", "--no-header"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=600,
        )
    except FileNotFoundError:
        return CheckResult(
            name="pytest tests/ pasa",
            status="fail",
            detail="pytest no instalado. Ejecutar `pip install -r requirements-dev.txt`.",
        )
    except subprocess.TimeoutExpired:
        return CheckResult(
            name="pytest tests/ pasa",
            status="fail",
            detail="Timeout (>10 min). Algún test está colgado.",
        )

    if result.returncode == 0:
        # Extraer última línea para detalle
        last_line = (result.stdout.strip().splitlines() or [""])[-1]
        return CheckResult(
            name="pytest tests/ pasa",
            status="pass",
            detail=last_line[:200],
        )
    # Fail
    tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-10:])
    return CheckResult(
        name="pytest tests/ pasa",
        status="fail",
        detail=f"exit {result.returncode}. Últimas líneas:\n{tail}",
    )


def check_winner_pkl() -> CheckResult:
    """Verifica presencia de `data/models/winner.pkl` (warn-only, operator gate)."""
    path = REPO_ROOT / "data" / "models" / "winner.pkl"
    if path.exists():
        size_mb = path.stat().st_size / (1024 * 1024)
        return CheckResult(
            name="winner.pkl presente",
            status="pass",
            detail=f"{path} ({size_mb:.2f} MB)",
        )
    return CheckResult(
        name="winner.pkl presente",
        status="warn",
        detail=(
            f"{path} ausente. Ejecutar `python scripts/export_winner.py` "
            "en el lab UD (requiere los 3 bundles entrenados de Phase 4)."
        ),
    )


def check_wlan_captures() -> CheckResult:
    """Verifica presencia de capturas WLAN (warn-only, operator gate Phase 1)."""
    captures_dir = REPO_ROOT / "data" / "raw" / "captures"
    expected = ["deauth_80211.pcap", "benign_wlan.pcap"]
    found = []
    missing = []
    if captures_dir.exists():
        for name in expected:
            if (captures_dir / name).exists():
                found.append(name)
            else:
                missing.append(name)
    else:
        missing = list(expected)

    if not missing:
        return CheckResult(
            name="Capturas WLAN presentes",
            status="pass",
            detail=f"Todas presentes: {found}",
        )
    return CheckResult(
        name="Capturas WLAN presentes",
        status="warn",
        detail=(
            f"Faltan: {missing}. Ver `docs/capture_procedure.md` — "
            "captura física pendiente en lab UD."
        ),
    )


def check_dataset_downloaded() -> CheckResult:
    """Verifica presencia del dataset LYCOS-IDS2017 (warn-only)."""
    dataset_dir = REPO_ROOT / "data" / "raw" / "cicids2017"
    if not dataset_dir.exists() or not any(dataset_dir.iterdir()):
        return CheckResult(
            name="Dataset LYCOS-IDS2017 presente",
            status="warn",
            detail=(
                f"{dataset_dir} vacío. Ejecutar `python run.py download-data` "
                "en el lab UD (~1.5 GB)."
            ),
        )
    # Contar CSVs para dar señal al operador
    csvs = list(dataset_dir.rglob("*.csv"))
    return CheckResult(
        name="Dataset LYCOS-IDS2017 presente",
        status="pass",
        detail=f"{len(csvs)} CSV(s) en {dataset_dir}",
    )


# ---------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------


def _print_result(r: CheckResult, verbose: bool) -> None:
    """Imprime una línea por check con símbolo ASCII + nombre + detalle opcional."""
    sym = {"pass": SYM_PASS, "warn": SYM_WARN, "fail": SYM_FAIL}[r.status]
    line = f"{sym} {r.name}"
    if verbose and r.detail:
        line += f" — {r.detail}"
    elif r.status in ("warn", "fail") and r.detail:
        # Warn/fail siempre muestran detalle (aunque sin --verbose) porque
        # el operador necesita saber QUÉ arreglar.
        line += f" — {r.detail}"
    print(line)


def _print_summary(report: Report) -> None:
    """Imprime el resumen final con tabla por estado."""
    passed = "PASSED" if report.failures == 0 else "FAILED"
    print()
    print(f"=== Dry-run {passed} === {report.total} checks, {report.warnings} warnings, {report.failures} failures")
    print()
    print("Tabla resumen:")
    print(f"  {SYM_PASS} Pasaron:   {report.passed}")
    print(f"  {SYM_WARN} Advertencias: {report.warnings}")
    print(f"  {SYM_FAIL} Fallos:     {report.failures}")

    if report.failures > 0:
        print()
        print("Fallos bloqueantes que deben resolverse antes de la demo:")
        for r in report.results:
            if r.status == "fail":
                print(f"  - {r.name}: {r.detail}")

    if report.warnings > 0:
        print()
        print("Advertencias (no bloqueantes — operator gates del lab UD):")
        for r in report.results:
            if r.status == "warn":
                print(f"  - {r.name}: {r.detail}")


def build_check_list(skip_pytest: bool) -> list[Callable[[], CheckResult]]:
    """Arma la lista de 8 checks en orden canónico."""
    return [
        check_python_version,
        check_venv_active,
        check_ids_importable,
        check_fastapi_app_importable,
        check_dashboard_importable,
        lambda: check_pytest(skip_pytest=skip_pytest),
        check_winner_pkl,
        check_wlan_captures,
        check_dataset_downloaded,
    ]


def main() -> int:
    """Entry point CLI — parsea args, corre checks, imprime resumen, retorna exit code."""
    parser = argparse.ArgumentParser(
        description=(
            "QA Dry-run para ProyectoRedes — validación pre-sustentación. "
            "Ejecutar sobre un PC Windows limpio del lab UD después de "
            "`python run.py setup` + activar venv."
        ),
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Imprime detalle de cada check (no solo warn/fail)",
    )
    parser.add_argument(
        "--skip-pytest",
        action="store_true",
        help="Omite la ejecución de pytest (pre-flight rápido)",
    )
    args = parser.parse_args()

    print("QA Dry-run ProyectoRedes — iniciando checks...")
    print(f"Repo root: {REPO_ROOT}")
    print()

    report = Report()
    for check in build_check_list(skip_pytest=args.skip_pytest):
        try:
            result = check()
        except Exception as exc:
            result = CheckResult(
                name=getattr(check, "__name__", "unknown_check"),
                status="fail",
                detail=f"Excepción no capturada: {type(exc).__name__}: {exc}",
            )
        report.add(result)
        _print_result(result, verbose=args.verbose)

    _print_summary(report)

    # Exit 0 si no hay failures; warnings son OK
    return 0 if report.failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
