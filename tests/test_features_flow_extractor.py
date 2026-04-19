"""Tests unitarios del extractor NFStream (DATA-04).

Contrato en RESEARCH §Pattern 4 (Flow Extractor). Lazy import de nfstream
permite `import ids.features` en dev host sin C deps instaladas.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from ids.features import extract_flows_from_pcap
from tests.conftest import skip_if_no_nfstream
from tests.fixtures import generate_synthetic_pcap


def test_extract_flows_raises_filenotfounderror_for_missing_path(
    tmp_path: Path,
) -> None:
    """Ruta inexistente → FileNotFoundError explícito (no silent fail)."""
    missing = tmp_path / "does_not_exist.pcap"
    with pytest.raises(FileNotFoundError):
        extract_flows_from_pcap(missing)


@skip_if_no_nfstream
def test_extract_flows_smoke_test(tmp_path: Path) -> None:
    """Smoke: scapy-synthetic .pcap + NFStream → ≥1 flujo, sin segment (caller lo añade)."""
    pcap_path = generate_synthetic_pcap(tmp_path / "smoke.pcap", n_packets=20)
    df = extract_flows_from_pcap(pcap_path)
    assert len(df) >= 1
    assert "segment" not in df.columns
