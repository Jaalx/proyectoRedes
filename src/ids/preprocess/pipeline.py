"""Pipeline de preparación CRISP-DM Fase 3 (MODEL-PREP-01).

Blindaje: SMOTE leakage (PITFALLS §1) resuelto por `imblearn.pipeline.Pipeline`
(NO `sklearn.pipeline.Pipeline` — bypass silencioso en CV). Scaler leakage
(PITFALLS §2) resuelto por fit_transform dentro del pipeline (scaler ve solo
X_train, nunca X_test).

Orden de pasos (gate Phase 3 success criteria #1):

    1. preprocessor: ColumnTransformer
         - 'num': MinMaxScaler sobre numeric_features
         - 'cat': OneHotEncoder(handle_unknown='ignore', sparse_output=False)
                  sobre categorical_features
    2. smote: SMOTE(random_state=SEED, k_neighbors=5)

Nota: `handle_unknown='ignore'` protege contra categorías no vistas en test
(p.ej. nuevo segmento) emitiendo un vector 0s en vez de lanzar excepción.
`verbose_feature_names_out=False` evita prefijos redundantes ("num__a").
"""
from __future__ import annotations

from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline  # NO sklearn.pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder

from ids.config import SEED


def build_preprocess_pipeline(
    numeric_features: list[str],
    categorical_features: list[str] | None = None,
) -> Pipeline:
    """Construye el pipeline MinMax + OneHot + SMOTE (MODEL-PREP-01).

    Args:
        numeric_features: columnas numéricas (post-drop_leakage → ~71 features
            en CICIDS2017 tras aplicar `ids.eda.drop_leakage_features`).
        categorical_features: default `["segment"]` (DATA-05). El único
            categorical del proyecto es `segment ∈ {LAN, WLAN}`; si hubiera
            más, pasarlos explícitamente.

    Returns:
        `imblearn.pipeline.Pipeline` con 2 pasos: "preprocessor" + "smote".
        En `fit_resample` SMOTE se ejecuta; en `transform` y `predict` SMOTE
        se bypasea correctamente (ese es precisamente el motivo del wrapper
        imblearn vs sklearn).
    """
    if categorical_features is None:
        categorical_features = ["segment"]
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", MinMaxScaler(), numeric_features),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical_features,
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )
    return Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("smote", SMOTE(random_state=SEED, k_neighbors=5)),
        ]
    )
