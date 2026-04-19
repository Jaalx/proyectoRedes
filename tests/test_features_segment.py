"""Tests unitarios de add_segment (DATA-05).

Contrato en RESEARCH §Pattern 5 (Segment Column Injection). La función es
pura (df.assign no muta input) e idempotente.
"""
from __future__ import annotations

import pandas as pd

from ids.features import add_segment


def test_add_segment_lan_sets_column() -> None:
    """segment='LAN' → columna 'segment' constante 'LAN'."""
    df = pd.DataFrame({"a": [1, 2, 3]})
    out = add_segment(df, "LAN")
    assert "segment" in out.columns
    assert (out["segment"] == "LAN").all()


def test_add_segment_wlan_sets_column() -> None:
    """segment='WLAN' para capturas propias del lab UD (DATA-02)."""
    df = pd.DataFrame({"a": [1, 2]})
    out = add_segment(df, "WLAN")
    assert (out["segment"] == "WLAN").all()


def test_add_segment_does_not_mutate_input() -> None:
    """No-mutation: el df original no gana columna 'segment' tras la llamada."""
    df = pd.DataFrame({"a": [1]})
    _ = add_segment(df, "LAN")
    assert "segment" not in df.columns


def test_add_segment_is_idempotent() -> None:
    """add_segment(add_segment(df, 'LAN'), 'LAN') == add_segment(df, 'LAN')."""
    df = pd.DataFrame({"a": [1, 2]})
    out1 = add_segment(df, "LAN")
    out2 = add_segment(out1, "LAN")
    assert out1.equals(out2)


def test_add_segment_preserves_other_columns() -> None:
    """Las columnas preexistentes se mantienen en orden; segment se añade al final."""
    df = pd.DataFrame({"a": [1], "b": [2]})
    out = add_segment(df, "LAN")
    assert list(out.columns) == ["a", "b", "segment"]
