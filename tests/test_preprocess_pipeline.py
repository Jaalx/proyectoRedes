"""Tests unitarios del pipeline de preparación (MODEL-PREP-01).

Contratos en RESEARCH §Pattern 1 (Pipeline Construction with ColumnTransformer)
y §Pipeline design de CONTEXT.md. El gate crítico Phase 3 es `isinstance(pipe,
imblearn.pipeline.Pipeline)` — NO `sklearn.pipeline.Pipeline` (pitfall #1 SMOTE
leakage).

Todos los tests construyen el pipeline en memoria sin datos reales; los
fixtures son listas de nombres de columnas y el pipeline se inspecciona por
sus atributos estructurales (steps, named_steps, transformers).
"""
from __future__ import annotations

import imblearn.over_sampling
import imblearn.pipeline
import pytest
import sklearn.compose
import sklearn.preprocessing

from ids.preprocess.pipeline import build_preprocess_pipeline


def test_build_preprocess_pipeline_returns_imblearn_pipeline() -> None:
    """El pipeline DEBE ser `imblearn.pipeline.Pipeline` (NO sklearn) — gate PITFALLS §1."""
    pipe = build_preprocess_pipeline(["a", "b"], ["segment"])
    assert isinstance(pipe, imblearn.pipeline.Pipeline)


def test_pipeline_step_order_is_preprocessor_then_smote() -> None:
    """Orden exacto de pasos [preprocessor, smote] — verificable en el notebook de Phase 3."""
    pipe = build_preprocess_pipeline(["a", "b"], ["segment"])
    assert len(pipe.steps) == 2
    assert pipe.steps[0][0] == "preprocessor"
    assert pipe.steps[1][0] == "smote"


def test_pipeline_preprocessor_is_column_transformer() -> None:
    """El primer paso debe ser ColumnTransformer con 2 transformers ('num', 'cat')."""
    pipe = build_preprocess_pipeline(["a", "b"], ["segment"])
    ct = pipe.named_steps["preprocessor"]
    assert isinstance(ct, sklearn.compose.ColumnTransformer)
    names = [t[0] for t in ct.transformers]
    assert "num" in names
    assert "cat" in names


def test_pipeline_smote_has_seed_42_and_k_5() -> None:
    """SMOTE debe fijar random_state=42 (SETUP-05) y k_neighbors=5 (defecto académico)."""
    pipe = build_preprocess_pipeline(["a", "b"], ["segment"])
    smote = pipe.named_steps["smote"]
    assert isinstance(smote, imblearn.over_sampling.SMOTE)
    assert smote.random_state == 42
    assert smote.k_neighbors == 5


def test_pipeline_onehotencoder_handles_unknown_ignore() -> None:
    """OneHotEncoder con handle_unknown='ignore' y sparse_output=False (pitfall #7)."""
    pipe = build_preprocess_pipeline(["a", "b"], ["segment"])
    ct = pipe.named_steps["preprocessor"]
    # El transformer 'cat' — (nombre, estimator, columnas)
    cat_transformer = [t for t in ct.transformers if t[0] == "cat"][0]
    ohe = cat_transformer[1]
    assert isinstance(ohe, sklearn.preprocessing.OneHotEncoder)
    assert ohe.handle_unknown == "ignore"
    assert ohe.sparse_output is False


def test_pipeline_num_transformer_is_minmax_scaler() -> None:
    """El transformer 'num' aplica MinMaxScaler sobre las columnas numéricas."""
    pipe = build_preprocess_pipeline(["a", "b"], ["segment"])
    ct = pipe.named_steps["preprocessor"]
    num_transformer = [t for t in ct.transformers if t[0] == "num"][0]
    scaler = num_transformer[1]
    assert isinstance(scaler, sklearn.preprocessing.MinMaxScaler)
    assert list(num_transformer[2]) == ["a", "b"]


def test_pipeline_default_categorical_is_segment() -> None:
    """Sin `categorical_features`, el pipeline asume ['segment'] (DATA-05)."""
    pipe = build_preprocess_pipeline(["a", "b"])  # sin categorical
    ct = pipe.named_steps["preprocessor"]
    cat_transformer = [t for t in ct.transformers if t[0] == "cat"][0]
    assert list(cat_transformer[2]) == ["segment"]
