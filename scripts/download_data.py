#!/usr/bin/env python
"""Descarga LYCOS-IDS2017 y valida SHA256.

Referencia academica: Lanvin et al., "Errors in the CICIDS2017 Dataset and the
Significant Differences in Detection Performances It Makes", CRiSIS 2022.
https://hal.science/hal-03775466

Fuente primaria: https://lycos-ids.univ-lemans.fr/
Fuente espejo: https://github.com/17204612710214/lycos-ids2017
Fallback (si LYCOS no esta disponible): CICIDS2017 original de UNB
    https://www.unb.ca/cic/datasets/ids-2017.html (requiere aceptar terminos).

POLITICA DE HASH (D-16):
  1. Primera ejecucion: EXPECTED_SHA256 esta vacio. El script descarga, computa
     el hash y lo IMPRIME. El desarrollador copia ese hash y lo pega como valor
     de EXPECTED_SHA256 en este archivo, luego commitea (D-16 "URL + hash
     documentados en README.md y en el propio script").
  2. Ejecuciones subsiguientes: el script re-descarga si falta el archivo,
     compara el hash contra EXPECTED_SHA256. Si no coincide -> exit 1.

Stdlib-only por D-04. No anadir requests, no anadir tqdm.
"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

# Hacer importable ids.config incluso si este script se corre sin pip install -e .
_ROOT = Path(__file__).resolve().parent.parent
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from ids.config import DATA_CICIDS  # noqa: E402


# --------------------------------------------------------------- constantes

# URL canonica de LYCOS-IDS2017. Si la universidad restructura la pagina
# y esta URL 404, actualizar aqui Y en README.md Y pinear un NUEVO hash.
URL: str = "https://lycos-ids.univ-lemans.fr/dataset/lycos-ids2017.zip"

# PINEAR tras primera descarga exitosa. Vacio = primera ejecucion -> modo "WARN".
EXPECTED_SHA256: str = ""

DATASET_NAME: str = "LYCOS-IDS2017"
ARCHIVE_NAME: str = "lycos-ids2017.zip"
PROVENANCE_NAME: str = "_provenance.json"


# --------------------------------------------------------------- primitivas


def compute_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Calcular SHA256 de un archivo leyendo en chunks de 1 MB.

    Leer en chunks evita OOM sobre LYCOS-IDS2017 (~1.5 GB). Valor retornado
    en minusculas hex (64 caracteres).
    """
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            block = f.read(chunk_size)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def verify_hash(path: Path, expected: str) -> bool | None:
    """Validar el hash de `path` contra `expected`.

    Retorna:
        None si expected es "" (hash no pineado aun - primera ejecucion).
        True si hashlib.sha256(path) == expected.
        False si diverge.
    """
    if expected == "":
        return None
    return compute_sha256(path) == expected


def download(url: str, dest: Path) -> None:
    """Descargar `url` a `dest`. No hace nada si `dest` ya existe (idempotente)."""
    if dest.exists():
        print(f"[SKIP] Ya existe {dest} ({dest.stat().st_size} bytes) - no se redescarga.")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"[DOWN] {url} -> {dest}")
    urllib.request.urlretrieve(url, dest)
    print(f"[DOWN] completado ({dest.stat().st_size} bytes)")


def write_provenance(dest_dir: Path, url: str, sha256: str) -> Path:
    """Escribir un JSON sidecar con la procedencia del dataset para auditoria."""
    provenance = {
        "dataset_name": DATASET_NAME,
        "url": url,
        "sha256": sha256,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "script_path": str(Path(__file__).resolve().relative_to(_ROOT)),
    }
    provenance_path = dest_dir / PROVENANCE_NAME
    provenance_path.write_text(json.dumps(provenance, indent=2, ensure_ascii=False))
    return provenance_path


def extract_zip(archive: Path, dest: Path) -> None:
    """Extraer el ZIP descargado dentro de dest."""
    print(f"[EXTRACT] {archive} -> {dest}")
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(dest)
    print("[EXTRACT] completado")


# --------------------------------------------------------------- entrypoint


def main() -> int:
    dest_dir = Path(DATA_CICIDS)
    dest_dir.mkdir(parents=True, exist_ok=True)
    archive = dest_dir / ARCHIVE_NAME

    # 1. Descargar (idempotente)
    try:
        download(URL, archive)
    except Exception as e:
        print(f"[FAIL] Descarga fallo: {e}")
        print("       Fallback: CICIDS2017 oficial en https://www.unb.ca/cic/datasets/ids-2017.html")
        print("       (requiere aceptar terminos antes de obtener la URL de descarga).")
        return 1

    # 2. Calcular hash
    got = compute_sha256(archive)

    # 3. Validar contra EXPECTED_SHA256
    status = verify_hash(archive, EXPECTED_SHA256)
    if status is None:
        print(f"[WARN] EXPECTED_SHA256 vacio - hash computado: {got}")
        print("       PIN este valor en scripts/download_data.py antes de commitear.")
        print("       Luego actualiza README.md con el mismo hash.")
        # Escribir provenance aunque el hash aun no este pineado (auditoria)
        prov = write_provenance(dest_dir, URL, got)
        print(f"[PROV] Procedencia escrita en {prov}")
        return 0
    if not status:
        print(f"[FAIL] SHA256 mismatch:\n       expected {EXPECTED_SHA256}\n       got      {got}")
        print("       Si la URL cambio o el upstream actualizo el dataset,")
        print("       re-pin EXPECTED_SHA256 y documentar en README.md + DOC-02.")
        return 1

    print(f"[OK] SHA256 verificado: {got}")

    # 4. Extraer
    try:
        extract_zip(archive, dest_dir)
    except zipfile.BadZipFile as e:
        print(f"[FAIL] Archivo corrupto: {e}")
        return 1

    # 5. Provenance
    prov = write_provenance(dest_dir, URL, got)
    print(f"[PROV] Procedencia escrita en {prov}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
