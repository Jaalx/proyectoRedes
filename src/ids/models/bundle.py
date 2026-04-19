"""Serialización ModelBundle con auto-detección por extensión (MODEL-TRAIN-04, 04-01).

Bundle TypedDict empaqueta modelo + metadata → previene pickle-version-mismatch
silencioso (PITFALLS §10) y habilita comparación de versiones en load:

    >>> bundle = load_model_bundle(Path("data/models/random_forest.pkl"))
    >>> if bundle["sklearn_version"] != sklearn.__version__:
    ...     warnings.warn(f"Model trained with sklearn {bundle['sklearn_version']}, "
    ...                   f"loaded with {sklearn.__version__}")

Dos formatos soportados:
- `.pkl` — sklearn estimators (RF, XGB). Bundle completo serializado con joblib.
- `.keras` — Keras models (Autoencoder). El modelo se guarda con `model.save()` en
  formato Keras nativo; el resto del bundle va en sidecar JSON `{stem}.meta.json`
  junto al .keras (mismo directorio). Razón: los Keras models NO son pickleables
  directo (contienen referencias a TF sessions).

Extensiones distintas a .pkl/.keras → ValueError explícito (fail loud).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal, Optional, TypedDict

import joblib


class ModelBundle(TypedDict):
    """Empaqueta modelo + metadata. Usado por RF/XGB/AE (04-02, 04-03)."""

    model: Any
    model_type: Literal["rf", "xgb", "autoencoder"]
    label_encoder: Optional[Any]         # LabelEncoder para RF/XGB; None para AE
    feature_names: list[str]
    sklearn_version: str                  # o keras.__version__ si AE
    threshold: Optional[float]           # sólo AE (reconstruction error threshold)
    saved_at: str                         # ISO-8601 UTC
    cv_mean_f1: Optional[float]          # resumen CV k=5


_BUNDLE_KEYS = frozenset(
    {
        "model", "model_type", "label_encoder", "feature_names",
        "sklearn_version", "threshold", "saved_at", "cv_mean_f1",
    }
)


def _meta_sidecar_path(keras_path: Path) -> Path:
    """Para `autoencoder.keras` → `autoencoder.meta.json` en el mismo dir."""
    return keras_path.with_suffix(".meta.json")


def save_model_bundle(bundle: ModelBundle, path: Path) -> None:
    """Serializa el bundle con auto-detección por `path.suffix`.

    - `.pkl` → `joblib.dump(bundle, path)` (bundle completo pickleado).
    - `.keras` → `bundle['model'].save(path)` + sidecar JSON con el resto.

    Args:
        bundle: ModelBundle con las 8 keys canónicas.
        path: destino. Se crean directorios padres si no existen.

    Raises:
        ValueError: si `path.suffix` no es `.pkl` ni `.keras`.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()

    if suffix == ".pkl":
        joblib.dump(dict(bundle), path)
        return

    if suffix == ".keras":
        # Keras save — el modelo sabe cómo serializarse en formato nativo
        model = bundle["model"]
        model.save(path)
        # Sidecar JSON con el resto del bundle (todo excepto 'model')
        meta = {k: v for k, v in bundle.items() if k != "model"}
        # label_encoder podría no ser JSON-serializable; para AE es None por contrato
        # Guardamos solo los scalars y listas serializables
        _meta_sidecar_path(path).write_text(
            json.dumps(meta, default=str, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return

    raise ValueError(
        f"Unsupported extension {suffix!r}. Use '.pkl' (sklearn) or '.keras' (Keras)."
    )


def load_model_bundle(path: Path) -> ModelBundle:
    """Carga el bundle desde disco con auto-detección por `path.suffix`.

    - `.pkl` → `joblib.load(path)` retorna el bundle completo.
    - `.keras` → `keras.models.load_model(path)` + sidecar JSON merge.

    Args:
        path: ruta al archivo creado por `save_model_bundle`.

    Returns:
        ModelBundle reconstituido con las 8 keys canónicas.

    Raises:
        ValueError: si la extensión no es soportada o si el bundle
            cargado no tiene estructura esperada (falta 'model' o
            'model_type'). Fail loud — preferible a breakage silencioso
            en Phase 5 evaluación o Phase 6 inferencia.
    """
    suffix = path.suffix.lower()

    if suffix == ".pkl":
        bundle = joblib.load(path)
        if not isinstance(bundle, dict) or "model" not in bundle or "model_type" not in bundle:
            raise ValueError(
                "Expected ModelBundle dict with keys 'model' and 'model_type', got "
                f"{type(bundle).__name__}. Archivo obsoleto — re-serializar con "
                "save_model_bundle()."
            )
        return bundle  # type: ignore[return-value]

    if suffix == ".keras":
        # Lazy import — keras sólo se carga si el path lo requiere
        try:
            from keras.models import load_model  # type: ignore[import-not-found]
        except ImportError as exc:
            raise ValueError(
                "Loading .keras requires tensorflow/keras installed. "
                "Install via `pip install -r requirements.txt`."
            ) from exc

        model = load_model(path)
        sidecar = _meta_sidecar_path(path)
        if not sidecar.exists():
            raise ValueError(
                f"Sidecar metadata missing: {sidecar}. Re-serializar con save_model_bundle()."
            )
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
        if "model_type" not in meta:
            raise ValueError(
                f"Sidecar metadata malformed: falta 'model_type'. {sidecar}"
            )
        return {"model": model, **meta}  # type: ignore[return-value]

    raise ValueError(
        f"Unsupported extension {suffix!r}. Use '.pkl' (sklearn) or '.keras' (Keras)."
    )
