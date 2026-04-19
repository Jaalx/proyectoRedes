"""Tests del clasificador de riesgo (RISK-01, RISK-02, RISK-03).

Matriz de decisión documentada en docs/risk_matrix.md.
Contrato: src/ids/risk/scorer.py::score(label, confidence, attack_type) -> Optional[RiskLevel]

Decisiones CONTEXT.md §D-06..D-11:
  D-07: attack_type es el eje principal
  D-08: severidad base por tipo - bajo/medio/alto/crítico
  D-09: confianza modula (<0.5 demote, >=0.9 promote, 0.5..<0.9 no cambia)
  D-09: clamping a los extremos (no bajar de bajo, no subir de crítico)
  D-10: label == 'benign' retorna None
  D-11: attack_type desconocido -> 'bajo' (defensive default)
"""
from __future__ import annotations

import pytest

from ids.risk.scorer import score


@pytest.mark.parametrize(
    "label,attack,conf,expected",
    [
        # --- (1-3) BENIGNO - siempre None (D-10) ---
        ("benign", "anything",          0.5,  None),
        ("benign", "",                  0.0,  None),
        ("benign", "port_scan",         0.95, None),

        # --- (4-9) bajo-base x 3 bandas (D-08 fila 1) ---
        ("anomaly", "port_scan",        0.4,  "bajo"),     # demote+clamp
        ("anomaly", "port_scan",        0.7,  "bajo"),
        ("anomaly", "port_scan",        0.95, "medio"),    # promote
        ("anomaly", "brute_force",      0.4,  "bajo"),
        ("anomaly", "brute_force",      0.95, "medio"),
        ("anomaly", "reconnaissance",   0.7,  "bajo"),

        # --- (10-15) medio-base x 3 bandas (D-08 fila 2) ---
        ("anomaly", "dos",              0.4,  "bajo"),     # demote
        ("anomaly", "dos",              0.7,  "medio"),
        ("anomaly", "dos",              0.95, "alto"),     # promote
        ("anomaly", "ddos",             0.5,  "medio"),
        ("anomaly", "botnet",           0.89, "medio"),
        ("anomaly", "infiltration",     0.9,  "alto"),     # boundary promote

        # --- (16-20) alto-base x 3 bandas (D-08 fila 3) ---
        ("anomaly", "arp_spoofing",     0.4,  "medio"),    # demote
        ("anomaly", "arp_spoofing",     0.7,  "alto"),
        ("anomaly", "evil_twin",        0.95, "crítico"),  # promote
        ("anomaly", "mitm",             0.5,  "alto"),
        ("anomaly", "mitm",             0.95, "crítico"),

        # --- (21-25) crítico-base x 3 bandas (D-08 fila 4) ---
        ("anomaly", "deauth_80211",     0.4,  "alto"),     # demote
        ("anomaly", "deauth_80211",     0.7,  "crítico"),
        ("anomaly", "deauth_80211",     0.95, "crítico"),  # promote+clamp
        ("anomaly", "lateral_movement", 0.95, "crítico"),
        ("anomaly", "exploit",          0.4,  "alto"),

        # --- (26-27) UNKNOWN attack_type (D-11: defensive default bajo) ---
        ("anomaly", "unknown_attack",   0.7,  "bajo"),
        ("anomaly", "",                 0.95, "medio"),    # unknown + promote -> medio

        # --- (28-31) Boundary exacto de confidence sobre port_scan ---
        ("anomaly", "port_scan",        0.5,  "bajo"),     # 0.5 es media banda
        ("anomaly", "port_scan",        0.9,  "medio"),    # 0.9 activa promote
        ("anomaly", "port_scan",        0.0,  "bajo"),     # clamp demote
        ("anomaly", "port_scan",        1.0,  "medio"),    # promote
    ],
)
def test_score(label, attack, conf, expected):
    assert score(label=label, confidence=conf, attack_type=attack) == expected


def test_score_is_pure_no_state_leakage():
    """Llamar score() dos veces con los mismos argumentos debe retornar lo mismo.

    Valida D-06 (función pura - sin efectos secundarios, sin estado mutable).
    """
    a = score("anomaly", 0.7, "dos")
    b = score("anomaly", 0.7, "dos")
    assert a == b == "medio"


def test_score_returntype_for_benign_is_none_not_string():
    """D-10: benigno -> None (sentinel), NO la cadena 'none' o 'benign' o 'N/A'."""
    assert score("benign", 0.95, "deauth_80211") is None
