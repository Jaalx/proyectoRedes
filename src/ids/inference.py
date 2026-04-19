"""Fachada única de inferencia (API-01, API-06).

``classify_flows(df)`` es la ÚNICA función que los notebooks y la API usan para
clasificar flujos. Previene dos anti-patterns críticos del paper §VII:

1. "Dashboard importa modelo directamente" — el dashboard llama al API REST; el
   API REST llama a ``classify_flows``. Un solo punto de inferencia.
2. "Notebook re-implementa scoring distinto al API" — el notebook importa
   ``classify_flows`` y recibe exactamente el mismo ``AlertRecord`` que el API.

Arquitectura (D-06 consolidada)::

    df (features CICIDS2017-aligned)
        │
        ▼
    _load_winner()           ← @lru_cache(maxsize=1); carga UNA vez (API-06)
        │                      fallback: MockWinnerBundle si winner.pkl missing
        ▼
    bundle.model.predict_proba(X)
        │
        ▼
    bundle.label_encoder.inverse_transform(preds)
        │
        ▼
    ids.risk.scorer.score(label, confidence, attack_type)
        │ (None si benign → skip)
        ▼
    AlertRecord(...)
        │
        ▼
    (si persist=True) ids.storage.insert_alert dentro de create_run/finish_run tx

Runtime gates:
    - Si no hay ``winner.pkl`` → ``MockWinnerBundle`` determinístico sobre ``f1``.
    - Si no hay pandas instalado → ``ImportError`` temprano con mensaje claro.
    - Si ``persist=True`` y no hay DB → ``init_db()`` se llama implícitamente.

Anti-drift gate: este módulo NO importa FastAPI ni streamlit (verificable con
``grep -r 'fastapi\\|streamlit' src/ids/inference.py`` → 0 matches).
"""
from __future__ import annotations

import logging
import warnings
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal, Optional

import numpy as np

from ids.risk.scorer import score  # noqa: F401  (re-export indirecto para API)

logger = logging.getLogger(__name__)


# ---- Constantes ----------------------------------------------------

# La importamos desde config para que dev host y lab UD resuelvan a la misma
# ubicación relativa al root del repo. Tests monkeypatchean `WINNER_PATH` a
# ``tmp_path / "nope.pkl"`` para forzar el fallback mock.
try:
    from ids.config import DATA_MODELS as _DATA_MODELS

    WINNER_PATH: Path = _DATA_MODELS / "winner.pkl"
except Exception:  # pragma: no cover - config siempre disponible en runtime
    WINNER_PATH = Path("data/models/winner.pkl")


# ---- Dataclass AlertRecord -----------------------------------------


@dataclass(frozen=True)
class AlertRecord:
    """Registro inmutable de una alerta.

    Serializable directamente a JSON con ``dataclasses.asdict``. Usado tanto en
    la respuesta JSON de la API (06-03) como para persistir en SQLite (la capa
    ``insert_alert`` acepta un ``dict`` — la conversión ocurre en
    ``classify_flows``).

    El campo ``timestamp`` es una cadena ISO-8601 UTC con sufijo ``Z`` (formato
    idéntico al de ``ids.storage.queries._utcnow_iso`` para consistencia en
    logs y comparación lexicográfica en filtros ``date_from/date_to``).
    """

    flow_id: str
    label: str
    confidence: float
    attack_type: str
    segment: Literal["LAN", "WLAN"]
    risk_level: Literal["bajo", "medio", "alto", "crítico"]
    timestamp: str  # ISO-8601 UTC


# ---- MockWinnerBundle ----------------------------------------------


class _MockLabelEncoder:
    """LabelEncoder-compatible: ``inverse_transform(int_array) → string_array``.

    Mantiene la misma forma que ``sklearn.preprocessing.LabelEncoder`` para que
    ``classify_flows`` pueda llamar ``bundle['label_encoder'].inverse_transform``
    sin bifurcar código entre bundles reales y mock.
    """

    def __init__(self, classes: list[str]) -> None:
        self.classes_ = np.array(classes)

    def inverse_transform(self, indices) -> np.ndarray:
        return self.classes_[np.asarray(indices, dtype=int)]


