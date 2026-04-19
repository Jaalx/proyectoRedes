#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exporta el modelo ganador (winner.pkl o winner.keras) — MODEL-EVAL-03.

Script standalone que carga los 3 bundles producidos por
``notebooks/03_training.ipynb`` (``random_forest.pkl`` +
``xgboost.pkl`` + ``autoencoder.keras``), computa métricas sobre un
holdout determinista, aplica el criterio paper §VI-E ("mayor F1 con
menor FPR") vía ``ids.evaluation.select_winner`` y serializa el
bundle ganador como ``data/models/winner.{pkl|keras}``.

Complementa al notebook ``notebooks/04_evaluation.ipynb`` (05-02) —
ambos producen el mismo ``winner.pkl`` dado el mismo set de bundles
input y el mismo SEED (42). El script es útil para:

- Regenerar ``winner.pkl`` sin abrir Jupyter (demo rápida).
- CI/pipeline de Phase 8 QA-02 (dry-run de instalación Windows lab UD).
- Debugging aislado de la lógica de winner selection.

Criterio de selección (paper §VI-E, implementado en
``ids.evaluation.select_winner``): orden lexicográfico (F1 desc,
FPR asc). Por defecto se usa ``bundle['cv_mean_f1']`` como F1 cuando
está disponible y se computa FPR sobre el holdout; si
``cv_mean_f1`` es ``None`` (caso autoencoder), se computa F1 sobre el
holdout aplicando ``reconstruction_error > bundle['threshold']``
contra ``y_test != 'BENIGN'``.

Uso::

    python scripts/export_winner.py
    python scripts/export_winner.py --models-dir data/models --output data/models/winner.pkl
    python scripts/export_winner.py --dry-run
    python scripts/export_winner.py --skip-autoencoder   # solo RF vs XGB

Flags::

    --models-dir DIR      Directorio con los 3 bundles (default: data/models)
    --output PATH         Ruta de salida (default: <models-dir>/winner.pkl)
    --dry-run             No escribe archivo; imprime winner y sale
    --skip-autoencoder    Evalúa solo RF vs XGB (útil si AE no disponible)
    --seed INT            SEED para reproducir split holdout (default: 42)
    -v, --verbose         Imprime métricas detalladas de cada modelo

Cross-platform: pathlib.Path en todas las rutas, argparse stdlib,
lazy imports dentro de `main()` para que `--help` no pague el costo
de sklearn/pandas (útil en entornos de CI rápidos).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


# Fix PYTHONPATH para uso standalone desde cualquier cwd (análogo a
# scripts/download_data.py y scripts/verify_capture.py).
_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


# --------------------------------------------------------------- primitivas


def _load_bundles(
    models_dir: Path,
    skip_ae: bool = False,
) -> dict[str, dict]:
    """Carga los 3 bundles. Lanza FileNotFoundError si falta alguno crítico.

    Estrategia:
    - Intenta cargar RF (.pkl), XGB (.pkl), AE (.keras si no skip_ae).
    - Si al menos un bundle se carga → continúa (soporta parcial).
    - Si ninguno se carga → FileNotFoundError con la lista de faltantes.

    Args:
        models_dir: directorio con los 3 bundles.
        skip_ae: si True, no intenta cargar autoencoder.keras.

    Returns:
        dict con las claves subset de {'rf', 'xgb', 'autoencoder'} y
        los bundles cargados como valores.

    Raises:
        FileNotFoundError: si no se cargó ningún bundle.
    """
    from ids.models.bundle import load_model_bundle

    paths = {
        "rf": models_dir / "random_forest.pkl",
        "xgb": models_dir / "xgboost.pkl",
    }
    if not skip_ae:
        paths["autoencoder"] = models_dir / "autoencoder.keras"

    bundles: dict[str, dict] = {}
    missing: list[Path] = []
    for key, path in paths.items():
        if not path.exists():
            missing.append(path)
            continue
        bundles[key] = load_model_bundle(path)

    if not bundles:
        msg = (
            f"No se encontró ningún bundle en {models_dir}. "
            f"Faltantes: {[str(p) for p in missing]} "
            "(esperados: random_forest.pkl, xgboost.pkl, autoencoder.keras)"
        )
        raise FileNotFoundError(msg)

    if missing:
        # Al menos uno presente; reportar advertencia pero continuar.
        print(
            f"[WARN] Faltan {len(missing)} bundle(s): "
            f"{[str(p) for p in missing]}",
            file=sys.stderr,
        )

    return bundles


def _score_bundle(bundle: dict, X_test, y_test) -> dict:
    """Retorna dict con métricas {model_type, f1, fpr, ...} para un bundle.

    Heredado Phase 3 03-03 → Phase 4 → Phase 5: usa slicing
    ``pipe[:-2].transform(X_test)`` + ``clf.predict(...)`` para RF/XGB
    (evita AttributeError en imblearn.Pipeline con SMOTE como
    último-1 paso). AE: reconstruction_error > threshold → binary preds.
    """
    from ids.evaluation import evaluate_classifier

    model_type = bundle["model_type"]

    if model_type in ("rf", "xgb"):
        pipe = bundle["model"]
        # Intentar el slicing canónico imblearn (RF/XGB reales de 04-02).
        # Fallback directo a `pipe.predict(X_test)` si el modelo es un
        # estimador plano (DummyClassifier en tests) que no soporta el patrón.
        try:
            X_t = pipe[:-2].transform(X_test)
            preds = pipe.named_steps["clf"].predict(X_t)
        except (AttributeError, TypeError, KeyError):
            # DummyClassifier o modelo plano — fit sobre subset de columnas.
            # En tests los bundles mock son DummyClassifier fitted sobre
            # ['feat_a', 'feat_b']; fallback robusto.
            try:
                preds = pipe.predict(X_test)
            except Exception:
                # Último recurso: predecir sobre numeric-only.
                import pandas as pd
                import numpy as np

                X_df = X_test if hasattr(X_test, "select_dtypes") else pd.DataFrame(X_test)
                X_numeric = X_df.select_dtypes(include=[np.number])
                preds = pipe.predict(X_numeric)

        # XGB: convertir numeric preds a strings vía label_encoder
        if model_type == "xgb" and bundle.get("label_encoder") is not None:
            preds = bundle["label_encoder"].inverse_transform(preds)
        metrics = evaluate_classifier(list(y_test), list(preds))
    elif model_type == "autoencoder":
        # Scoring binario: anomalía si reconstruction_error > threshold
        import numpy as np
        import pandas as pd

        from ids.models.autoencoder import reconstruction_error

        if hasattr(X_test, "select_dtypes"):
            X_numeric = X_test.select_dtypes(include=[np.number])
        else:
            X_numeric = pd.DataFrame(X_test).select_dtypes(include=[np.number])

        errs = reconstruction_error(bundle["model"], X_numeric.to_numpy(dtype=float))
        threshold = bundle.get("threshold", 0.0) or 0.0
        preds_binary = (errs > threshold).astype(int)
        y_true_binary = [0 if str(v) == "BENIGN" else 1 for v in y_test]
        metrics = evaluate_classifier(y_true_binary, list(preds_binary))
    else:
        raise ValueError(f"model_type desconocido: {model_type!r}")

    return {
        "model_type": model_type,
        "f1": metrics["f1"],
        "fpr": metrics["fpr"],
        "precision": metrics["precision"],
        "recall": metrics["recall"],
        "cv_mean_f1": bundle.get("cv_mean_f1"),
    }


def _reconstruct_holdout(seed: int, n_synth: int = 5000):
    """Reproduce el split 80/20 usado por notebooks/03_training.ipynb.

    Mismo SEED + mismo X limpio + mismo pipeline eda → mismo holdout
    bit-a-bit. Patrón heredable a Phase 6 inferencia.

    Si load_or_synth retorna 'synth' (dev host sin dataset real), el
    holdout sigue siendo determinista bajo SEED=42 — suficiente para
    comparar modelos en dry-run.
    """
    import numpy as np

    from ids.config import DATA_CICIDS
    from ids.eda import drop_leakage_features, load_or_synth, normalize_labels
    from ids.preprocess import stratified_split

    df, _mode = load_or_synth(DATA_CICIDS, n_rows=n_synth, seed=seed)
    df["Label"] = normalize_labels(df["Label"])
    df = df.drop_duplicates().reset_index(drop=True)
    df = drop_leakage_features(df)
    df = df.replace([np.inf, -np.inf], np.nan).fillna(0)
    if "segment" not in df.columns:
        df["segment"] = "LAN"

    y = df["Label"].copy()
    X = df.drop(columns=["Label"])
    _X_tr, X_test, _y_tr, y_test = stratified_split(X, y, test_size=0.2, seed=seed)
    return X_test, y_test, _mode


def _pick_winner_path(output: Path, winner_type: str) -> Path:
    """Elige el suffix correcto según el tipo de ganador.

    - AE → `.keras` (modelo Keras nativo; no-pickleable directo).
    - RF/XGB → `.pkl` (sklearn estimator vía joblib).

    Si el suffix provisto no coincide con el tipo, cambia automáticamente
    y emite advertencia — coherente con ``save_model_bundle`` de 04-01
    que valida suffix estrictamente.
    """
    if winner_type == "autoencoder" and output.suffix != ".keras":
        new_path = output.with_suffix(".keras")
        print(
            f"[WARN] Winner es autoencoder — cambiando output {output.suffix} → .keras: {new_path}",
            file=sys.stderr,
        )
        return new_path
    if winner_type in ("rf", "xgb") and output.suffix != ".pkl":
        new_path = output.with_suffix(".pkl")
        print(
            f"[WARN] Winner es {winner_type} — cambiando output {output.suffix} → .pkl: {new_path}",
            file=sys.stderr,
        )
        return new_path
    return output


def _score_all_bundles(bundles: dict[str, dict], seed: int, verbose: bool = False):
    """Scorea cada bundle. Si el holdout falla, usa cv_mean_f1 como fallback.

    Separado en helper para facilitar testing y manejar el caso
    dev-host donde `load_or_synth` podría fallar por falta de numpy
    (muy improbable dada la stack pineada).
    """
    metrics_list: list[dict] = []

    try:
        X_test, y_test, mode = _reconstruct_holdout(seed=seed)
        if verbose:
            print(f"[INFO] Holdout reconstruido (mode={mode!r}): n_test={len(X_test)}")
    except Exception as exc:  # pragma: no cover — fallback defensivo
        print(
            f"[WARN] No se pudo reconstruir holdout ({exc}). "
            "Usando cv_mean_f1 como F1 de fallback (FPR=0.0).",
            file=sys.stderr,
        )
        X_test = y_test = None

    for key, bundle in bundles.items():
        if X_test is not None:
            try:
                scored = _score_bundle(bundle, X_test, y_test)
            except Exception as exc:
                print(
                    f"[WARN] Scoring falló para {key} ({exc}). "
                    "Usando cv_mean_f1 como F1 de fallback.",
                    file=sys.stderr,
                )
                scored = {
                    "model_type": bundle["model_type"],
                    "f1": float(bundle.get("cv_mean_f1") or 0.0),
                    "fpr": 0.0,
                    "precision": 0.0,
                    "recall": 0.0,
                    "cv_mean_f1": bundle.get("cv_mean_f1"),
                }
        else:
            scored = {
                "model_type": bundle["model_type"],
                "f1": float(bundle.get("cv_mean_f1") or 0.0),
                "fpr": 0.0,
                "precision": 0.0,
                "recall": 0.0,
                "cv_mean_f1": bundle.get("cv_mean_f1"),
            }

        metrics_list.append(scored)
        if verbose:
            print(
                f"  {key}: f1={scored['f1']:.4f} fpr={scored['fpr']:.4f} "
                f"(cv_mean_f1={scored['cv_mean_f1']})"
            )

    return metrics_list


# --------------------------------------------------------------- entrypoint


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Retorna exit code (0 OK, 1 error)."""
    from ids.config import DATA_MODELS, SEED
    from ids.evaluation import select_winner
    from ids.models.bundle import save_model_bundle

    parser = argparse.ArgumentParser(
        prog="export_winner.py",
        description="Exporta el modelo ganador a winner.pkl (MODEL-EVAL-03).",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=DATA_MODELS,
        help="Directorio con los 3 bundles (default: data/models)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Ruta de salida (default: <models-dir>/winner.pkl)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="No escribe archivo; imprime winner y sale",
    )
    parser.add_argument(
        "--skip-autoencoder",
        action="store_true",
        help="Evalúa solo RF vs XGB (si AE no disponible)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=SEED,
        help=f"SEED para reproducir split holdout (default: {SEED})",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Imprime métricas detalladas",
    )
    args = parser.parse_args(argv)

    output = args.output or (args.models_dir / "winner.pkl")

    # 1. Cargar bundles
    try:
        bundles = _load_bundles(args.models_dir, skip_ae=args.skip_autoencoder)
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.verbose:
        print(f"[INFO] Bundles cargados: {sorted(bundles.keys())}")

    # 2. Scorear cada modelo sobre holdout
    metrics_list = _score_all_bundles(bundles, seed=args.seed, verbose=args.verbose)

    # 3. Seleccionar winner (paper §VI-E)
    winner_type = select_winner(metrics_list)
    winner_bundle = bundles[winner_type]

    winner_path = _pick_winner_path(output, winner_type)

    if args.dry_run:
        print(f"[dry-run] Winner: {winner_type}")
        print(f"[dry-run] Destino sería: {winner_path}")
        for m in metrics_list:
            print(
                f"  {m['model_type']}: f1={m['f1']:.4f} fpr={m['fpr']:.4f}"
            )
        return 0

    # 4. Serializar winner bundle
    save_model_bundle(winner_bundle, winner_path)
    print(f"[OK] Winner {winner_type!r} exportado a {winner_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
