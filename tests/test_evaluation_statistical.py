"""RED tests for ids.evaluation.statistical (paired t-test).

Defensa estadística del ganador — t-test pareado sobre F1 de 5 folds.

Gated con @skip_if_no_sklearn porque usa scipy.stats.ttest_rel, que es
dependencia transitiva de sklearn 1.8 en el venv del proyecto.
"""
from __future__ import annotations

import pytest

from tests.conftest import skip_if_no_sklearn

# Importación que dispara ModuleNotFoundError en RED:
from ids.evaluation.statistical import compare_f1_paired_ttest


@skip_if_no_sklearn
def test_compare_f1_identical_vectors():
    """Vectores idénticos → t_stat ≈ 0, p_value ≈ 1.0 (no diferencia)."""
    f1_a = [0.90, 0.91, 0.92, 0.91, 0.90]
    t_stat, p_value = compare_f1_paired_ttest(f1_a, f1_a)
    assert t_stat == pytest.approx(0.0, abs=1e-10)
    assert p_value == pytest.approx(1.0, abs=1e-10)


@skip_if_no_sklearn
def test_compare_f1_significantly_different():
    """Diferencia grande entre vectores → p_value < 0.01."""
    f1_a = [0.90, 0.91, 0.92, 0.91, 0.90]
    f1_b = [0.70, 0.71, 0.72, 0.71, 0.70]
    t_stat, p_value = compare_f1_paired_ttest(f1_a, f1_b)
    assert p_value < 0.01
    assert t_stat > 0  # A > B por construcción


@skip_if_no_sklearn
def test_compare_f1_length_mismatch_raises():
    """Vectores de longitud distinta — fail loud."""
    with pytest.raises(ValueError):
        compare_f1_paired_ttest([0.9, 0.9], [0.9, 0.9, 0.9])


@skip_if_no_sklearn
def test_compare_f1_too_few_folds_raises():
    """Menos de 2 folds — paired t-test no tiene sentido."""
    with pytest.raises(ValueError):
        compare_f1_paired_ttest([0.9], [0.9])
