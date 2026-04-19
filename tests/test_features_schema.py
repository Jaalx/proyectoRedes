"""Tests unitarios del schema CICIDS2017 (DATA-04, MODEL-PREP-03).

Contratos en RESEARCH §CICIDS2017 Canonical Schema + §NFStream → CICIDS2017
Alignment. El test de schema parity (gate MODEL-PREP-03) usa el fixture scapy
+ nfstream para verificar compatibilidad columna-a-columna.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from ids.features import (
    CICIDS2017_COLUMNS,
    NFSTREAM_TO_CICIDS,
    extract_flows_from_pcap,
)
from tests.conftest import skip_if_no_nfstream
from tests.fixtures import generate_synthetic_pcap


def test_cicids2017_columns_has_exactly_79_items() -> None:
    """79 = 78 features + Label (referencia Sharafaldin 2018)."""
    assert len(CICIDS2017_COLUMNS) == 79


def test_cicids2017_columns_contains_label_as_last() -> None:
    """Label es la última columna del orden canónico UNB."""
    assert "Label" in CICIDS2017_COLUMNS
    assert CICIDS2017_COLUMNS[-1] == "Label"


def test_cicids2017_columns_is_immutable_tuple() -> None:
    """La constante es tuple (inmutable) — patrón LEAKAGE_FEATURES Phase 2."""
    assert isinstance(CICIDS2017_COLUMNS, tuple)


def test_cicids2017_columns_has_destination_port_first_feature() -> None:
    """La primera feature canónica es 'Destination Port' (post-5-tuple drop)."""
    assert CICIDS2017_COLUMNS[0] == "Destination Port"


def test_cicids2017_columns_has_core_stats() -> None:
    """Sanidad: features core (estadísticas básicas) están presentes."""
    required = {
        "Flow Duration", "Flow Bytes/s", "Flow Packets/s",
        "SYN Flag Count", "Average Packet Size",
        "Total Fwd Packets", "Total Backward Packets",
    }
    missing = required - set(CICIDS2017_COLUMNS)
    assert missing == set(), f"Columnas faltantes: {missing}"


def test_nfstream_to_cicids_is_dict_with_mappings() -> None:
    """El mapping tiene al menos 20 entradas (~50 rename directo per RESEARCH)."""
    assert isinstance(NFSTREAM_TO_CICIDS, dict)
    assert len(NFSTREAM_TO_CICIDS) >= 20


def test_nfstream_to_cicids_maps_core_fields() -> None:
    """Pares clave del mapping NFStream → CICIDS2017 per RESEARCH §Alignment."""
    assert NFSTREAM_TO_CICIDS["dst_port"] == "Destination Port"
    assert NFSTREAM_TO_CICIDS["bidirectional_duration_ms"] == "Flow Duration"
    assert NFSTREAM_TO_CICIDS["src2dst_packets"] == "Total Fwd Packets"
    assert NFSTREAM_TO_CICIDS["dst2src_packets"] == "Total Backward Packets"


@skip_if_no_nfstream
def test_schema_parity_nfstream_output(tmp_path: Path) -> None:
    """Gate MODEL-PREP-03: features de .pcap son CICIDS2017-compat columna-a-columna."""
    pcap_path = generate_synthetic_pcap(tmp_path / "syn.pcap", n_packets=20)
    df = extract_flows_from_pcap(pcap_path)
    expected = [c for c in CICIDS2017_COLUMNS if c != "Label"]
    assert list(df.columns) == expected, (
        f"mismatch: extra={set(df.columns) - set(expected)}, "
        f"missing={set(expected) - set(df.columns)}"
    )
    assert len(df) >= 1, "scapy synthetic pcap should produce >= 1 flow"
