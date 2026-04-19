"""Configuración global del paquete `ids`.

Una única fuente de verdad para:
- Semilla aleatoria (SETUP-05): consumida por split 80/20, SMOTE, RF, XGBoost y
  Autoencoder en Phase 3 y Phase 4. No cambiar sin re-ejecutar todo el pipeline.
- Rutas de datos: ROOT apunta a la raíz del repositorio; DATA_RAW/DATA_MODELS
  son relativas a ROOT para que funcione igual en macOS (dev) y Windows (lab UD).
"""
from __future__ import annotations
from pathlib import Path

# ---- Determinismo (SETUP-05) ---------------------------------------
SEED: int = 42

# ---- Rutas -----------------------------------------------------------
# Este archivo vive en src/ids/config.py ; tres parents arriba = raíz del repo.
ROOT: Path = Path(__file__).resolve().parent.parent.parent
DATA: Path = ROOT / "data"
DATA_RAW: Path = DATA / "raw"
DATA_INTERIM: Path = DATA / "interim"
DATA_PROCESSED: Path = DATA / "processed"
DATA_MODELS: Path = DATA / "models"

# Subdirectorios específicos (consumidos por PLAN-03 y PLAN-04)
DATA_CICIDS: Path = DATA_RAW / "cicids2017"   # gitignored (D-16)
DATA_CAPTURES: Path = DATA_RAW / "captures"   # committed (.pcap files)

# ---- Phase 6: Persistencia SQLite (STORE-01..04) -------------------
# Archivo SQLite creado por `ids.storage.init_db()` al startup de la API
# y reutilizado por el dashboard Streamlit (Phase 7). WAL mode permite
# acceso concurrente lector+escritor durante la demo sin 'database is locked'.
# Alias `PROJECT_ROOT` para legibilidad en submódulos que no usan `ROOT`.
PROJECT_ROOT: Path = ROOT
DB_PATH: Path = DATA / "ids.db"
