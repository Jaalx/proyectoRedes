# Limitaciones conocidas del sistema — CRISP-DM Fase 5

**Última actualización:** 2026-04-19
**Fase:** 5 — Evaluación (DOC-02)
**Contexto:** este documento reconcilia las brechas entre el paper IEEE del
estudiante (ProyectoRedes, §VI y §IX) y el código efectivamente entregado. Su
propósito es **honestidad metodológica durante la sustentación** — el
evaluador no debe descubrir una brecha que no esté aquí documentada.

## Brechas identificadas (paper vs. código)

### 1. Ataques WLAN sin muestras de entrenamiento

El paper §VI-D describe detección de ataques 802.11 (desautenticación,
evil twin). **Estado actual:** los 3 modelos (RF, XGB, Autoencoder) se
entrenan exclusivamente con CICIDS2017 / LYCOS-IDS2017 (tráfico LAN
cableado). Las capturas propias del laboratorio UD
(`data/raw/captures/*.pcap`) se usan **solo** como test secundario
(evaluación cross-dataset, MODEL-EVAL-06) — no contribuyen a los pesos del
modelo.

**Reconciliación:** la contribución académica del trabajo está precisamente
en cuantificar la degradación que sufre un modelo entrenado con tráfico LAN
al enfrentarse a tráfico WLAN no visto. La sección "Cross-dataset Evaluation"
del notebook `notebooks/04_evaluation.ipynb` reporta esta degradación
honestamente vía `ids.evaluation.evaluate_cross_dataset`.

**Trabajo futuro (v2):** integración con datasets WLAN específicos (AWID) o
aumentación sintética — mapeado a `DATASET-01` en el ROADMAP.

### 2. LSTM mencionado en paper, no implementado

El paper §IX (Trabajo Futuro) propone LSTM para detección de patrones
temporales en secuencias de flujos. **Estado actual:** solo se entrenaron
RF, XGB y Autoencoder denso (Keras 4-capas). **Reconciliación:** el paper
marca LSTM explícitamente como "future work"; la entrega actual cubre los
tres algoritmos principales comprometidos en §VI-D. LSTM queda mapeado a
`ADV-01` en la v2 del ROADMAP.

### 3. Baseline 94.3% F1 como valor referencial, no reproducido exacto

El paper §VI-E cita un baseline de 94.3% F1 sobre CICIDS2017. **Estado
actual:** no es realista replicar este número exacto sin los mismos
hiperparámetros de ajuste del paper original ni el mismo subconjunto de días
del dataset. Las métricas del modelo ganador (versionadas en
`docs/model_metrics.md`) son reproducibles bit-a-bit desde este repo
(`SEED=42` centralizado en `ids.config.SEED`), pero **pueden diferir del
94.3%** reportado en el paper.

**Reconciliación:** el objetivo del entregable es demostrar metodología
CRISP-DM correcta + blindaje contra pitfalls documentados (SMOTE leakage,
bugs CICIDS2017 Engelen 2021) — no carrera de números. El paper §VI-E
enuncia el criterio "mayor F1 con menor FPR", que sí se cumple a través de
`ids.evaluation.select_winner`.

### 4. Notificaciones automáticas limitadas al dashboard

El paper §VI-F sugiere "sistema de notificaciones" cuando se dispara una
alerta. **Estado actual:** las alertas aparecen en el dashboard Streamlit
(Phase 7), coloreadas por nivel de riesgo (bajo/medio/alto/crítico) vía
`ids.risk.scorer`. No hay integración con email, SMS ni Telegram.
**Reconciliación:** el dashboard ES el canal de notificación durante la
demostración académica; el requisito `OPS-02` (notificación por email) está
explícitamente diferido a v2.

### 5. Métricas sobre capturas propias honestamente degradadas

**Estado actual:** cuando evaluamos el modelo ganador sobre las capturas
WLAN propias (evil twin, deauth 802.11), las métricas caen respecto al
holdout LAN (CICIDS2017). Esto se reporta en la sección "Cross-dataset
Evaluation" del notebook `04_evaluation.ipynb` y en
`docs/model_metrics.md`. **Reconciliación:** esta degradación es **esperada
y documentada** — la distribución WLAN es diferente a LAN, y el modelo no
vio ataques 802.11 durante el entrenamiento. El hecho de que el sistema
detecte cualquier anomalía WLAN (aunque con F1 inferior) ya demuestra
generalización parcial del modelo.

### 6. Features RSSI y management-frame ausentes

El paper §V (Arquitectura) menciona RSSI y análisis de management frames
(Beacon, Probe Request) como features WLAN-específicas potencialmente
útiles. **Estado actual:** NFStream 6.6.0 (nuestro extractor, ver
`ids.features.flow_extractor`) produce 80+ features de flujo alineadas con
CICIDS2017 (packet counts, IATs, flow bytes/s) pero **NO extrae RSSI ni
features de layer 2**. Scapy 2.7.0 está integrado solo para deauth/evil-twin
detection en `scripts/verify_capture.py`, no para feature extraction
productiva.

**Reconciliación:** añadir RSSI/management-frame features requeriría un
extractor paralelo a NFStream (complejidad fuera de scope académico). El
paper §IX lo enuncia como trabajo futuro.

### 7. Validación en producción como trabajo futuro

El paper §IX propone "validación sobre tráfico real de campus universitario
durante 30 días". **Estado actual:** el entregable académico se valida
sobre: (a) CICIDS2017 / LYCOS-IDS2017 (dataset público corregido), (b)
capturas propias puntuales del lab UD (evil twin + deauth controlados).
**Reconciliación:** validación en producción requiere deploy + consentimiento
IRB + operación sostenida — fuera del alcance de una entrega de semestre.
Queda mapeado a `OPS-03` en v2.

## Resumen de impacto

| Brecha | Severidad | Impacto en sustentación | Mitigación |
|--------|-----------|-------------------------|------------|
| WLAN sin entreno | Media | Métrica WLAN inferior a LAN | Cross-dataset eval + paper §IX cita |
| LSTM no implementado | Baja | Paper lo marca futuro | Referencia directa §IX |
| Baseline 94.3% | Baja | Números específicos pueden diferir | Reproducibilidad SEED=42 documentada |
| Notifs dashboard-only | Baja | El dashboard satisface paper §VI-F | `OPS-02` v2 |
| Degradación WLAN | Media | Métrica cross-dataset visible | Reportada honestamente en notebook |
| RSSI features ausentes | Media | Cobertura WLAN limitada a flow-level | Paper §IX cita, NFStream scope |
| Validación producción | Baja | Trabajo futuro canónico | `OPS-03` v2 |

## Brechas adicionales operativas

- **SHAP no aplica al Autoencoder:** `shap.TreeExplainer` funciona con RF y
  XGBoost (ambos árboles). El Autoencoder denso no tiene un explainer
  estándar; `shap.DeepExplainer` requiere wrappers TF/Keras custom fuera de
  alcance. Documentado como decisión metodológica en 05-CONTEXT.
- **Sin GridSearch / Bayesian optimization:** los hiperparámetros son
  defaults razonables (`n_estimators=100`, AE `epochs=20`,
  `batch_size=256`). Explícitamente diferido en 04-CONTEXT §deferred.
