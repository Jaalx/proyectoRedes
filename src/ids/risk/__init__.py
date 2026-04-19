"""Submódulo de clasificación de riesgo.

API pública:
    from ids.risk import score, RiskLevel
"""
from ids.risk.scorer import RiskLevel, score

__all__ = ["score", "RiskLevel"]
