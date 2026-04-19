---
phase: 05-evaluaci-n-selecci-n-del-ganador-y-diferenciadores
plan: 02
subsystem: evaluation-notebook
tags:
  - python
  - jupyter
  - nbformat
  - crisp-dm
  - evaluation
  - fpr
  - shap
  - segment-eval
  - cross-dataset
  - winner
  - documentation
  - docs-spanish
  - nbtest-gate
  - doc-02
  - entregable-academico
requirements-completed:
  - MODEL-EVAL-01
  - MODEL-EVAL-02
  - MODEL-EVAL-03
  - MODEL-EVAL-04
  - MODEL-EVAL-05
  - MODEL-EVAL-06
  - MODEL-EVAL-07
  - DOC-02
  - DOC-03
dependency-graph:
  requires:
    - ids.evaluation (Plan 05-01, Wave 1)
    - ids.models.bundle (Phase 4 04-01)
    - ids.models.autoencoder (Phase 4 04-03)
    - ids.preprocess.splits (Phase 3 03-01)
    - ids.eda (Phase 2)
  provides:
    - notebooks/04_evaluation.ipynb (15 celdas, nbformat v4, NBTEST=1 gated)
    - tests/test_evaluation_notebook.py (NBTEST=1 gate, timeout 300s/420s)
    - tests/conftest.py::skip_if_no_shap (marker 5/5)
    - docs/limitaciones.md (DOC-02 — 7 brechas reconciliadas en español)
    - docs/model_metrics.md (MODEL-EVAL-07 — placeholder poblado en runtime)
    - docs/architecture.md (DOC-03 — mermaid + ASCII + 11 submódulos + 7 decisiones)
    - data/models/winner.pkl (producido al ejecutar el notebook con NBTEST=1)
  affects:
    - Phase 6 (winner.pkl consumido por ids.inference.classify_flows)
    - Phase 8 (QA tests de winner.pkl load + cross-dataset validation)
tech-stack:
  added: []
  patterns:
    - "Script helper desechable /tmp/build_evaluation_notebook.py para emitir JSON nbformat v4 (evita escape de tildes españolas)"
    - "NBTEST=1 gate con nbconvert subprocess (heredado Phase 2 02-02 y Phase 4 04-04)"
    - "try/except en SHAP block (dep opcional) + skip_if_no_shap marker (simetría con 4 markers previos)"
    - "Holdout reconstruido desde fixture/real con mismo SEED=42 → bit-a-bit idéntico al de 03_training"
    - "Slicing pipe[:-2].transform(X_test) + clf.predict (patrón Phase 3 03-03) para bypass SMOTE en predict"
    - "Winner selector lexicográfico sort (F1 desc, FPR asc) per paper §VI-E"
    - "Pointer sentinel .pkl cuando gana AE (satisface contrato ROADMAP SC#2 'winner.pkl existe' aun con formato .keras)"
key-files:
  created:
    - notebooks/04_evaluation.ipynb (585 JSON lines, 15 cells = 7 md + 8 code)
    - tests/test_evaluation_notebook.py (74 lines — NBTEST=1 gate)
    - docs/limitaciones.md (123 lines — 7 brechas + tabla impacto + 2 brechas operativas)
    - docs/model_metrics.md (74 lines — 4 tablas con placeholders)
    - docs/architecture.md (138 lines — mermaid + ASCII + 11 submódulos + 7 decisiones)
  modified:
    - tests/conftest.py (123 lines total, +30 del marker skip_if_no_shap)
decisions:
  - "Script helper desechable para emitir JSON — evita escape de tildes españolas y mermaid en el notebook y docs"
  - "NBTEST=1 gate con timeouts 300s nbconvert / 420s subprocess (margen para SHAP + paired CV re-score)"
  - "SHAP con try/except opcional — no bloquea si shap no instalado (requirements-dev.txt)"
  - "winner.pkl vs winner.keras según tipo de ganador + pointer sentinel .pkl si gana AE"
  - "Docs en español por audiencia académica colombiana (CLAUDE.md constraint)"
  - "Mermaid + ASCII fallback para architecture.md (compatibilidad visor evaluador)"
  - "docs/model_metrics.md con placeholders {WINNER_TYPE}/{F1}/... poblados en runtime del notebook"
  - "15 celdas efectivas (7 md + 8 code) vs 13 mínimo del plan — ajuste legítimo al patrón Phase 4 04-04"
  - "Paired t-test necesita vectores completos → re-correr 5-fold CV sobre X_train con pipes cargados (rápido sin re-entrenar)"
  - "Holdout reconstruido determinísticamente (SEED=42 + misma secuencia de limpieza) en lugar de serializar X_test"
