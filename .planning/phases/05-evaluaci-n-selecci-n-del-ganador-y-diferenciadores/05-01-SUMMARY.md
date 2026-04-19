---
phase: 05-evaluaci-n-selecci-n-del-ganador-y-diferenciadores
plan: 01
subsystem: evaluation

tags:
  - python
  - sklearn
  - scipy
  - metrics
  - fpr
  - confusion-matrix
  - winner-selection
  - paired-t-test
  - segment-eval
  - cross-dataset
  - tdd
  - pure-function

# Dependency graph
requires:
  - phase: 04-entrenamiento-y-selecci-n-de-modelos
    provides: "ModelBundle TypedDict (src/ids/models/bundle.py) con model.predict contract; permite a evaluate_cross_dataset aceptar bundles RF/XGB/AE"
  - phase: 03-preparaci-n-de-datos-y-extracci-n-de-features
    provides: "stratified_split (ids.preprocess.splits) para obtener holdout 20%; consumer del notebook 05-02 lo usará"
provides:
  - "src/ids/evaluation/__init__.py: API pública (7 helpers)"
  - "evaluate_classifier(y_true, y_pred) → dict {precision, recall, f1, accuracy, fpr}"
  - "compute_fpr(tn, fp) → float con edge case sin negatives → 0.0 (no NaN)"
  - "confusion_matrix_stats(y_true, y_pred) → dict {tn, fp, fn, tp} (binario) o {confusion_matrix: ndarray} (multiclass)"
  - "select_winner(models_metrics) → str con lex sort -F1 → FPR asc (paper §VI-E)"
  - "compare_f1_paired_ttest(a, b) → (t, p) via scipy.stats.ttest_rel con edge case vectores idénticos → (0.0, 1.0)"
  - "evaluate_by_segment(y_true, y_pred, segments) → pd.DataFrame index por segmento, cols [precision, recall, f1, fpr, n]"
  - "evaluate_cross_dataset(model, X, y, baseline) → dict {metrics, baseline, degradation}"
affects:
  - "Plan 05-02 (notebook 04_evaluation.ipynb consume las 7 APIs)"
  - "Plan 05-03 (script export_winner invoca select_winner + evaluate_classifier)"
  - "Phase 6 (fachada classify_flows puede reutilizar evaluate_classifier para testing endpoint /classify)"
  - "Phase 7 (dashboard Streamlit puede renderizar df evaluate_by_segment vía st.dataframe / plotly)"

# Tech tracking
tech-stack:
  added:
    - "scipy.stats.ttest_rel (lazy import; scipy viene transitive con sklearn 1.8)"
  patterns:
    - "Lazy imports de sklearn/scipy dentro de funciones (pattern heredado Phase 3 flow_extractor + Phase 4 bundle.load)"
    - "DataFrame como return type para segment_eval (integración directa plotly + Streamlit, no dict)"
    - "Edge cases documentados explícitamente: FPR sin negatives → 0.0; ttest_rel vectores idénticos → (0.0, 1.0)"
    - "select_winner fail-loud con ValueError sobre dict incompleto (consistente con Phase 3 load_pipeline 4-keys validation)"

key-files:
  created:
    - "src/ids/evaluation/__init__.py"
    - "src/ids/evaluation/metrics.py"
    - "src/ids/evaluation/winner.py"
    - "src/ids/evaluation/statistical.py"
    - "src/ids/evaluation/segment_eval.py"
    - "src/ids/evaluation/cross_dataset.py"
    - "tests/test_evaluation_metrics.py"
    - "tests/test_evaluation_winner.py"
    - "tests/test_evaluation_statistical.py"
    - "tests/test_evaluation_segment.py"
    - "tests/test_evaluation_cross_dataset.py"
  modified: []

