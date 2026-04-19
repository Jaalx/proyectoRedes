# Phase 5: Evaluación, Selección del Ganador y Diferenciadores - Context

**Gathered:** 2026-04-19
**Status:** Ready for planning
**Mode:** Auto-generated (autonomous chain)

<domain>
## Phase Boundary

CRISP-DM Fase 5 — evaluar los 3 modelos de Phase 4, seleccionar el ganador según "mayor F1 con menor FPR" (paper §VI-E), exportar `data/models/winner.pkl`, añadir los 3 diferenciadores de alto ROI:
1. **SHAP** (TreeExplainer) summary_plot + waterfall
2. **Desglose por `segment ∈ {LAN, WLAN}`** — la contribución académica diferencial
3. **Cross-dataset evaluation** sobre capturas propias

Entregar DOC-02 con `docs/limitaciones.md` (7 brechas paper-vs-código) + `docs/model_metrics.md` + `docs/architecture.md`.

**No entrega:** API (Phase 6), dashboard (Phase 7), deployment (Phase 8).
</domain>

<decisions>
## Implementation Decisions — Claude's Discretion

### Submódulo `src/ids/evaluation/`

```
src/ids/evaluation/
    __init__.py              # Re-exporta: evaluate_classifier, compute_fpr, confusion_matrix_stats, select_winner, compare_f1_paired_ttest
    metrics.py               # evaluate_classifier(y_true, y_pred) → dict con Precision/Recall/F1/Accuracy/FPR; compute_fpr = FP/(FP+TN)
    winner.py                # select_winner(models_metrics: list[dict]) → str (model_type del ganador); aplica criterio "mayor F1 y menor FPR"
    statistical.py           # compare_f1_paired_ttest(f1_folds_a, f1_folds_b) → (t_stat, p_value) usando scipy.stats.ttest_rel
    segment_eval.py          # evaluate_by_segment(y_true, y_pred, segments: array[Literal['LAN','WLAN']]) → DataFrame con F1 por segmento
    cross_dataset.py         # evaluate_cross_dataset(model, X_wlan, y_wlan) → dict con degradación documentada
```

### Winner selection logic

```python
def select_winner(models_metrics):
    # Criterio paper §VI-E: "mayor F1 con menor FPR"
    # Implementación: max(F1 - FPR_penalty) donde penalty = FPR * weight
    ranked = sorted(models_metrics, key=lambda m: (m["f1"], -m["fpr"]), reverse=True)
    return ranked[0]["model_type"]
```

### SHAP integration

- `shap.TreeExplainer` para RF y XGB (ambos árboles)
- Para AE (autoencoder): no aplica SHAP; se documenta en `docs/limitaciones.md` como limitación metodológica
- Summary plot + 1 waterfall plot por clase de ataque
- SHAP instalado opcionalmente (`shap>=0.48` ya en requirements-dev.txt por CLAUDE.md §DOC-02)

### Notebooks

- `notebooks/04_evaluation.ipynb` — 13+ cells:
  1. Intro CRISP-DM Fase 5
  2. Load 3 bundles via `load_model_bundle`
  3. Load holdout (20% via `ids.preprocess.stratified_split`)
  4. Evaluar cada modelo — tabla 3×5 (Precision, Recall, F1, Accuracy, FPR)
  5. Confusion matrices (absoluta + normalizada) + ROC + PR curves
  6. Paired t-test sobre F1 de los 5 folds
  7. Seleccionar ganador + serializar `data/models/winner.pkl`
  8. SHAP summary + waterfall
  9. Segment breakdown (LAN vs WLAN) — barra comparativa
  10. Cross-dataset evaluation sobre `data/raw/captures/*.pcap` (si existen)
  11. Resumen numérico final

### Documentos markdown (DOC-02)

- `docs/model_metrics.md` — tabla final con métricas del ganador + justificación
- `docs/architecture.md` — diagrama ASCII/mermaid del flujo upload → features → modelo → riesgo → SQLite → UI
- `docs/limitaciones.md` — 7 brechas paper-vs-código:
  1. WLAN entrenamiento limitado (evaluación cross-dataset solo test)
  2. LSTM mencionado no implementado
  3. 94.3% como baseline referenciado (no se alcanzará con dataset limitado)
  4. Notificaciones limitadas al dashboard (sin email/SMS)
  5. Métricas sobre capturas propias honestamente degradadas
  6. Features RSSI/management-frame ausentes (NFStream no los extrae)
  7. Validación en producción como trabajo futuro

### Runtime gates

- `@skip_if_no_dataset` — tests que requieren dataset descargado
- `@skip_if_no_shap` — tests que usan shap (opcional)
- Tests unitarios usan fixture sintético, corren siempre

### Cross-platform

Windows (lab UD) + Mac (dev): pathlib.Path, joblib cross-platform, SHAP funciona en ambos.
</decisions>

<canonical_refs>
- Paper IEEE §VI-E, Tabla VI (métricas esperadas)
- REQUIREMENTS.md (MODEL-EVAL-01..06, DOC-02)
- src/ids/models/* (Phase 4 bundle API)
- src/ids/preprocess/* (Phase 3 split)
- src/ids/features/* (Phase 3 extract + segment)
</canonical_refs>

<specifics>
- FPR calculado manualmente como `FP/(FP+TN)`, verificado contra sklearn confusion_matrix
- t-test paired sobre F1 de los 5 folds (no sobre predicciones individuales) — defensa estadística del ganador
- El winner.pkl es el bundle completo (incluye preprocessor + clasificador)
- Paper §VI-E: criterio textual "mayor F1 y menor FPR" — lexicographic sort con F1 primero
</specifics>

<deferred>
- Bayesian optimization / hyperparameter search → fuera de scope
- Multi-seed stability analysis (5 seeds) → dejar a Phase 8 como QA si hay tiempo
- Model distillation → fuera de scope
</deferred>

---

*Phase: 05-evaluaci-n-selecci-n-del-ganador-y-diferenciadores*
