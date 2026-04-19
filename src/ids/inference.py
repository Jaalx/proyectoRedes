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

    Confianza por tiers (evita el float-precision trap IEEE-754 de
    ``|f1 - 0.5| * 2``, que da 0.8999999999999999 para f1=0.95)::

        f1 < 0.5        → conf = 0.8          (benign confiado)
        0.5 ≤ f1 < 0.9  → conf = 0.7          (dos medio — promote no aplica)
        0.9 ≤ f1 < 0.97 → conf = 0.92         (dos + promote a "alto")
        f1 ≥ 0.97       → conf = 0.98         (deauth + promote a "crítico")

    Estos tiers garantizan que el fixture de Task 1 (f1 ∈ {0.2, 0.95, 0.99})
    ejerce las 3 ramas de ``score()`` con umbrales estables y deterministas.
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
            # Tiers discretos — NO usar |f1-0.5|*2 (float-precision trap).
            fi = float(f1[i])
            if fi < 0.5:
                conf = 0.8
            elif fi < 0.9:
                conf = 0.7
            elif fi < 0.97:
                conf = 0.92  # ≥ 0.9 → promote ✓
            else:
                conf = 0.98  # ≥ 0.9 → promote ✓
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


# ---- classify_flows -------------------------------------------------


def _now_iso() -> str:
    """ISO-8601 UTC — mismo formato que ``ids.storage.queries._utcnow_iso``."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def classify_flows(
    df,  # pd.DataFrame — tipo lazy (import en el body para diagnostic claro)
    *,
    persist: bool = True,
    segment: Literal["LAN", "WLAN"] = "LAN",
    source: str = "notebook",
    db_path: Optional[Path] = None,
) -> list[AlertRecord]:
    """Clasifica flujos con el ganador + deriva ``risk_level`` + (opcional) persiste.

    Args:
        df: DataFrame con features (subset ⊇ ``feature_names`` del bundle).
            Se espera que contenga al menos una columna ``flow_id`` — si no, se
            inyectan IDs autoincrementales ``flow-<i>``. Columnas faltantes
            respecto a ``bundle['feature_names']`` se rellenan con ``0.0`` y se
            loguea un warning (contrato consumer-friendly para notebooks y API).
        persist: si ``True``, abre un ``run`` en SQLite, inserta cada evento +
            alerta dentro de una transacción única y cierra con
            ``status='ok'``. Si ``False``, NO importa ``ids.storage`` (evita
            coste + permite tests aislados).
        segment: ``'LAN'`` (default — CICIDS2017) o ``'WLAN'`` (capturas UD).
            Se adhiere a TODOS los AlertRecord retornados y a cada event/alert
            persistido.
        source: etiqueta libre registrada en la tabla ``runs`` (p.ej.
            ``'api:/classify'``, ``'api:/upload:sample.pcap'``, ``'notebook'``).
        db_path: override de DB (para tests); si ``None``, usa
            ``ids.config.DB_PATH``.

    Returns:
        Lista de ``AlertRecord`` — SÓLO flujos NO-benignos (``risk_level`` is not
        ``None``). Los flujos benignos se registran en ``events`` si
        ``persist=True`` pero NO en ``alerts``.

    Raises:
        ImportError: si pandas no está instalado (fail loud con mensaje claro).
        RuntimeError / sqlite3.IntegrityError: si el flujo de persistencia falla
            — el context manager de ``get_connection`` hace ``rollback`` y
            re-lanza (STORE-03).
    """
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - pandas es dep core
        raise ImportError(
            "classify_flows requires pandas. Install via "
            "`pip install -r requirements.txt`."
        ) from exc

    # Caso vacío — return temprano antes de tocar modelo/DB/storage (no side-effect).
    if len(df) == 0:
        # Aún así cargamos el winner si no está cacheado para emitir el warning
        # del mock durante sustentación (hace visible la degradación).
        _load_winner()
        return []

    bundle = _load_winner()
    feature_names: list[str] = list(bundle["feature_names"])

    # Inyecta flow_id si falta (contrato consumer: /classify puede no entregarlo).
    if "flow_id" not in df.columns:
        df = df.assign(flow_id=[f"flow-{i}" for i in range(len(df))])

    # Seleccionar sólo columnas conocidas por el modelo; faltantes → 0.0.
    # (tolera que el caller entregue un DF con extras como src_ip/dst_ip).
    missing = [c for c in feature_names if c not in df.columns]
    if missing:
        logger.warning(
            "classify_flows: columnas faltantes rellenadas con 0.0: %s", missing
        )
        fills = {c: 0.0 for c in missing}
        df = df.assign(**fills)
    X = df[feature_names]

    probs = np.asarray(bundle["model"].predict_proba(X))
    preds = np.asarray(bundle["model"].predict(X))
    labels = bundle["label_encoder"].inverse_transform(preds)

    # ---- Branch persist=False: NO tocar ids.storage --------------
    if not persist:
        records: list[AlertRecord] = []
        for i, row in enumerate(df.itertuples(index=False)):
            label = str(labels[i])
            confidence = float(np.max(probs[i]))
            flow_id = str(getattr(row, "flow_id", f"flow-{i}"))
            risk = score(label=label, confidence=confidence, attack_type=label)
            if risk is None:
                continue
            records.append(
                AlertRecord(
                    flow_id=flow_id,
                    label=label,
                    confidence=confidence,
                    attack_type=label,
                    segment=segment,
                    risk_level=risk,
                    timestamp=_now_iso(),
                )
            )
        return records

    # ---- Branch persist=True: tx única con events + alerts + run ---
    # Lazy imports — aíslan a los tests ``persist=False`` de cualquier dep a
    # ``ids.storage``. init_db es idempotente; se invoca al primer llamado.
    from ids.storage import (
        create_run,
        finish_run,
        get_connection,
        init_db,
        insert_alert,
        insert_event,
    )

    init_db(db_path)

    records = []
    # get_connection es context manager transaccional: commit on clean exit,
    # rollback on exception. Toda la tx (create_run + inserts + finish_run)
    # ocurre dentro de este with para atomicidad (STORE-03).
    with get_connection(db_path) as conn:
        run_id = create_run(conn, source=source, n_flows=int(len(df)))
        for i, row in enumerate(df.itertuples(index=False)):
            label = str(labels[i])
            confidence = float(np.max(probs[i]))
            flow_id = str(getattr(row, "flow_id", f"flow-{i}"))
            src_ip = getattr(row, "src_ip", None)
            dst_ip = getattr(row, "dst_ip", None)
            risk = score(label=label, confidence=confidence, attack_type=label)
            ts = _now_iso()

            # Persistir el event SIEMPRE (incluso benign) para auditoría.
            insert_event(
                conn,
                {
                    "run_id": run_id,
                    "flow_id": flow_id,
                    "src_ip": src_ip,
                    "dst_ip": dst_ip,
                    "predicted_class": label,
                    "confidence": confidence,
                    "attack_type": label,
                    "segment": segment,
                    "risk_level": risk,  # NULL si benign — schema lo permite
                    "timestamp": ts,
                },
            )

            if risk is None:
                continue

            records.append(
                AlertRecord(
                    flow_id=flow_id,
                    label=label,
                    confidence=confidence,
                    attack_type=label,
                    segment=segment,
                    risk_level=risk,
                    timestamp=ts,
                )
            )

            insert_alert(
                conn,
                {
                    "run_id": run_id,
                    "flow_id": flow_id,
                    "label": label,
                    "confidence": confidence,
                    "attack_type": label,
                    "segment": segment,
                    "risk_level": risk,
                    "timestamp": ts,
                },
            )

        finish_run(conn, run_id, n_alerts=len(records), status="ok")

    return records


__all__ = [
    "AlertRecord",
    "WINNER_PATH",
    "_MockLabelEncoder",
    "_MockModel",
    "_load_winner",
    "_make_mock_bundle",
    "classify_flows",
]