key-decisions:
  - "FPR edge case sin negatives (FP+TN==0) → 0.0 explícito (no NaN) — output estable serializable a JSON sin custom encoder"
  - "select_winner lex sort: key=(-f1, fpr) → primer elemento = mayor F1 y, en empate, menor FPR (paper §VI-E textual 'mayor F1 con menor FPR')"
  - "Lazy imports de sklearn (metrics.py) y scipy (statistical.py) dentro de funciones — import ids.evaluation funciona sin deps; patrón Phase 3 flow_extractor heredado"
  - "compare_f1_paired_ttest maneja edge case vectores idénticos devolviendo (0.0, 1.0) explícito — scipy retorna NaN/NaN sobre var=0 (catastrophic cancellation), el notebook 05-02 podría interpretar p<0.05 como False sobre NaN silenciosamente"
  - "evaluate_by_segment retorna pd.DataFrame (no dict) — integración directa con st.dataframe (Phase 7) y plotly.express.bar (Phase 5 05-02); columnas fijas [precision, recall, f1, fpr, n]"
  - "segments con solo clase benigna manejado graceful vía zero_division=0 en sklearn — retorna 0.0 no NaN (consistente con decisión 1); warning de sklearn aceptado (no cambia el valor)"
  - "Tests importan `from tests.conftest import skip_if_no_sklearn` (patrón Phase 4 04-01, no `from conftest`)"
  - "confusion_matrix_stats retorna keys asimétricas: dict {tn,fp,fn,tp} (binario) vs dict {confusion_matrix: ndarray} (multiclass) — caller inspecciona 'confusion_matrix' in result para bifurcar; evita forzar macro-agregación no canónica"

patterns-established:
  - "Pattern 1: Lazy import de deps científicas (sklearn/scipy) dentro de funciones para permitir `import <submodule>` en dev host sin deps — verificado por `PYTHONPATH=src python -c 'from ids.evaluation import *'` en Python 3.14 sin sklearn"
  - "Pattern 2: Edge cases matemáticos documentados inline (no silenciados) — decisión del paper cristalizada en código + docstring + test"
  - "Pattern 3: TDD con commit RED (`--no-verify` por tests failing intencionalmente) → commit GREEN (tests pasan) — heredado Phase 4 04-01/02/03"
  - "Pattern 4: Validación fail-loud sobre estructura de dict de entrada (select_winner valida {'model_type','f1','fpr'} presentes) — consistente con Phase 3 load_pipeline bundle validation"

requirements-completed:
  - MODEL-EVAL-01
  - MODEL-EVAL-03
  - MODEL-EVAL-05
  - MODEL-EVAL-06

# Metrics
duration: 4min
completed: 2026-04-19
---

# Phase 5 Plan 01: ids.evaluation submódulo Summary

**7 helpers puros (FPR manual, winner lex sort, paired t-test, segment-eval DataFrame, cross-dataset degradation) que Phase 5 notebook + Phase 6 API consumirán; lazy-imports para `import ids.evaluation` sin deps, 20 tests en verde, 0 regresiones sobre 145 baseline.**

## Performance

- **Duration:** ~4 min
- **Started:** 2026-04-19T07:10:45Z
- **Completed:** 2026-04-19T07:14:51Z
- **Tasks:** 2 (RED + GREEN, TDD dual-commit)
- **Files created:** 11 (6 src + 5 test)

## Accomplishments
- Submódulo `src/ids/evaluation/` con 5 módulos puros + `__init__.py` de re-export (7 APIs públicas)
- FPR manual computado desde confusion matrix (`FP/(FP+TN)`) con edge case sin negatives → 0.0 — decisión paper codificada en `compute_fpr`
- Winner selection con orden lexicográfico `-F1 → FPR asc` resuelto en `select_winner` (paper §VI-E criterio textual "mayor F1 con menor FPR")
- Paired t-test via `scipy.stats.ttest_rel` robusto frente a vectores idénticos (edge case NaN fix)
- Evaluación segmentada (`evaluate_by_segment`) retorna `pd.DataFrame` con columnas `[precision, recall, f1, fpr, n]` — integración directa con plotly/Streamlit
- Cross-dataset evaluation reporta `degradation = baseline - wlan_metrics` key-by-key (MODEL-EVAL-06)
- 20 tests del plan en verde (3 metrics + 5 winner + 4 statistical + 4 segment + 3 cross_dataset) — fixtures sintéticos inline, zero dataset real
- Full regression: **156 passed + 9 skipped** (baseline 145 → +20 nuevos, 0 regresiones)

## Task Commits

Plan ejecutado con TDD (RED → GREEN):

1. **Task 1 (RED)** — `90dedb0` — `test(05-01): add failing tests for ids.evaluation helpers (MODEL-EVAL-01/03/05/06)` (5 test files, 321 líneas; 5 collection errors ModuleNotFoundError)
2. **Task 2 (GREEN)** — `92c0537` — `feat(05-01): implement ids.evaluation helpers (MODEL-EVAL-01/03/05/06)` (6 src files, 407 líneas; 20 tests pasan)

