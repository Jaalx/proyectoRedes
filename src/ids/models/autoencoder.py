"""Autoencoder trainer (MODEL-TRAIN-03, Plan 04-03).

Implementa un autoencoder denso Keras 3 / TensorFlow 2.21 entrenado
EXCLUSIVAMENTE sobre tráfico benigno (y == BENIGN). El autoencoder
aprende a reconstruir entradas normales; cualquier input con
reconstruction_error > threshold se marca como anómalo.

Arquitectura (4 capas densas, bottleneck simétrico 32):

    Input (n_features)
      ↓ Dense(64, relu)
      ↓ Dense(32, relu)            ← bottleneck
      ↓ Dense(64, relu)
      ↓ Dense(n_features, linear)  ← reconstruction

Training:
- Loss: MSE (Mean Squared Error sobre reconstrucción)
- Optimizer: Adam (default Keras 3 learning_rate=0.001)
- EarlyStopping: monitor='val_loss', patience=3, restore_best_weights=True
- Split interno 70/15/15 train/val/test — los 3 splits son benign-only

Threshold selection (gate PITFALLS §15):
- threshold = np.percentile(reconstruction_error_val, percentile)
- percentile ∈ {95, 99} — 95 captura más anomalías con más FP;
  99 es más conservador, menos FP. Notebook 04-04 elige 95 por
  default; Phase 5 puede comparar ambos.
- CRÍTICO: el percentil se calcula sobre el split de VALIDACIÓN, NO de
  test. El test set se reserva para la evaluación final de Phase 5.

Lazy imports: `import keras` / `import tensorflow` viven dentro de las
funciones porque:
1. El submódulo debe ser importable aunque TF no esté (dev host macOS arm64)
2. Keras 3 con TF backend descarga ~500MB — no pagar el costo a menos
   que se entrene efectivamente

Patrón heredado de:
- `scripts/verify_capture._load_scapy()` (01-04) — lazy import de scapy
- `ids.features.flow_extractor.extract_flows_from_pcap` (03-02) — lazy NFStream
- `ids.models.bundle.load_model_bundle` rama `.keras` (04-01) — lazy keras
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from ids.config import SEED


def _seed_tf() -> None:
    """Fija semillas para reproducibilidad (Keras + TF + NumPy).

    Keras 3 con TF backend hereda seed TF para ops aleatorias
    (inicialización de pesos, shuffle de batches). NOTA: para
    determinismo estricto bit-a-bit adicional puede invocarse
    `tf.config.experimental.enable_op_determinism()` pero suele
    ralentizar 10x; se deja OFF por default.
    """
    import random

    import tensorflow as tf  # type: ignore[import-not-found]

    np.random.seed(SEED)
    random.seed(SEED)
    tf.random.set_seed(SEED)


def _build_autoencoder(input_dim: int) -> Any:
    """Construye el Keras Sequential autoencoder 4-layer denso.

    Arquitectura:
        Input(input_dim) → Dense(64, relu) → Dense(32, relu)
                        → Dense(64, relu) → Dense(input_dim, linear)

    Loss=MSE, optimizer=Adam (learning_rate=0.001 default Keras 3).
    """
    from keras import Sequential  # type: ignore[import-not-found]
    from keras.layers import Dense, Input  # type: ignore[import-not-found]

    model = Sequential(
        [
            Input(shape=(input_dim,)),
            Dense(64, activation="relu"),
            Dense(32, activation="relu"),  # bottleneck
            Dense(64, activation="relu"),
            Dense(input_dim, activation="linear"),
        ]
    )
    model.compile(optimizer="adam", loss="mse")
    return model


def train_autoencoder(
    X: pd.DataFrame | np.ndarray,
    y: pd.Series | np.ndarray,
    val_split: float = 0.15,
    test_split: float = 0.15,
    threshold_percentile: float = 95.0,
    epochs: int = 20,
    batch_size: int = 256,
    benign_label: str = "BENIGN",
) -> tuple[Any, float, dict]:
    """Entrena un autoencoder sobre X[y==benign_label] únicamente (MODEL-TRAIN-03).

    Criterio #3 de Phase 4 success: "El autoencoder fue entrenado
    exclusivamente sobre `X_train[y_train == 'BENIGN']` — verificado con
    una celda de assert". Este trainer garantiza ese invariante filtrando
    las filas benignas ANTES de cualquier split interno; el array de
    labels `y` solo se usa para construir la `benign_mask` — el
    autoencoder NUNCA ve las labels.

    Args:
        X: DataFrame o ndarray con features numéricas (post-preprocessing
            de Phase 3 — scaled + encoded). Si es DataFrame, se convierte
            a ndarray float internamente.
        y: labels (Series o ndarray). Solo se usa para filtrar filas
            benignas.
        val_split: fracción de X_benign para validación (default 0.15).
        test_split: fracción de X_benign para test (default 0.15 — Phase 5
            lo consume vía `model.X_test_benign_`). train = 1 - val - test
            (default 0.70).
        threshold_percentile: 95 o 99 (PITFALLS §15). Se computa sobre
            reconstruction_error(X_val).
        epochs: cantidad de epochs (default 20). EarlyStopping corta antes
            si val_loss no mejora.
        batch_size: tamaño de batch (default 256).
        benign_label: string exacto de la clase benigna (default 'BENIGN').

    Returns:
        Tupla `(fitted_keras_model, threshold_float, history_dict)`:
            - model: Keras Sequential entrenado. Expone atributos custom:
                * `n_train_benign_`, `n_val_benign_`, `n_test_benign_`: ints
                * `X_val_benign_`, `X_test_benign_`: ndarrays (para que
                  Phase 5 recompute reconstruction_error sin re-split)
            - threshold: percentil del error sobre VAL set (float)
            - history: dict de keras.callbacks.History.history (loss,
                val_loss por epoch)

    Raises:
        ValueError: si quedan <10 filas benignas tras el filtro — el
            split 70/15/15 + entrenamiento requiere un mínimo razonable.
    """
    from keras.callbacks import EarlyStopping  # type: ignore[import-not-found]

    _seed_tf()

    # ---- Filtrar solo filas benignas --------------------------------
    # Criterio #3 MODEL-TRAIN-03: el autoencoder NUNCA ve tráfico DoS/malicious
    if isinstance(X, pd.DataFrame):
        X_arr = X.to_numpy(dtype=float, copy=True)
    else:
        X_arr = np.asarray(X, dtype=float)
    y_arr = np.asarray(y)
    benign_mask = y_arr == benign_label
    X_benign = X_arr[benign_mask]

    if len(X_benign) < 10:
        raise ValueError(
            f"Insuficientes filas benignas ({len(X_benign)}); "
            "el autoencoder requiere >=10 filas para split 70/15/15 + entrenamiento."
        )

    # ---- Split 70/15/15 (train_test_split x2) -----------------------
    # 1) Separar test (0.15) del resto
    # 2) Separar val del resto (0.15 del total ≈ 0.176 del rest)
    test_ratio = test_split
    val_ratio_of_rest = val_split / (1.0 - test_ratio)

    X_rest, X_test = train_test_split(
        X_benign, test_size=test_ratio, random_state=SEED, shuffle=True
    )
    X_train, X_val = train_test_split(
        X_rest, test_size=val_ratio_of_rest, random_state=SEED, shuffle=True
    )

    # ---- Construir + entrenar ---------------------------------------
    input_dim = X_train.shape[1]
    model = _build_autoencoder(input_dim)
    early = EarlyStopping(
        monitor="val_loss", patience=3, restore_best_weights=True
    )
    history = model.fit(
        X_train,
        X_train,  # autoencoder: target == input
        validation_data=(X_val, X_val),
        epochs=epochs,
        batch_size=batch_size,
        callbacks=[early],
        verbose=0,
    )

    # ---- Threshold = percentil sobre reconstruction_error(X_val) ----
    # PITFALLS §15: el percentil va sobre VAL, no sobre test (Phase 5 usa test)
    errs_val = reconstruction_error(model, X_val)
    threshold = float(np.percentile(errs_val, threshold_percentile))

    # ---- Atributos custom para introspection + Phase 5 --------------
    # Patrón análogo a `pipe.label_encoder_` de 04-02 train_xgb.
    # Phase 5 usa `X_test_benign_` para medir FPR en held-out sin re-split.
    setattr(model, "n_train_benign_", int(len(X_train)))
    setattr(model, "n_val_benign_", int(len(X_val)))
    setattr(model, "n_test_benign_", int(len(X_test)))
    setattr(model, "X_val_benign_", X_val)
    setattr(model, "X_test_benign_", X_test)

    return model, threshold, dict(history.history)


def reconstruction_error(model: Any, X: np.ndarray) -> np.ndarray:
    """MSE por fila entre X y model.predict(X).

    Helper público — Phase 5 lo consume para calcular FPR sobre
    `model.X_test_benign_` sin duplicar lógica.

    Args:
        model: autoencoder Keras fitteado.
        X: ndarray shape (n, input_dim).

    Returns:
        ndarray shape (n,) con el error de reconstrucción por fila
        (mean squared error sobre las `input_dim` dimensiones).
    """
    X = np.asarray(X, dtype=float)
    X_reconstructed = np.asarray(model.predict(X, verbose=0))
    return np.mean((X - X_reconstructed) ** 2, axis=1)
