"""Extractor NFStream → DataFrame CICIDS2017-aligned (DATA-04).

Patrón lazy import: nfstream tiene dependencias C nativas que pueden fallar
en Python 3.14 (dev host macOS arm64). Al no importar al top-level, `import
ids.features` funciona en cualquier host; la función lanza ImportError sólo
si se invoca sin nfstream instalado (permite pytest skipear).

Patrón análogo a 01-04 `scripts/verify_capture.py._load_scapy()` — scapy se
carga lazy para permitir testeo en dev host sin `libpcap`.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from ids.features.schema import align_to_cicids_schema


def extract_flows_from_pcap(path: Path) -> pd.DataFrame:
    """Extrae flujos de .pcap alineados con CICIDS2017.

    Args:
        path: ruta al archivo .pcap (debe existir).

    Returns:
        DataFrame con las 78 columnas CICIDS2017 (sin Label — caller lo añade).
        Columnas sin equivalente NFStream directo emiten 0 (limitación doc'd
        en DOC-02, Phase 5).

    Raises:
        FileNotFoundError: si `path` no existe.
        ImportError: si nfstream no está instalado (permite skip en pytest).
    """
    if not path.exists():
        raise FileNotFoundError(f"pcap not found: {path}")

    from nfstream import NFStreamer  # lazy — evita ImportError en dev host

    streamer = NFStreamer(
        source=str(path),              # str, no Path (NFStream API)
        statistical_analysis=True,     # requerido para *_ps, *_piat_ms
        n_dissections=0,               # sin DPI L7 — más rápido
        idle_timeout=120,
        active_timeout=1800,
    )
    raw_df = streamer.to_pandas(columns_to_anonymize=[])
    return align_to_cicids_schema(raw_df)
