"""Tests unitarios del split estratificado (MODEL-PREP-01).

Contrato en RESEARCH §Pattern 2 (Stratified Split). El split sucede ANTES de
cualquier resampling (pitfall #1). random_state=42 (SETUP-05) → reproducibilidad
bit-a-bit.

Los fixtures se construyen con pandas in-memory (80 BENIGN / 20 DoS en 100
filas) — no hay I/O y el dataset real CICIDS2017 no es necesario. Tolerancias
en proporciones usan conteos enteros exactos gracias a fracciones redondas.
"""
from __future__ import annotations

import pandas as pd

from ids.preprocess.splits import stratified_split


def _toy_df(n: int = 100) -> tuple[pd.DataFrame, pd.Series]:
    """Fixture: 80% BENIGN / 20% DoS con 3 features numéricas."""
    X = pd.DataFrame(
        {
            "a": list(range(n)),
            "b": list(range(n, 2 * n)),
            "c": [i % 5 for i in range(n)],
        }
    )
    y = pd.Series(["BENIGN"] * int(n * 0.8) + ["DoS"] * int(n * 0.2))
    return X, y


def test_stratified_split_test_size_is_correct() -> None:
    """100 filas, test_size=0.2 → 80/20 split exacto."""
    X, y = _toy_df(100)
    X_tr, X_te, y_tr, y_te = stratified_split(X, y, test_size=0.2, seed=42)
    assert len(X_te) == 20
    assert len(X_tr) == 80
    assert len(y_te) == 20
    assert len(y_tr) == 80


def test_stratified_split_preserves_class_proportions() -> None:
    """Proporción 80/20 de BENIGN/DoS se conserva en ambos splits (strat=y)."""
    X, y = _toy_df(100)
    _, _, y_tr, y_te = stratified_split(X, y, test_size=0.2, seed=42)
    # Train: 80 filas → 64 BENIGN + 16 DoS
    assert (y_tr == "BENIGN").sum() == 64
    assert (y_tr == "DoS").sum() == 16
    # Test: 20 filas → 16 BENIGN + 4 DoS
    assert (y_te == "BENIGN").sum() == 16
    assert (y_te == "DoS").sum() == 4


def test_stratified_split_is_reproducible_with_seed() -> None:
    """Dos invocaciones con mismo seed → outputs idénticos (SETUP-05)."""
    X, y = _toy_df(100)
    out1 = stratified_split(X, y, test_size=0.2, seed=42)
    out2 = stratified_split(X, y, test_size=0.2, seed=42)
    assert out1[0].equals(out2[0])
    assert out1[1].equals(out2[1])
    assert out1[2].equals(out2[2])
    assert out1[3].equals(out2[3])


def test_stratified_split_different_seeds_produce_different_splits() -> None:
    """seeds distintos → splits distintos (sanity check)."""
    X, y = _toy_df(100)
    _, X_te1, _, _ = stratified_split(X, y, test_size=0.2, seed=1)
    _, X_te2, _, _ = stratified_split(X, y, test_size=0.2, seed=42)
    assert not X_te1.equals(X_te2)


def test_stratified_split_default_seed_is_42() -> None:
    """Llamada sin seed usa default 42 (SETUP-05 centralizado en ids.config)."""
    X, y = _toy_df(100)
    out_default = stratified_split(X, y, test_size=0.2)
    out_explicit = stratified_split(X, y, test_size=0.2, seed=42)
    assert out_default[0].equals(out_explicit[0])
    assert out_default[1].equals(out_explicit[1])
