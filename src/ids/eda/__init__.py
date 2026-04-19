"""Submódulo EDA (CRISP-DM Fase 2).

Helpers testeables consumidos por `notebooks/01_eda.ipynb` (Plan 02-02).
API pública re-exportada desde `loader` e `inspect` para permitir a los
notebooks importar con una sola línea:

    from ids.eda import load_or_synth, drop_leakage_features, normalize_labels

Contratos fuertes (tests en `tests/test_eda_loader.py` y
`tests/test_eda_inspect.py`):
- `load_or_synth(data_dir, n_rows, seed) -> (DataFrame, "real"|"synth")`
- `drop_leakage_features(df) -> df` (idempotente, sin mutación del input)
- `normalize_labels(series) -> series` (strip + upper)
- `inspect_issues(df) -> IssuesReport` (5 métricas cuantitativas)
"""
from ids.eda.inspect import (
    LEAKAGE_FEATURES,
    IssuesReport,
    drop_leakage_features,
    inspect_issues,
    normalize_labels,
)
from ids.eda.loader import load_or_synth

__all__ = [
    "LEAKAGE_FEATURES",
    "IssuesReport",
    "drop_leakage_features",
    "inspect_issues",
    "load_or_synth",
    "normalize_labels",
]