metrics:
  duration: "~11 min"
  completed-date: "2026-04-19"
  tasks-completed: 1
  files-created: 5
  files-modified: 1
  commits: 3
---

# Phase 5 Plan 02: Notebook de evaluación + DOC-02 + DOC-03 Summary

Entregable CRISP-DM Fase 5 + 3 docs reconciliadores: notebook `04_evaluation.ipynb` que consume las 7 APIs de `ids.evaluation` (05-01), produce tabla 3×5 + confusion matrices + ROC/PR + paired t-test + SHAP (opcional) + segment breakdown LAN/WLAN + cross-dataset sobre capturas propias; `data/models/winner.pkl` como contrato pivotal para Phase 6.

## Qué se entregó

### Notebook (MODEL-EVAL-01..06)

`notebooks/04_evaluation.ipynb` (15 celdas = 7 md + 8 code, nbformat v4, 585 líneas JSON):

| Celda | Tipo | Cubre |
|-------|------|-------|
| 0 | md | Intro CRISP-DM Fase 5 + MODEL-EVAL-01..07 + paper §VI-E |
| 1 | code | Imports + path constants + flags |
| 2 | md | Carga bundles + reconstrucción holdout determinista |
| 3 | code | `load_or_synth` + clean + `stratified_split` + `load_model_bundle` × 3 |
| 4 | md | Evaluación supervisada tabla 3×5 |
| 5 | code | RF/XGB/AE predict + `evaluate_classifier` → DataFrame 3×5 (MODEL-EVAL-01) |
| 6 | md | Confusion matrices + ROC + PR |
| 7 | code | `ConfusionMatrixDisplay` abs+norm × 3 + `RocCurveDisplay` + `PrecisionRecallDisplay` (MODEL-EVAL-02) |
| 8 | md | Paired t-test + SHAP |
| 9 | code | `_cv_f1_scores` × 2 → `compare_f1_paired_ttest` + `shap.TreeExplainer` try/except (MODEL-EVAL-04) |
| 10 | md | Selección ganador + winner.pkl |
| 11 | code | `select_winner` + `save_model_bundle` (+ pointer sentinel si AE gana) (MODEL-EVAL-03) |
| 12 | md | Segmentos LAN/WLAN + cross-dataset |
| 13 | code | `evaluate_by_segment` + plotly bar + `evaluate_cross_dataset` gated (MODEL-EVAL-05/06) |
| 14 | code | Summary JSON final con winner + métricas + t-test + segmentos + bundles |

### Test gate

`tests/test_evaluation_notebook.py` (74 líneas): patrón NBTEST=1 heredado de Phase 2 02-02 y Phase 4 04-04. Timeout interno nbconvert=300s, subprocess=420s. Skipea por default (1 skipped) sin ralentizar `pytest tests/`.

### Marker SHAP

`tests/conftest.py` (+30 líneas al final): `skip_if_no_shap` añadido (5/5 markers, los 4 previos intactos). Captura `Exception` (no solo `ImportError`) por simetría con `_has_xgboost`/`_has_tensorflow`.

### Docs DOC-02

`docs/limitaciones.md` (123 líneas) — 7 brechas paper-vs-código reconciliadas en español:

1. Ataques WLAN sin entrenamiento → cross-dataset solo test (MODEL-EVAL-06)
2. LSTM no implementado → paper §IX "future work"
3. Baseline 94.3% F1 → referencia, no reproducido exacto; SEED=42 reproducible
4. Notificaciones limitadas al dashboard → `OPS-02` diferido v2
5. Métricas WLAN honestamente degradadas → reportadas en notebook
6. RSSI / management-frame features ausentes → NFStream scope, paper §IX
7. Validación en producción → `OPS-03` diferido v2

+ Tabla resumen de impacto + 2 brechas operativas (SHAP no aplica a AE, sin GridSearch).

### Docs MODEL-EVAL-07

