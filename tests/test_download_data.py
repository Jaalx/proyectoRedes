"""Tests de scripts/download_data.py.

Validan las primitivas puras (compute_sha256, verify_hash) sin tocar la red.
El test de descarga real (urlretrieve) queda fuera de la suite automatizada —
ejecutarlo es una verificación manual documentada en DATA-03.
"""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = ROOT / "scripts" / "download_data.py"


def _load_module():
    """Cargar scripts/download_data.py como módulo.

    scripts/ tiene __init__.py pero no está en PYTHONPATH — usamos
    importlib.util.spec_from_file_location para evitar depender de la
    configuración de imports del desarrollador.
    """
    spec = importlib.util.spec_from_file_location("download_data", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_module_exposes_expected_functions_and_constants():
    mod = _load_module()
    assert callable(getattr(mod, "compute_sha256"))
    assert callable(getattr(mod, "verify_hash"))
    assert callable(getattr(mod, "download"))
    assert callable(getattr(mod, "main"))
    # EXPECTED_SHA256 debe existir como string (vacío o pineado)
    assert isinstance(mod.EXPECTED_SHA256, str)
    # URL debe estar declarada (nunca un placeholder tipo "TODO")
    assert isinstance(mod.URL, str)
    assert mod.URL.startswith("http")


def test_compute_sha256_on_known_content(tmp_path: Path):
    mod = _load_module()
    blob = b"proyecto-redes-deterministic-sha256"
    expected = hashlib.sha256(blob).hexdigest()
    target = tmp_path / "muestra.bin"
    target.write_bytes(blob)
    assert mod.compute_sha256(target) == expected


def test_verify_hash_match(tmp_path: Path):
    mod = _load_module()
    blob = b"hello"
    expected = hashlib.sha256(blob).hexdigest()
    target = tmp_path / "hello.bin"
    target.write_bytes(blob)
    assert mod.verify_hash(target, expected) is True


def test_verify_hash_mismatch(tmp_path: Path):
    mod = _load_module()
    target = tmp_path / "x.bin"
    target.write_bytes(b"hello")
    assert mod.verify_hash(target, "0" * 64) is False


def test_verify_hash_unpinned_returns_none(tmp_path: Path):
    """Primera ejecución: EXPECTED_SHA256 vacío -> verify_hash retorna None."""
    mod = _load_module()
    target = tmp_path / "x.bin"
    target.write_bytes(b"hello")
    assert mod.verify_hash(target, "") is None