## Files Created/Modified

### Created
- `src/ids/evaluation/__init__.py` — Re-exporta 7 APIs públicas con `__all__` explícito
- `src/ids/evaluation/metrics.py` — `compute_fpr` + `evaluate_classifier` + `confusion_matrix_stats` (FPR manual + soporte binario/multiclass vía macro)
- `src/ids/evaluation/winner.py` — `select_winner` con lex sort; fail-loud sobre empty list o dict sin keys requeridas
- `src/ids/evaluation/statistical.py` — `compare_f1_paired_ttest` via scipy; edge case vectores idénticos → (0.0, 1.0)
- `src/ids/evaluation/segment_eval.py` — `evaluate_by_segment` retorna DataFrame agrupado por segmento
- `src/ids/evaluation/cross_dataset.py` — `evaluate_cross_dataset` con degradación key-by-key vs baseline
- `tests/test_evaluation_metrics.py` — 4 tests (compute_fpr puro + evaluate_classifier gated sklearn)
- `tests/test_evaluation_winner.py` — 5 tests (lex sort + tie-break + fail-loud)
- `tests/test_evaluation_statistical.py` — 4 tests (idénticos + significativo + length mismatch + too few folds)
- `tests/test_evaluation_segment.py` — 4 tests (2 segmentos + 1 solo + benign-only graceful + length mismatch)
- `tests/test_evaluation_cross_dataset.py` — 3 tests (keys + perfect preds + baseline passthrough)

## Decisions Made

- **FPR edge case → 0.0 no NaN:** `compute_fpr(0, 0) == 0.0` por decisión del paper + serializable a JSON sin custom encoder; `evaluate_classifier` preserva el contrato incluso con datasets degenerados.
- **Lex sort en `select_winner`:** `key=(-f1, fpr)` resuelve el criterio paper §VI-E sin necesidad de `weight` tunable; el primer elemento tras `sorted(...)` es el ganador.
- **Lazy imports sklearn/scipy:** `import ids.evaluation` funciona en dev host Python 3.14 sin sklearn; verificado con `python -c "from ids.evaluation import *"` en intérprete nativo (no venv). Pattern Phase 3 03-02 heredado.
- **Edge case ttest_rel idénticos → (0.0, 1.0):** scipy devuelve NaN/NaN sobre var=0 (catastrophic cancellation) lo cual podría silenciar un `p<0.05` en el notebook. Fix explícito: short-circuit con `all(x==y for x,y in zip(a,b))` retorna (0.0, 1.0) antes del ttest_rel — H0 "medias iguales" NO se rechaza, exactamente lo esperado.
- **DataFrame (no dict) en `evaluate_by_segment`:** permite `df.loc["LAN", "f1"]` en tests + `st.dataframe(df)` en dashboard + `plotly.express.bar(df.reset_index(), x='segment', y='f1')` en notebook; columnas fijas `[precision, recall, f1, fpr, n]` preservan orden reproducible.
- **`confusion_matrix_stats` asimétrico binario/multiclass:** devuelve `{tn,fp,fn,tp}` para cm 2x2; `{confusion_matrix: ndarray}` para multiclass — caller decide agregación (micro vs macro vs one-vs-rest). Evita forzar macro por default sin justificación semántica.
- **Tests usan `from tests.conftest import skip_if_no_sklearn`:** patrón Phase 4 04-01 heredado (no `from conftest import...` que pytest rechaza al cargar conftest.py como plugin).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `compare_f1_paired_ttest` sobre vectores idénticos devolvía NaN en vez del contrato (0.0, 1.0)**
- **Found during:** Task 2 (GREEN verificación con `pytest -v`)
- **Issue:** `scipy.stats.ttest_rel([0.9]*5, [0.9]*5).statistic` retorna `nan` (no 0.0) porque el denominador (std of differences) es 0 — catastrophic cancellation. El test RED `test_compare_f1_identical_vectors` asertaba `t_stat ≈ 0.0` / `p ≈ 1.0` (contrato del plan `<behavior>` Test 1 del statistical). Sin fix, 19/20 tests pasan en vez de 20/20, y el consumidor (notebook 05-02) podría interpretar `p < 0.05` como `False` sobre NaN silenciosamente — defecto académico crítico.
- **Fix:** Short-circuit en `src/ids/evaluation/statistical.py` antes de llamar `ttest_rel`: `if all(x == y for x, y in zip(a, b)): return 0.0, 1.0`. Matemáticamente correcto (H0 no se rechaza) + contrato del plan preservado + interpretación no ambigua. Documentado con comentario inline de 5 líneas explicando el razonamiento.
- **Files modified:** `src/ids/evaluation/statistical.py`
- **Verification:** `pytest tests/test_evaluation_statistical.py::test_compare_f1_identical_vectors -v` pasa post-fix (antes fallaba con `assert nan == 0.0 ± 1.0e-10`). Full plan suite 20/20 passed.
- **Committed in:** `92c0537` (GREEN commit — la implementación correcta nace con el fix incorporado; no hubo commit intermedio)

