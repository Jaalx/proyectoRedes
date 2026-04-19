"""Parser markdown de docs/model_metrics.md (API-05).

Estrategia: parser ad-hoc con regex — NO dependencia a ``python-markdown``.
El archivo tiene un shape conocido y estable (generado por
``notebooks/04_evaluation.ipynb`` de 05-02):

- Header ``**Modelo ganador:** `{WINNER_TYPE}`` — el notebook sustituye el
  placeholder por el valor real al ejecutar.
- Tabla ``## Métricas globales (holdout 20%) — MODEL-EVAL-01`` con filas cuya
  segunda celda en adelante son los valores por modelo (RF / XGB / AE).

Algoritmo:

1. Si se encuentran valores numéricos en la fila de una métrica, se elige:
   - Para ``FPR`` → el MÍNIMO de la fila (ganador = menor FPR, paper §VI-E).
   - Para el resto (P/R/F1/Accuracy) → el MÁXIMO (ganador = mejor métrica).
2. Si solo hay placeholders ``{X_Y}`` en la fila, se retorna ``None`` para esa
   métrica.
3. Si el archivo no existe, se lanza ``FileNotFoundError`` con mensaje
   informativo — el endpoint ``/metrics`` lo traduce a HTTP 503.

Cached con ``@lru_cache(maxsize=1)`` para no releer en cada request. Se
invalida con ``parse_model_metrics.cache_clear()`` en tests.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional


# Regex: número float opcionalmente con signo, decimales, notación científica.
_PLACEHOLDER = re.compile(r"^\{[A-Z0-9_]+\}$")


def _try_float(token: str) -> Optional[float]:
    """Parsea un float; retorna None si el token es placeholder ``{X}``.

    Limpia backticks y asteriscos de markdown (``**FPR**`` / `` `0.02` ``)
    antes de intentar el parseo.
    """
    t = token.strip().strip("`").strip("*").strip()
    if not t or _PLACEHOLDER.match(t):
        return None
    try:
        return float(t)
    except ValueError:
        return None


def _extract_winner_type(text: str) -> Optional[str]:
    """Busca línea ``**Modelo ganador:** X`` o ``**Modelo ganador:** \\`X\\```.

    Retorna ``None`` si el valor aún está como placeholder ``{WINNER_TYPE}``.
    """
    m = re.search(r"\*\*Modelo ganador:\*\*\s*`?([^`\n]+?)`?\s*(?:\n|$)", text)
    if not m:
        return None
    val = m.group(1).strip().strip("`")
    if _PLACEHOLDER.match(val):
        return None
    return val


def _extract_winner_row_metrics(text: str) -> dict[str, Optional[float]]:
    """Extrae P/R/F1/Accuracy/FPR del ganador.

    El notebook popula cada fila con 3 columnas (RF / XGB / AE). Para elegir
    cuál es el ganador sin depender de la columna explícita, usamos una
    heurística consistente con el paper §VI-E:

    - Todas las métricas de performance (P, R, F1, Accuracy): el ganador tiene
      el MÁXIMO — tomamos ``max(valores_numéricos_de_la_fila)``.
    - FPR: el ganador tiene el MÍNIMO (menor tasa de falsos positivos) —
      tomamos ``min(valores_numéricos_de_la_fila)``.

    Si una fila solo tiene placeholders, retornamos ``None`` para esa métrica.
    """
    metric_rows: dict[str, Optional[float]] = {
        "precision": None,
        "recall": None,
        "f1": None,
        "accuracy": None,
        "fpr": None,
    }
    # Patterns tolerantes a variaciones: ``**FPR**``, ``F1 (macro)``, etc.
    row_patterns = {
        "precision": r"\|\s*\*?\*?Precision\*?\*?[^|]*\|([^\n]+)",
        "recall":    r"\|\s*\*?\*?Recall\*?\*?[^|]*\|([^\n]+)",
        "f1":        r"\|\s*\*?\*?F1\*?\*?[^|]*\|([^\n]+)",
        "accuracy":  r"\|\s*\*?\*?Accuracy\*?\*?[^|]*\|([^\n]+)",
        "fpr":       r"\|\s*\*?\*?FPR\*?\*?[^|]*\|([^\n]+)",
    }
    for key, pat in row_patterns.items():
        m = re.search(pat, text, flags=re.IGNORECASE)
        if not m:
            continue
        # La primera celda post-split es la que viene tras el primer `|`.
        # split("|") sobre "0.82 | 0.88 | 0.55 |" → ["0.82 ", " 0.88 ", " 0.55 ", ""].
        cells = [c.strip() for c in m.group(1).split("|") if c.strip()]
        floats = [_try_float(c) for c in cells]
        valid = [x for x in floats if x is not None]
        if not valid:
            continue
        metric_rows[key] = min(valid) if key == "fpr" else max(valid)
    return metric_rows


@lru_cache(maxsize=1)
def parse_model_metrics(path: Path) -> dict[str, Any]:
    """Parsea ``docs/model_metrics.md`` y retorna dict compatible con MetricsOut.

    Args:
        path: ruta a ``docs/model_metrics.md`` (resoluble vs cwd del servidor).

    Returns:
        dict con keys (``winner_type``, ``f1``, ``precision``, ``recall``,
        ``accuracy``, ``fpr``, ``source_path``). Los valores numéricos son
        ``float`` o ``None`` (placeholder sin poblar).

    Raises:
        FileNotFoundError: si el archivo no existe. El endpoint ``/metrics``
            lo traduce a HTTP 503 con mensaje informativo.

    Side effects:
        Cachea el resultado con ``lru_cache(maxsize=1)`` — la siguiente llamada
        retorna el mismo dict sin releer el archivo. Invalidable con
        ``parse_model_metrics.cache_clear()``.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"docs/model_metrics.md no encontrado en {path}. "
            "Correr notebooks/04_evaluation.ipynb (Phase 5) para generarlo."
        )
    text = path.read_text(encoding="utf-8")
    metrics = _extract_winner_row_metrics(text)
    return {
        "winner_type": _extract_winner_type(text),
        **metrics,
        "source_path": str(path),
    }


__all__ = ["parse_model_metrics"]