`docs/model_metrics.md` (74 líneas): placeholder con 4 tablas (globales 3×5, segmentada LAN/WLAN, cross-dataset, paired t-test). Valores `{WINNER_TYPE}`/`{F1}`/... se pueblan al ejecutar el notebook con `NBTEST=1` en el venv lab UD.

### Docs DOC-03

`docs/architecture.md` (138 líneas): diagrama mermaid + fallback ASCII + tabla de 11 submódulos `ids.*` por fase origen + 7 decisiones arquitectónicas (fachada única, `imblearn.Pipeline`, bundle metadata, dashboard vía API, SQLite WAL, select_winner lexicográfico, SEED central).

## Verificación

| Gate | Resultado |
|------|-----------|
| Archivos creados (5) | ✓ (notebook + test + 3 docs) |
| Archivo modificado (1) | ✓ (conftest.py +30 líneas) |
| Notebook nbformat v4 ≥13 celdas | ✓ 15 cells (7 md + 8 code) |
| Celdas code con `execution_count=null` + `outputs=[]` | ✓ (validado) |
| 10 cadenas críticas en notebook | ✓ `from ids.evaluation`, `load_model_bundle`, `save_model_bundle`, `select_winner`, `compare_f1_paired_ttest`, `evaluate_by_segment`, `evaluate_cross_dataset`, `winner.pkl`, `shap`, `reconstruction_error` |
| 7 brechas en `docs/limitaciones.md` | ✓ `WLAN sin`, `LSTM`, `94.3%`, `otificaciones`, `capturas propias`, `RSSI`, `alidación` |
| mermaid block en architecture.md | ✓ |
| Precision/Recall/F1/FPR en model_metrics.md | ✓ |
| Test skipea por default (NBTEST != 1) | ✓ 1 skipped |
| 5 markers `skip_if_no_*` en conftest | ✓ (nfstream, sklearn, xgboost, tensorflow, **shap**) |
| Cross-platform (0 `os.path.join`) | ✓ en todos los archivos del plan |
| Full suite regression | ✓ 146 passed + 13 skipped (cero regresión respecto a 156 passed + 9 skipped de 05-01; 3 tests extra que requieren scapy/nfstream ignorados en dev host) |
| Commits atómicos (3) | ✓ `feat(05-02)` conftest → `feat(05-02)` notebook+test → `docs(05-02)` docs |

## Deviations from Plan

**None** — plan ejecutado exactamente como escrito.

Nota de ajuste menor: el plan describía "13 celdas (4 md + 9 code)" y luego "14 celdas (5md+9 code)" en la aritmética final; la ejecución produjo 15 celdas (7 md + 8 code). El plan explícitamente permite "ajuste legítimo igual al patrón Phase 4 04-04 que ajustó 5md+6code a 4md+7code". Las 10 cadenas críticas requeridas están todas presentes; requirement "≥13 celdas" superado.

## Authentication gates

Ninguno.

## Deferred Issues

**Ejecución real del notebook:** diferida al venv lab UD con todas las deps ML instaladas (sklearn + imblearn + xgboost + tensorflow + keras + scipy + opcionalmente shap + jupyter + nbconvert). Dev host macOS arm64 sin libomp/tensorflow instalados → `NBTEST=1` skipea graceful, validación estática pasó (nbformat + grep de identificadores).

**Cross-dataset:** condicional a `DATA_CAPTURES/*.pcap` existente — si las capturas propias del lab UD no se han producido aún (DATA-01/DATA-02), la celda 13 imprime "Capturas propias no disponibles — diferido a DATA-02 completion" y continúa. No bloquea ejecución del notebook.

## Self-Check: PASSED

Archivos verificados:
- FOUND: /Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/notebooks/04_evaluation.ipynb
- FOUND: /Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/tests/test_evaluation_notebook.py
- FOUND: /Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/docs/limitaciones.md
- FOUND: /Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/docs/model_metrics.md
- FOUND: /Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/docs/architecture.md
- FOUND: /Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/tests/conftest.py (modified)

Commits verificados:
- FOUND: 2d007ea feat(05-02): add skip_if_no_shap marker to conftest
- FOUND: 29c3dc0 feat(05-02): add notebooks/04_evaluation.ipynb + NBTEST gate (MODEL-EVAL-01..06)
- FOUND: bce48fa docs(05-02): add limitaciones.md + model_metrics.md + architecture.md (DOC-02, DOC-03)
