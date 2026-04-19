"""Serialización de pipeline con bundle de metadatos (MODEL-PREP-02).

Bundle previene pickle-version-mismatch silencioso (PITFALLS §10). Al cargar
el pipeline en una venv con sklearn diferente, el consumidor puede comparar
`bundle['sklearn_version']` vs `sklearn.__version__` y emitir warning explícito
en lugar de errores opacos durante `transform` o `predict`.

`feature_names` se persiste para que la inferencia (Phase 6) pueda reordenar
las columnas del DataFrame de entrada: `X = X[bundle['feature_names']]`
(PITFALLS §14 — feature-name mismatch silencioso).

Uso canónico (Phase 3 notebook y Phase 4 training):

    >>> from ids.preprocess import save_pipeline, load_pipeline
    >>> save_pipeline(pipe, DATA_MODELS / "preprocess.pkl", feature_names=cols)
    >>> bundle = load_pipeline(DATA_MODELS / "preprocess.pkl")
    >>> pipe_restored = bundle["pipeline"]
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import sklearn


def save_pipeline(pipeline: Any, path: Path, feature_names: list[str]) -> None:
    """Serializa el pipeline + metadatos en un bundle dict (MODEL-PREP-02).

    Crea directorios padres si no existen (`mkdir(parents=True, exist_ok=True)`).
    Escribe con `joblib.dump` — optimizado para numpy arrays de sklearn,
    superior a pickle crudo per sklearn docs.

    Args:
        pipeline: objeto `imblearn.pipeline.Pipeline` (o cualquier estimador
            sklearn-compatible).
        path: ruta destino (p.ej. `DATA_MODELS / "preprocess.pkl"` en el
            notebook de Phase 3).
        feature_names: lista ordenada de columnas consumidas por el pipeline.
            Se almacena como `list` (no tuple) para que `bundle['feature_names']`
            sea subscribible directamente al reindexar DataFrames.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "pipeline": pipeline,
        "sklearn_version": sklearn.__version__,
        "feature_names": list(feature_names),
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(bundle, path)


def load_pipeline(path: Path) -> dict:
    """Carga el bundle serializado (MODEL-PREP-02).

    Args:
        path: ruta del archivo `.pkl` creado por `save_pipeline`.

    Returns:
        Bundle dict con claves: `pipeline`, `sklearn_version`,
        `feature_names`, `saved_at`.

    Raises:
        ValueError: si el archivo no tiene estructura de bundle (objeto
            no-dict o dict sin clave `'pipeline'`). Fallo ruidoso preferible
            a breakage silencioso en `transform`.
    """
    bundle = joblib.load(path)
    if not isinstance(bundle, dict) or "pipeline" not in bundle:
        raise ValueError(
            f"Expected bundle dict with key 'pipeline', got "
            f"{type(bundle).__name__}. Archivo obsoleto — re-serializar con "
            "save_pipeline()."
        )
    return bundle