class _MockModel:
    """Modelo sintético determinístico sobre la columna ``f1``.

    Reglas::

        f1 < 0.5        → "benign"         (idx 0)
        0.5 ≤ f1 < 0.97 → "dos"            (idx 1)
        f1 ≥ 0.97       → "deauth_80211"   (idx 2)

    ``confidence = clamp(|f1 - 0.5| * 2, 0.5, 1.0)`` — siempre ≥ 0.5, lo que
    garantiza que los 3 flujos del fixture de Task 1 ejercen las 3 ramas de
    ``score()`` (demote no ocurre para f1 en {0.2, 0.95, 0.99}).
    """

    CLASSES: tuple[str, ...] = ("benign", "dos", "deauth_80211")

    def predict(self, X) -> np.ndarray:
        f1 = _extract_f1(X)
        idx = np.where(f1 < 0.5, 0, np.where(f1 < 0.97, 1, 2))
        return idx.astype(int)

    def predict_proba(self, X) -> np.ndarray:
        f1 = _extract_f1(X)
        preds = self.predict(X)
        n = len(preds)
        probs = np.zeros((n, 3), dtype=float)
        for i, p in enumerate(preds):
            conf = max(0.5, min(1.0, abs(float(f1[i]) - 0.5) * 2))
            probs[i, p] = conf
            leftover = (1.0 - conf) / 2.0
            for j in range(3):
                if j != p:
                    probs[i, j] = leftover
        return probs


def _extract_f1(X) -> np.ndarray:
    """Saca la columna ``f1`` de un DataFrame o ndarray.

    El mock acepta cualquier input con columna ``'f1'`` o columna ``0``.
    Lazy import de pandas para permitir import del módulo sin pandas en
    entornos donde solo se quiere tocar el nombre (import smoke tests).
    """
    try:
        import pandas as pd  # lazy

        if isinstance(X, pd.DataFrame):
            if "f1" in X.columns:
                return X["f1"].to_numpy(dtype=float)
            return X.iloc[:, 0].to_numpy(dtype=float)
    except ImportError:  # pragma: no cover - pandas es dep core
        pass
    arr = np.asarray(X, dtype=float)
    return arr[:, 0] if arr.ndim == 2 else arr


def _make_mock_bundle() -> dict[str, Any]:
    """Retorna un bundle con la misma forma que ``ModelBundle`` pero mock.

    NO usa TypedDict para evitar ruido de type checker en tests — es un dict
    compatible estructuralmente con ``ids.models.bundle.ModelBundle`` (mismas
    8 keys canónicas + ``is_mock=True`` como marker auditable).
    """
    return {
        "model": _MockModel(),
        "model_type": "rf",  # pretende ser RF para tests de fallback (contrato consumer)
        "label_encoder": _MockLabelEncoder(list(_MockModel.CLASSES)),
        "feature_names": ["f1", "f2", "f3", "f4"],
        "sklearn_version": "mock-0.0.0",
        "threshold": None,
        "saved_at": "1970-01-01T00:00:00Z",
        "cv_mean_f1": 0.0,
        "is_mock": True,  # marker auditable para logs y tests
    }


# ---- Loader con cache + fallback -----------------------------------


@lru_cache(maxsize=1)
def _load_winner() -> dict[str, Any]:
    """Carga ``winner.pkl`` UNA sola vez (API-06) con fallback a mock.

    Uso::

        bundle = _load_winner()
        # Subsecuentes llamadas retornan la misma instancia cacheada.

    La ``lru_cache`` se puede invalidar con ``_load_winner.cache_clear()``
    (tests lo usan vía fixture autouse ``_clear_lru_cache``).

    El fallback mock emite un ``RuntimeWarning`` + log warning para que el
    operador sepa durante sustentación que NO está usando el modelo real.
    Log dual (warnings.warn + logger.warning) porque ambos canales tienen
    consumidores distintos: ``warnings`` aparece en stderr de pytest y uvicorn;
    ``logger`` va al archivo de log del API (Phase 6+).
    """
    path = WINNER_PATH
    if not path.exists():
        warnings.warn(
            f"winner.pkl no encontrado en {path} — usando MockWinnerBundle "
            "(predicciones determinísticas; NO usar en sustentación)",
            RuntimeWarning,
            stacklevel=2,
        )
        logger.warning("Fallback mock winner loaded (no winner.pkl at %s)", path)
        return _make_mock_bundle()

    # lazy — evita coste de joblib + keras si no se usa
    from ids.models.bundle import load_model_bundle

    bundle = load_model_bundle(path)
    logger.info("Model loaded from %s (type=%s)", path, bundle.get("model_type"))
    return dict(bundle)


__all__ = [
    "AlertRecord",
    "WINNER_PATH",
    "_MockLabelEncoder",
    "_MockModel",
    "_load_winner",
    "_make_mock_bundle",
]
