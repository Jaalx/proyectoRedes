# Métricas del modelo ganador — CRISP-DM Fase 5

**Última actualización:** este archivo se puebla al ejecutar
`notebooks/04_evaluation.ipynb` en el venv lab UD (requiere sklearn +
imblearn + xgboost + tensorflow/keras + scipy + opcionalmente shap
instalados según `requirements.txt`).

**Modelo ganador:** `{WINNER_TYPE}` (populado en runtime por el notebook)
**Criterio de selección:** mayor F1 macro con menor FPR (paper IEEE §VI-E),
implementado en `ids.evaluation.select_winner` como sort
`(F1 desc, FPR asc)`.
**Holdout:** 20% estratificado de CICIDS2017 / LYCOS-IDS2017,
`SEED=42` (reproducible).
**Train/Test split:** `ids.preprocess.stratified_split` — mismo SEED que
`03_training.ipynb` → holdout bit-a-bit idéntico.

## Métricas globales (holdout 20%) — MODEL-EVAL-01

| Métrica | Random Forest | XGBoost | Autoencoder |
|---------|--------------:|--------:|------------:|
| Precision (macro) | `{P_RF}` | `{P_XGB}` | `{P_AE}` |
| Recall (macro) | `{R_RF}` | `{R_XGB}` | `{R_AE}` |
| F1 (macro) | `{F1_RF}` | `{F1_XGB}` | `{F1_AE}` |
| Accuracy | `{A_RF}` | `{A_XGB}` | `{A_AE}` |
| **FPR** (macro, manual) | `{FPR_RF}` | `{FPR_XGB}` | `{FPR_AE}` |

**Nota FPR:** calculado como `FP / (FP + TN)` vía
`ids.evaluation.compute_fpr` — paper §VI-E exige reportarlo junto a F1.

## Métricas segmentadas (MODEL-EVAL-05)

Desglose del modelo **ganador** por segmento — contribución académica
diferencial del trabajo.

| Segmento | n | Precision | Recall | F1 | FPR |
|----------|---|-----------|--------|-----|-----|
| LAN | `{N_LAN}` | `{P_LAN}` | `{R_LAN}` | `{F1_LAN}` | `{FPR_LAN}` |
| WLAN | `{N_WLAN}` | `{P_WLAN}` | `{R_WLAN}` | `{F1_WLAN}` | `{FPR_WLAN}` |

## Evaluación cross-dataset (MODEL-EVAL-06)

Baseline: holdout LAN (CICIDS2017). Secondary: capturas propias WLAN del
lab UD (evil twin + deauth 802.11 controlados).

| Métrica | Baseline (LAN) | Cross (WLAN) | Degradación |
|---------|----------------|--------------|-------------|
| F1 | `{BASE_F1}` | `{WLAN_F1}` | `{DELTA_F1}` |
| FPR | `{BASE_FPR}` | `{WLAN_FPR}` | `{DELTA_FPR}` |

La degradación es **esperada y documentada** en
`docs/limitaciones.md` §1 y §5 (el modelo no vio tráfico WLAN durante el
entrenamiento).

## Prueba estadística (paired t-test sobre F1 por fold) — MODEL-EVAL-04

- Comparación: RF vs XGBoost (k=5 folds cada uno)
- Vectores F1 por fold (RF): `{RF_FOLD_F1}`
- Vectores F1 por fold (XGB): `{XGB_FOLD_F1}`
- Estadístico t: `{T_STAT}`
- p-value: `{P_VALUE}`
- Interpretación: `{INTERP}` (significativo si p < 0.05)

## Reproducibilidad

```bash
# En el venv lab UD con todas las deps instaladas:
NBTEST=1 pytest tests/test_training_notebook.py -v    # genera los 3 bundles
NBTEST=1 pytest tests/test_evaluation_notebook.py -v  # genera winner.pkl + puebla este archivo
```

**SEED:** 42 (centralizado en `ids.config.SEED`).
**Versiones pineadas:** ver `requirements.txt` (pandas 2.2.3, scikit-learn
1.8.0, xgboost 3.2.0, keras 3.14.0 + tensorflow 2.21.0, imbalanced-learn
0.14.1, shap 0.51.0 opcional).
