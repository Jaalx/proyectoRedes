"""Clasificador de riesgo - función pura (D-06).

Mapea una predicción de modelo (label, confianza, tipo de ataque) a un nivel
de riesgo operativo: {"bajo", "medio", "alto", "crítico"} o None (benigno).

Ejes de decisión:
  - attack_type define la severidad base (D-07, D-08)
  - confidence modula +/- un nivel (D-09)
  - label == "benign" retorna None - no genera alerta (D-10)
  - attack_type desconocido -> default "bajo" (D-11)
  - Clamping: no baja de "bajo", no sube de "crítico" (D-09)

La política completa y sus ejemplos están en docs/risk_matrix.md.
Cualquier cambio a este archivo DEBE actualizar docs/risk_matrix.md en
el mismo commit (D-11, PITFALLS §15).
"""
from __future__ import annotations

from typing import Literal, Optional

RiskLevel = Literal["bajo", "medio", "alto", "crítico"]

_LEVELS: tuple[RiskLevel, ...] = ("bajo", "medio", "alto", "crítico")

# Severidad base por tipo de ataque (D-08).
_BASE_BY_ATTACK: dict[str, RiskLevel] = {
    # bajo - ruido / reconocimiento
    "port_scan": "bajo",
    "brute_force": "bajo",
    "reconnaissance": "bajo",
    # medio - disponibilidad / red-bot
    "dos": "medio",
    "ddos": "medio",
    "botnet": "medio",
    "infiltration": "medio",
    # alto - MITM / suplantación
    "arp_spoofing": "alto",
    "evil_twin": "alto",
    "mitm": "alto",
    # crítico - capa 2 WLAN / lateral movement / exploit activo
    "deauth_80211": "crítico",
    "lateral_movement": "crítico",
    "exploit": "crítico",
}

# Default defensivo si el attack_type no está mapeado (D-11).
_DEFAULT_UNKNOWN: RiskLevel = "bajo"

# Umbrales de modulación por confianza (D-09).
_DEMOTE_THRESHOLD: float = 0.5     # confidence < 0.5 -> demote un nivel
_PROMOTE_THRESHOLD: float = 0.9    # confidence >= 0.9 -> promote un nivel


def score(
    label: str,
    confidence: float,
    attack_type: str,
) -> Optional[RiskLevel]:
    """Clasifica un flujo como bajo / medio / alto / crítico, o None si benigno.

    Args:
        label: "benign" o "anomaly" (cualquier otra cosa se trata como anomaly).
        confidence: probabilidad de la predicción en [0.0, 1.0].
        attack_type: categoría del ataque (p. ej. "dos", "deauth_80211").

    Returns:
        Un valor en {"bajo","medio","alto","crítico"} o None si label=="benign".

    Ver docs/risk_matrix.md para la tabla completa de ejemplos.
    """
    if label == "benign":
        return None

    base = _BASE_BY_ATTACK.get(attack_type, _DEFAULT_UNKNOWN)
    idx = _LEVELS.index(base)

    if confidence < _DEMOTE_THRESHOLD:
        idx = max(0, idx - 1)
    elif confidence >= _PROMOTE_THRESHOLD:
        idx = min(len(_LEVELS) - 1, idx + 1)
    # else: 0.5 <= confidence < 0.9 -> sin cambio

    return _LEVELS[idx]