---

**Total deviations:** 1 auto-fixed (1 Rule 1 bug fix)
**Impact on plan:** Fix crítico para correctness matemática del contrato statistical; sin él, el output del plan sería matemáticamente correcto pero académicamente interpretable incorrectamente. No hay scope creep — el fix está estrictamente dentro del comportamiento documentado en `<behavior>` del plan ("idénticos, sin diferencia → t_stat≈0.0, p_value≈1.0").

## Issues Encountered

- Warning benigno de `scipy.stats` sobre "precision loss / catastrophic cancellation" en `test_compare_f1_significantly_different` (vectores diferenciados por 0.20 de forma constante → las diferencias son uniformes). No afecta el resultado (p < 0.01 verificado); warning proviene de scipy internal, no de nuestro código. Aceptado.
- Warning benigno de `sklearn.metrics._classification` sobre "A single label was found in y_true and y_pred" en `test_evaluate_by_segment_benign_only_segment_graceful`. Es exactamente el escenario testeado (segmento solo con clase 0); con `zero_division=0` sklearn retorna 0.0 no NaN, que es el comportamiento deseado. No afecta resultado. Aceptado.

## User Setup Required

None — no se requieren cambios en `requirements.txt` (scipy + sklearn + pandas ya pineados) ni configuración externa. Los helpers son importables desde cualquier venv que tenga el stack-lock (`requirements.txt` pin actual del proyecto).

## Next Phase Readiness

**Plan 05-02 desbloqueado.** El notebook `notebooks/04_evaluation.ipynb` puede empezar inmediatamente consumiendo:

```python
from ids.evaluation import (
    evaluate_classifier,      # para cada modelo sobre X_test
    compute_fpr,              # verificación manual aritmética
    confusion_matrix_stats,   # matrices 3×3
    select_winner,            # export winner.pkl
    compare_f1_paired_ttest,  # defensa estadística
    evaluate_by_segment,      # contribución LAN/WLAN
    evaluate_cross_dataset,   # degradation sobre capturas propias
)
```

**Plan 05-03 parcialmente desbloqueado:** `scripts/export_winner.py` puede invocar `select_winner` + `evaluate_classifier` directamente desde `ids.evaluation`; solo faltan los bundles entrenados de Phase 4 (ya existentes en `data/models/` tras 04-04).

**Phase 6 readiness:** `evaluate_classifier` puede reutilizarse como test helper para el endpoint `/classify` cuando Phase 6 empiece (pattern heredado: APIs puras testeables componen el stack).

## Self-Check: PASSED

Verified files created:
- FOUND: src/ids/evaluation/__init__.py
- FOUND: src/ids/evaluation/metrics.py
- FOUND: src/ids/evaluation/winner.py
- FOUND: src/ids/evaluation/statistical.py
- FOUND: src/ids/evaluation/segment_eval.py
- FOUND: src/ids/evaluation/cross_dataset.py
- FOUND: tests/test_evaluation_metrics.py
- FOUND: tests/test_evaluation_winner.py
- FOUND: tests/test_evaluation_statistical.py
- FOUND: tests/test_evaluation_segment.py
- FOUND: tests/test_evaluation_cross_dataset.py

Verified commits exist:
- FOUND: 90dedb0 (RED test commit)
- FOUND: 92c0537 (GREEN feat commit)

TDD Gate Compliance: PASSED (RED `test(05-01)` commit precedes GREEN `feat(05-01)` commit in git log).

---
*Phase: 05-evaluaci-n-selecci-n-del-ganador-y-diferenciadores*
*Completed: 2026-04-19*
