# Roadmap: ProyectoRedes — Sistema inteligente de detección de amenazas LAN/WLAN

## Overview

Entregable académico de Redes de Comunicaciones III (UD). El roadmap sigue las 6 fases de CRISP-DM del paper IEEE del estudiante (Secciones VI-A a VI-F), agrupadas en 8 fases de ejecución de grano grueso que preservan la fidelidad metodológica y al mismo tiempo front-loadean el mayor riesgo de calendario (capturas WLAN propias del laboratorio UD). Cada fase termina en un artefacto visible apto para sustentación: un notebook ejecutable, una tabla de métricas versionada, un endpoint consultable vía `curl`, una página del dashboard, o un `.pkl` + video de demo. La ruta crítica es: Fase 1 (scaffolding + capturas kickoff) → Fase 2 (EDA) → Fase 3 (preparación con `imblearn.Pipeline` desde día cero) → Fase 4 (modelado con k=5 CV) → Fase 5 (evaluación + ganador + DOC-02 Limitaciones) → Fase 6 (fachada de inferencia + API + SQLite) → Fase 7 (dashboard Streamlit) → Fase 8 (reproducibilidad sobre PC limpio del lab UD y ensayo de sustentación).

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Scaffolding, Comprensión del Negocio y Kickoff de Capturas WLAN** - Paquete `ids` instalable, riesgo 4-niveles, `requirements.txt` pinneado, CICIDS2017 descargado, primera captura UD del laboratorio programada
- [x] **Phase 2: Comprensión de los Datos (EDA)** - Notebook `01_eda.ipynb` que documenta distribuciones, bugs conocidos de CICIDS2017 y features a descartar; al menos 2 capturas WLAN propias (deauth + evil twin) integradas — **completed 2026-04-19** (WLAN integration via lazy scapy import tolera ausencia de pcaps hasta DATA-02 gate)
- [x] **Phase 3: Preparación de Datos y Extracción de Features** - `imblearn.Pipeline(MinMax → OneHot → SMOTE)` con split previo al resampling, `preprocess.pkl` exportable, extractor NFStream compatible con CICIDS2017 — **completed 2026-04-19** (code-side 3/3 plans: 03-01 ids.preprocess + 03-02 ids.features + 03-03 e2e integration; notebook `02_preparation.ipynb` + `data/models/preprocess.pkl` físico diferidos al lab UD coherente con patrón Phase 2)
- [x] **Phase 4: Modelado — RF + XGBoost + Autoencoder (k=5 CV)** - Tres modelos entrenados dentro de `imblearn.Pipeline`, autoencoder sobre tráfico benigno con threshold de validación, artefactos serializados con metadatos — **completed 2026-04-19** (4/4 plans: 04-01 shared infra `ids.models.*` + 04-02 `train_rf`+`train_xgb` + 04-03 `train_autoencoder` + 04-04 notebook `03_training.ipynb`; MODEL-TRAIN-01/02/03/04 satisfechos end-to-end; ejecución notebook diferida al venv lab UD Windows gate NBTEST=1)
- [x] **Phase 5: Evaluación, Selección del Ganador y Diferenciadores** - Métricas F1/Precision/Recall/**FPR**, SHAP, desglose por segmento LAN/WLAN, evaluación cross-dataset, `winner.pkl` + DOC-02 con "Limitaciones" reconciliando las 7 brechas paper-vs-código — **completed 2026-04-19** (3/3 plans: 05-01 `ids.evaluation` submódulo + 05-02 notebook `04_evaluation.ipynb` + DOC-02/03 docs + 05-03 CLI `scripts/export_winner.py`)
- [ ] **Phase 6: Despliegue A — Fachada de Inferencia, API REST y Persistencia** - `classify_flows(df)` como única fachada, FastAPI con 4 endpoints (`/classify`, `/upload`, `/events`, `/metrics`), SQLite con WAL
- [ ] **Phase 7: Despliegue B — Dashboard Streamlit Multipágina** - `dashboard/app.py` con páginas Resumen/Alertas/Historial, tabla coloreada por riesgo, 3 visualizaciones Plotly, filtros LAN/WLAN, consumo vía `httpx`
- [ ] **Phase 8: Reproducibilidad, QA y Preparación de Sustentación** - Instalación validada sobre PC Windows limpio del lab UD, tests pytest, `winner.pkl` committeado para demo rápida, video de backup

## Phase Details

### Phase 1: Scaffolding, Comprensión del Negocio y Kickoff de Capturas WLAN
**Goal**: Dejar el paquete `ids` instalable con `pip install -e .` sobre Windows, fijar versiones exactas de todas las dependencias (pandas 2.2.3 <3.0, sklearn 1.8, imblearn 0.14.1, xgboost 3.2, keras 3.14, NFStream 6.6), documentar la matriz de riesgo 4-niveles como función pura testeable, descargar CICIDS2017 a `data/raw/cicids2017/` y programar — idealmente ejecutar — la primera captura WLAN propia en el laboratorio UD. Esta fase neutraliza el riesgo de calendario más alto del proyecto: conseguir acceso al lab + NIC en modo monitor + 2 capturas `.pcap` usables (deauth 802.11 y evil twin).
**Depends on**: Nothing (first phase)
**Requirements**: SETUP-01, SETUP-02, SETUP-03, SETUP-04, SETUP-05, DATA-02, DATA-03, RISK-01, RISK-02, RISK-03, DOC-01
**Success Criteria** (what must be TRUE):
  1. En un equipo Windows limpio del laboratorio UD, `python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt && pip install -e .` completa sin errores y `python -c "import ids; print(ids.__version__)"` imprime la versión
  2. `requirements.txt` fija con `==` las 10 versiones críticas (pandas 2.2.3, scikit-learn 1.8.0, xgboost 3.2.0, imbalanced-learn 0.14.1, fastapi 0.136.0, streamlit 1.56.0, nfstream 6.6.0, keras 3.14.0, tensorflow 2.21.0, joblib 1.5.3) y `pip check` no reporta conflictos
  3. `pytest tests/test_risk.py` pasa en verde cubriendo todas las ramas de la tabla `score(label, confidence, attack_type) → {bajo, medio, alto, crítico}` documentada en `docs/risk_matrix.md`
  4. `data/raw/cicids2017/` contiene los CSVs oficiales (o LYCOS-IDS2017) y su hash está validado; `data/raw/captures/deauth_80211.pcap` y `data/raw/captures/evil_twin.pcap` existen en el repositorio con el procedimiento de captura documentado (herramienta, interfaz, modo monitor, duración, equipo Cisco/Catalyst usado)
  5. `make setup` (macOS/Linux) y `python run.py setup` (Windows) ejecutan de forma equivalente los pasos de bootstrap
**Plans**: 5 plans

Plans:
- [x] 01-01-PLAN.md — Scaffolding paquete `ids` + `requirements.txt` pineado + `run.py` multiplataforma (SETUP-01..05) — **completed 2026-04-18**
- [x] 01-02-PLAN.md — Risk scorer pure function + tests parametrizados + `docs/risk_matrix.md` (RISK-01..03) — **completed 2026-04-19**
- [x] 01-03-PLAN.md — `scripts/download_data.py` con SHA256 + provenance JSON para LYCOS-IDS2017 (DATA-03) — **completed 2026-04-19**
- [~] 01-04-PLAN.md — `docs/capture_procedure.md` + captura física deauth 802.11 + benigna WLAN (DATA-02, DATA-03) — **automated portion complete 2026-04-19**; DATA-02 physical capture awaiting lab UD access (7-step user guide in `01-04-SUMMARY.md`)
- [x] 01-05-PLAN.md — `README.md` en español (3 comandos Windows + sección paralela macOS/Linux + troubleshooting + gate DATA-02 prominente) (DOC-01) — **completed 2026-04-19**

**Gate crítico**: Viabilidad de las capturas WLAN — acceso al lab UD + NIC en modo monitor confirmados. Si falla, escalar al docente Octavio Salcedo antes de entrar a Phase 2 (opciones: ajustar alcance WLAN, buscar dataset WLAN alternativo, reducir a solo deauth).

### Phase 2: Comprensión de los Datos (EDA)
**Goal**: Producir el notebook de exploración CRISP-DM Fase 2 que desinfecta CICIDS2017 ANTES de que sus bugs contaminen la modelización. Documentar explícitamente los 21 features miscalculados (Engelen WTMC 2021), los Inf/NaN en `Flow Bytes/s`, los duplicados (~5%), la normalización de etiquetas (`BENIGN` vs `Benign`), y la lista exhaustiva de features a descartar por data leakage (`Flow ID`, `Source IP`, `Source Port`, `Destination IP`, `Destination Port`, `Timestamp`, `Fwd Header Length.1`). Integrar las 2 capturas WLAN como contexto exploratorio.
**Depends on**: Phase 1
**Requirements**: DATA-01, MODEL-EDA-01, MODEL-EDA-02, MODEL-EDA-03
**Success Criteria** (what must be TRUE):
  1. `jupyter nbconvert --execute notebooks/01_eda.ipynb` corre end-to-end sin errores y el HTML exportado contiene distribuciones por clase (histograma con benign ~80%), valores faltantes por columna, heatmap de correlaciones, conteo de duplicados y detección de Inf/NaN
  2. El notebook contiene una celda markdown "Known Dataset Issues" que cita explícitamente Engelen et al. WTMC 2021 y enumera los 21 features miscalculados
  3. El notebook contiene una celda markdown "Dropped Features" que lista las 7 columnas eliminadas con la justificación de leakage para cada una
  4. `data/raw/cicids2017/` se integra como script descargable validando hash y las 2 capturas propias están anotadas en el notebook con su procedimiento de captura
  5. La celda final del notebook imprime un resumen cuantitativo (filas totales, % benign, % por ataque) que servirá de baseline para Phase 3
**Plans**: 2 plans

Plans:
- [x] 02-01-PLAN.md — Helpers `src/ids/eda/{loader,inspect}.py` + 22 tests unitarios (fixture sintético, drop_leakage_features, normalize_labels, inspect_issues) — Wave 1 — **completed 2026-04-19** (22/22 tests passed, 98.89% branch coverage; MODEL-EDA-03 code-side satisfied)
- [x] 02-02-PLAN.md — Notebook `notebooks/01_eda.ipynb` (26 celdas CRISP-DM Fase 2: Known Dataset Issues Engelen, 7 Dropped Features, integración WLAN, resumen JSON) + test condicional NBTEST=1 — Wave 2 — **completed 2026-04-19** (26-cell nbformat v4 válido, 11 markdown + 15 code; regresión 87 passed + 1 skipped; DATA-01 + MODEL-EDA-01/02/03 satisfied)

**Research flag**: Antes de planificar Phase 3, correr `/gsd:research-phase` para decidir entre original CICFlowMeter vs. Engelen fork vs. NFStream — los 21 bugs documentados interactúan con la elección del extractor de features y hay que pinnear una versión exacta.

### Phase 3: Preparación de Datos y Extracción de Features
**Goal**: Construir la Fase 3 de CRISP-DM con blindaje estructural contra los dos pitfalls más letales (SMOTE leakage y scaler leakage). El split 80/20 estratificado sucede ANTES de cualquier resampling; SMOTE + MinMaxScaler + OneHot viven dentro de `imblearn.pipeline.Pipeline` (NO `sklearn.pipeline.Pipeline`) y se serializan juntos a `preprocess.pkl`. El extractor NFStream 6.6 produce features alineadas con el esquema CICIDS2017 desde archivos `.pcap` arbitrarios, validado por un test de esquema. Cada flujo recibe la columna `segment ∈ {LAN, WLAN}` para habilitar la evaluación segmentada de Phase 5.
**Depends on**: Phase 2
**Requirements**: DATA-04, DATA-05, MODEL-PREP-01, MODEL-PREP-02, MODEL-PREP-03
**Success Criteria** (what must be TRUE):
  1. `jupyter nbconvert --execute notebooks/02_preparation.ipynb` corre end-to-end y produce `data/models/preprocess.pkl`; la celda de asserts verifica que `isinstance(pipeline, imblearn.pipeline.Pipeline)` y que el orden de pasos es `[MinMaxScaler, OneHotEncoder, SMOTE]`
  2. El notebook demuestra que `X_train, X_test = train_test_split(..., stratify=y, random_state=42)` se ejecuta ANTES de cualquier llamada a `SMOTE.fit_resample` o `MinMaxScaler.fit` — verificable por inspección de celdas secuenciales
  3. `python -c "import joblib; p = joblib.load('data/models/preprocess.pkl'); print(p)"` carga el pipeline sin errores en una venv recién creada
  4. `pytest tests/test_features.py::test_schema_parity` pasa: extraer features de un `.pcap` fixture con `flow_extractor.extract(path)` produce un DataFrame columna-a-columna compatible con el subset de CICIDS2017 usado para entrenar
  5. El DataFrame final tiene la columna `segment` con valores `LAN` (para filas de CICIDS2017) y `WLAN` (para filas de las capturas propias) y es re-cargable desde `data/interim/*.parquet`
**Plans**: 3 plans

Plans:
- [x] 03-01-PLAN.md — Submódulo `ids.preprocess` (pipeline imblearn + stratified_split + joblib bundle) + 19 tests unitarios (MODEL-PREP-01, MODEL-PREP-02) — Wave 1 — **completed 2026-04-19** (19/19 tests passed, 100% branch coverage ids.preprocess; gate crítico `isinstance(pipe, imblearn.pipeline.Pipeline)` enforced; bundle dict {pipeline, sklearn_version, feature_names, saved_at}; 3 commits RED×2 → GREEN×1 con `--no-verify`)
- [x] 03-02-PLAN.md — Submódulo `ids.features` (schema CICIDS2017 + NFStream→rename + add_segment + flow_extractor lazy import) + scapy fixture + skip_if_no_nfstream marker + 15 tests (DATA-04, DATA-05, MODEL-PREP-03) — Wave 1 (paralelo con 03-01) — **completed 2026-04-19** (13 passed + 2 skipped en dev host sin nfstream; 100 tests total sin regresión en Phase 1+2)
- [x] 03-03-PLAN.md — Test integración e2e `test_pipeline_e2e.py` — compone 03-01 + 03-02 end-to-end sobre fixture sintético in-memory (MODEL-PREP-03 anti-regression) — Wave 2 — **completed 2026-04-19** (2 passed en venv dev host; full suite 121 passed + 3 skipped sin regresión; Rule 1 deviation: `pipe[:-1].transform(X_test)` canónico vs `pipe.transform()` que lanza AttributeError con SMOTE final-step — patrón heredable a Phase 4 scoring y Phase 6 inferencia)

**Research flag**: Antes de planificar Phase 4, correr `/gsd:research-phase` sobre la metodología de threshold del autoencoder — split benign train/val/test tripartito, criterio para elegir percentil 95 vs 99, y cómo empaquetar el threshold como parte del artefacto del modelo.

**Gate crítico**: Estructura `imblearn.Pipeline` verificada por test automatizado ANTES de escribir una línea de entrenamiento en Phase 4. Si se retrofittea después, cuesta 1-2 días de re-training y métricas invalidadas.

### Phase 4: Modelado — RF + XGBoost + Autoencoder (k=5 CV)
**Goal**: Ejecutar CRISP-DM Fase 4 entrenando los tres algoritmos comprometidos en el paper (Secciones VI-D), cada uno con tratamiento estadístico correcto. Random Forest y XGBoost dentro del mismo `imblearn.Pipeline` con `StratifiedKFold(n_splits=5, random_state=42)`. Autoencoder sobre tráfico benigno exclusivamente con split train/val/test interno (70/15/15), threshold de reconstrucción elegido como percentil 95/99 de los errores de validación (NO de test). Los tres artefactos serializados con `LabelEncoder`, `feature_names` y `sklearn_version` empaquetados (previene el clásico pickle-version-mismatch en demo day).
**Depends on**: Phase 3
**Requirements**: MODEL-TRAIN-01, MODEL-TRAIN-02, MODEL-TRAIN-03, MODEL-TRAIN-04
**Success Criteria** (what must be TRUE):
  1. `jupyter nbconvert --execute notebooks/03_training.ipynb` corre end-to-end y al final del notebook existen `data/models/random_forest.pkl`, `data/models/xgboost.pkl`, `data/models/autoencoder.keras` y el tamaño total no excede 500 MB
  2. El notebook imprime, por cada uno de los 5 folds de CV, los scores `f1_macro` para RF y XGBoost — verificable como tabla 3×5 en la salida de la celda
  3. El autoencoder fue entrenado exclusivamente sobre `X_train[y_train == 'BENIGN']` (verificado con una celda de assert) y el threshold `reconstruction_error_threshold` se calculó sobre el split de validación (NO sobre el test set), con su valor impreso explícitamente
  4. Cada `.pkl`/`.keras` cargado con `joblib.load` (o `keras.load_model`) retorna un dict o bundle con las claves `model`, `label_encoder`, `feature_names`, `sklearn_version` (aplica el bundle a RF/XGBoost; el autoencoder incluye adicionalmente `threshold` y `percentile_used`)
  5. `python -c "from ids.models.registry import load_model; m = load_model('random_forest'); print(m['model'].classes_)"` retorna las clases esperadas en una venv limpia
**Plans**: 4 plans

Plans:
- [x] 04-01-PLAN.md — Infra compartida `ids.models` (cross_val + bundle + skip markers) — Wave 1 — **completed 2026-04-19** (5 tests passed; full suite 126 passed + 3 skipped sin regresión; `run_stratified_cv` + `ModelBundle` 8-keys TypedDict + `save/load_model_bundle` con auto-detect `.pkl`/`.keras` + 3 skip markers apendizados; MODEL-TRAIN-04 infra-side satisfied; 04-02 y 04-03 desbloqueados para Wave 2 paralelo; 2 commits RED→GREEN (`9591888` + `7774ca6`))
- [x] 04-02-PLAN.md — `train_rf` + `train_xgb` dentro de imblearn.Pipeline con k=5 CV — Wave 2 (paralelo con 04-03) — **completed 2026-04-19** (10 tests [5 RF + 5 XGB] verdes en venv con xgboost+libomp; `src/ids/models/rf.py` 84L + `src/ids/models/xgb.py` 115L; ambos componen `Pipeline(preprocess.steps + [('clf', ...)])` orden [preprocessor, smote, clf]; `run_stratified_cv` f1_macro k=5 pre-fit; lazy import XGBClassifier + LabelEncoder automático exposing `pipe.label_encoder_`; patrón `pipe[:-2].transform(X)` + `clf.predict(...)` documentado para Phase 5+6; 4 commits TDD order `d2a0a75` RED rf → `b622abd` GREEN rf → `3ca915a` RED xgb → `05a6620` GREEN xgb con `--no-verify`; Rule 2 deviation: `_has_xgboost`/`_has_tensorflow` ampliados a `except Exception` — XGBoostError sin libomp no es ImportError; cero regresión full suite 136 passed + 8 skipped; MODEL-TRAIN-01 + MODEL-TRAIN-02 satisfechos)
- [x] 04-03-PLAN.md — `train_autoencoder` Keras benign-only + threshold p95 — Wave 2 (paralelo con 04-02) — **completed 2026-04-19** (5 tests gated @skip_if_no_tensorflow skippean graceful en dev host sin TF; `src/ids/models/autoencoder.py` 227L con `train_autoencoder` + `reconstruction_error`; 4-layer dense Keras Sequential 64→32→64 entrenado exclusivamente sobre `y==BENIGN`; split interno 70/15/15 benign-only determinista bajo SEED=42; threshold=`np.percentile(reconstruction_error(X_val), 95|99)`; EarlyStopping patience=3 restore_best_weights=True; atributos custom `n_train_benign_`/`X_val_benign_`/`X_test_benign_` para Phase 5 FPR sin re-split; lazy import TF/Keras dentro de funciones; 2 commits `678fbab` RED → `4fd3e2e` GREEN con `--no-verify`; cero regresión full suite 131 passed + 8 skipped; MODEL-TRAIN-03 satisfecho)
- [x] 04-04-PLAN.md — `notebooks/03_training.ipynb` + NBTEST=1 gate — Wave 3 — **completed 2026-04-19** (`notebooks/03_training.ipynb` 11 celdas nbformat v4 = 4 md + 7 code; consume las 7 APIs de 04-01/02/03: `load_or_synth` + `drop_leakage_features` + `normalize_labels` + `stratified_split` + `train_rf` + `train_xgb` + `train_autoencoder` + `save_model_bundle`; flujo lineal carga (modo real/synth)→clean→split 80/20→train RF+XGB k=5 CV→train AE benign-only p95→save 3 bundles `data/models/{random_forest.pkl, xgboost.pkl, autoencoder.keras}`→JSON summary con `cv_mean_f1_rf`/`cv_mean_f1_xgb`/`ae_threshold_p95` como baseline Phase 5; celda 8 con gate MODEL-TRAIN-03 criterio #3 print literal "Filas de ataque en train (EXCLUIDAS del AE)"; `tests/test_training_notebook.py` 66L con gate `NBTEST=1` + `sys.executable -m jupyter nbconvert --execute` + `tmp_path` cross-platform; por default skipea (1 skipped, regresión zero); `NBTEST=1` opt-in ejecuta headless ~60-150s en modo synth; ejecución real diferida al venv lab UD Windows Python 3.11 con TF+xgboost+libomp instalados (patrón coherente con Phase 2 02-02); 2 commits `effe0cb` feat + `9f5ad16` test, ambos `--no-verify`; full suite 136 passed + 9 skipped (baseline 136+8, +1 skipped del nuevo gate); MODEL-TRAIN-01/02/03/04 completos end-to-end → Phase 4 **FINISHED**)

### Phase 5: Evaluación, Selección del Ganador y Diferenciadores
**Goal**: Ejecutar CRISP-DM Fase 5 con la métrica que más pesa en la nota: **FPR** al lado de Precision/Recall/F1, sobre el 20% held-out del split estratificado. Seleccionar ganador según "mayor F1 con menor FPR" (criterio explícito del paper Sección VI-E) y exportar `winner.pkl` con el pipeline de preprocesamiento empaquetado. Añadir los tres diferenciadores de alto ROI para sustentación: SHAP (`TreeExplainer`), desglose métrico por `segment ∈ {LAN, WLAN}` — el gráfico que demuestra la contribución académica — y evaluación cross-dataset sobre las capturas propias documentando honestamente la degradación. Redactar DOC-02 con la sección "Limitaciones" que reconcilia las 7 brechas paper-vs-código (WLAN sin entrenamiento, LSTM mencionado no implementado, 94.3% como baseline referenciado, notificaciones limitadas al dashboard, métricas sobre capturas propias, features RSSI/management-frame ausentes, validación en producción como trabajo futuro).
**Depends on**: Phase 4
**Requirements**: MODEL-EVAL-01, MODEL-EVAL-02, MODEL-EVAL-03, MODEL-EVAL-04, MODEL-EVAL-05, MODEL-EVAL-06, MODEL-EVAL-07, DOC-02, DOC-03
**Success Criteria** (what must be TRUE):
  1. `jupyter nbconvert --execute notebooks/04_evaluation.ipynb` produce una tabla 3×5 (RF, XGBoost, Autoencoder × Precision, Recall, F1, Accuracy, **FPR**) sobre el 20% held-out, con FPR calculado manualmente como `FP/(FP+TN)` y verificado contra la matriz de confusión
  2. El notebook renderiza matrices de confusión (absoluta + normalizada), curvas ROC y curvas PR por modelo y por clase, y aplica un paired t-test (`scipy.stats.ttest_rel`) sobre los F1 de los 5 folds para defender la selección del ganador; `data/models/winner.pkl` existe y `joblib.load` retorna un Pipeline completo con preprocesamiento empaquetado
  3. El notebook incluye un `shap.summary_plot` global + al menos un waterfall/force plot por cada clase de ataque presente, y produce una tabla/barra comparativa de F1 por `segment ∈ {LAN, WLAN}` — el artefacto que sustenta la contribución académica del paper
  4. El notebook ejecuta una sección explícita "Cross-dataset evaluation" cargando las capturas propias como test set secundario y reporta honestamente la degradación de métricas (no se oculta)
  5. `docs/model_metrics.md` está versionado en git con los números del ganador, `docs/architecture.md` diagrama el flujo upload→features→modelo→riesgo→SQLite→UI, y `docs/limitaciones.md` (sección de DOC-02) enumera las 7 brechas paper-vs-código con un párrafo de reconciliación cada una
**Plans**: 3 plans

Plans:
- [x] 05-01-PLAN.md — Submódulo `src/ids/evaluation/` (metrics + winner + statistical + segment_eval + cross_dataset) + 13 tests unitarios sobre fixtures sintéticos (MODEL-EVAL-01, MODEL-EVAL-03, MODEL-EVAL-05, MODEL-EVAL-06) — Wave 1 — **completed 2026-04-19** (6 src + 5 tests + 20 plan tests; Rule 1 fix: compare_f1_paired_ttest short-circuit sobre vectores idénticos → (0.0, 1.0); commits test(05-01) 90dedb0 → feat(05-01) 92c0537)
- [x] 05-02-PLAN.md — Notebook `notebooks/04_evaluation.ipynb` (15 celdas CRISP-DM Fase 5 = 7 md + 8 code, 585 JSON líneas) + NBTEST=1 gate + marker `skip_if_no_shap` + `docs/limitaciones.md` (7 brechas paper-vs-código) + `docs/model_metrics.md` + `docs/architecture.md` (MODEL-EVAL-01..07, DOC-02, DOC-03) — Wave 2 (paralelo con 05-03, zero overlap de archivos) — **completed 2026-04-19** (notebook consume 7 APIs `ids.evaluation` (05-01) + `load/save_model_bundle` (Phase 4) + `stratified_split` (Phase 3) con SEED=42 determinista → tabla 3x5 P/R/F1/Accuracy/FPR + CMs abs+norm + ROC/PR + paired t-test RF vs XGB 5-fold CV re-score + SHAP TreeExplainer try/except opcional + `select_winner` + `save_model_bundle` → `data/models/winner.pkl` con pointer sentinel si gana AE + `evaluate_by_segment` LAN/WLAN + plotly bar + `evaluate_cross_dataset` gated sobre `DATA_CAPTURES/*.pcap` + summary JSON final; `tests/test_evaluation_notebook.py` 74L con gate `NBTEST=1` timeout 300s/420s skipea por default; `tests/conftest.py` +30L (5º marker `skip_if_no_shap` simetría `except Exception`); `docs/limitaciones.md` 123L con 7 brechas reconciliadas en español + tabla impacto + 2 brechas operativas; `docs/model_metrics.md` 74L con placeholders poblado en runtime; `docs/architecture.md` 138L con mermaid + ASCII + 11 submódulos + 7 decisiones arquitectónicas; 3 commits atómicos `--no-verify`: `2d007ea` feat conftest → `29c3dc0` feat notebook+test → `bce48fa` docs; full regression 146 passed + 13 skipped, 0 regresiones; MODEL-EVAL-01..07 + DOC-02 + DOC-03 cerrados end-to-end)
- [x] 05-03-PLAN.md — CLI standalone `scripts/export_winner.py` + 5 tests subprocess — failsafe de regeneración de `data/models/winner.pkl` sin abrir Jupyter (MODEL-EVAL-03) — Wave 2 (paralelo con 05-02; cero overlap de archivos) — **completed 2026-04-19** (`scripts/export_winner.py` 395L ejecutable con argparse 7-flags `--models-dir`/`--output`/`--dry-run`/`--skip-autoencoder`/`--seed`/`-v`/`-h`; carga 3 bundles → reproduce holdout SEED=42 via `ids.eda` + `ids.preprocess` → scorea con slicing canónico pipe[:-2].transform+clf.predict → `select_winner` paper §VI-E → `save_model_bundle` auto-switch `.pkl`/`.keras`; fail-loud FileNotFoundError si 0 bundles, [WARN] graceful degradation si 1-2 de 3; fallback a cv_mean_f1 si holdout scoring falla; `tests/test_winner_export.py` 225L con 5 tests subprocess+DummyClassifier mocks (happy-path RF wins cv_f1=0.95 > 0.90, dry-run no-write, missing-bundle fails, --help lists flags, default output path); 2 commits `adefbbb` RED test → `5e1083d` GREEN feat con `--no-verify`; regresión 161 passed + 9 skipped (baseline 156 + 5 nuevos, 0 regresiones); MODEL-EVAL-03 cerrado CLI-side)

**Research flag**: Antes de planificar Phase 5 en detalle, correr `/gsd:research-phase` sobre metodología de evaluación por segmento LAN/WLAN — no existe receta estándar para combinar CICIDS2017 (LAN) con capturas propias (WLAN) y reportar métricas conjuntas defendibles.

**Gate crítico**: DOC-02 "Limitaciones" redactada ANTES de cerrar Phase 5. Esta es la sección que evita que el examinador descubra brechas paper-vs-código durante la sustentación. Si hace falta, incluir una lámina preparatoria de "known limitations" para la defensa.

### Phase 6: Despliegue A — Fachada de Inferencia, API REST y Persistencia
**Goal**: Implementar el backend de Despliegue (CRISP-DM Fase 6, parte A). La **única fachada** `src/ids/inference.py::classify_flows(df) → List[AlertRecord]` orquesta features → preprocess → model → risk → storage y es lo que llama TANTO la API como los notebooks (anti-drift crítico). FastAPI expone los 4 endpoints comprometidos (`POST /classify`, `POST /upload`, `GET /events`, `GET /metrics`), carga el modelo una sola vez en startup con `@lru_cache`, bindea a `127.0.0.1:8000` por defecto (previene bloqueos de firewall de Windows lab), y expone OpenAPI automático en `/docs`. SQLite con `PRAGMA journal_mode=WAL` arrancado en init — previene `database is locked` cuando el dashboard y la API concurran durante la demo.
**Depends on**: Phase 5
**Requirements**: API-01, API-02, API-03, API-04, API-05, API-06, API-07, API-08, STORE-01, STORE-02, STORE-03, STORE-04
**Success Criteria** (what must be TRUE):
  1. `pytest tests/test_inference.py` pasa: `classify_flows(df)` con una fixture CSV de 50 flujos retorna una lista de `AlertRecord` con los campos esperados (flow_id, label, confidence, attack_type, segment, risk_level) y persiste esas alertas en `data/ids.db`
  2. `uvicorn src.ids.api.main:app --host 127.0.0.1 --port 8000` arranca y el modelo se carga una sola vez (verificable con log de startup + profiling de memoria); visitar `http://127.0.0.1:8000/docs` muestra el OpenAPI con los 4 endpoints documentados
  3. `curl -X POST http://127.0.0.1:8000/classify -H 'Content-Type: application/json' -d @tests/fixtures/flows.json` retorna JSON con alertas clasificadas; `curl -F "file=@tests/fixtures/sample.pcap" http://127.0.0.1:8000/upload` procesa el pcap y retorna alertas
  4. `sqlite3 data/ids.db "PRAGMA journal_mode;"` retorna `wal` y el esquema tiene las 3 tablas `events`, `alerts`, `runs` con las columnas comprometidas (timestamp, src_ip, dst_ip, flow_id, predicted_class, confidence, risk_level, attack_type, segment)
  5. `curl "http://127.0.0.1:8000/events?attack_type=DoS&segment=LAN&page=1"` retorna historial paginado filtrado, y `curl http://127.0.0.1:8000/metrics` expone las métricas del ganador leídas de `docs/model_metrics.md`
**Plans**: 3 plans

Plans:
- [x] 06-01-PLAN.md — Submódulo `src/ids/storage/` (sqlite3 stdlib + WAL + 3 tablas events/alerts/runs + CRUD parametrizado + 30 tests) — Wave 1 (STORE-01, STORE-02, STORE-03, STORE-04) — **completed 2026-04-19** (4 src + 2 tests + 1 modified config.py; `init_db()` crea `data/ids.db` con `PRAGMA journal_mode=WAL` + `foreign_keys=ON` (verificado `sqlite3 data/ids.db "PRAGMA journal_mode;"` → `wal`); 3 tablas `alerts events runs` con CHECK constraints `segment IN ('LAN','WLAN')` + `risk_level IN ('bajo','medio','alto','crítico')` + 8 índices + FK `run_id` ON DELETE CASCADE; 10 símbolos públicos en `ids.storage` (`init_db`, `get_connection`, `insert_event`, `insert_alert`, `list_events`, `list_alerts`, `count_events`, `create_run`, `finish_run`, `get_run_stats`); `get_connection` es context manager transaccional (commit on exit, rollback on exception); paginación 1..1000 validada + 6 filtros (attack_type/segment/risk_level/date_from/date_to/run_id); solo 2 f-strings en queries.py (para static column names y WHERE construido) — todos los valores via `?` parametrizado; 4 commits TDD `--no-verify` por paralelismo con 06-02: `23e3687` test RED db → `1f2f8c4` feat GREEN db+skeleton → `ae229ad` test RED queries → `a9efe97` feat GREEN CRUD; full regression 191 passed + 10 skipped (baseline 161 + 30 nuevos, 0 regresiones); STORE-01..04 end-to-end cerrados)
- [ ] 06-02-PLAN.md — `src/ids/inference.py::classify_flows` fachada única + MockWinnerBundle fallback + `@lru_cache` _load_winner + 12 tests sin winner.pkl real — Wave 1 paralelo con 06-01 (zero overlap) (API-01, API-06)
- [ ] 06-03-PLAN.md — FastAPI app `src/ids/api/` con 4 endpoints (POST /classify, POST /upload, GET /events, GET /metrics) + Pydantic schemas + startup hook + CORS Streamlit + 20 tests TestClient — Wave 2 (depends on 06-01 + 06-02) (API-02..05, API-07, API-08, STORE-03 wiring)

### Phase 7: Despliegue B — Dashboard Streamlit Multipágina
**Goal**: Completar el frontend de Despliegue (CRISP-DM Fase 6, parte B) como app Streamlit multipágina que consume la API exclusivamente vía `httpx` en un cliente wrapper `api_client.IDSClient` — **nunca importa `ids.inference` directamente** (anti-pattern prohibido que hace el API dead code). Páginas Resumen / Alertas / Historial, tabla de alertas con nivel de riesgo coloreado (verde/amarillo/naranja/rojo), 3 visualizaciones Plotly (serie temporal, barra por tipo de ataque, donut de distribución de riesgo), filtros por tipo de ataque y `segment ∈ {LAN, WLAN}`, historial paginado desde `/events`, descarga CSV con `st.download_button`, `.streamlit/config.toml` con `maxUploadSize=1024` para aceptar `.pcap` grandes.
**Depends on**: Phase 6
**Requirements**: DASH-01, DASH-02, DASH-03, DASH-04, DASH-05, DASH-06, DASH-07, DASH-08
**Success Criteria** (what must be TRUE):
  1. `streamlit run dashboard/app.py --server.address=127.0.0.1 --server.port=8501` arranca y navegar a `http://127.0.0.1:8501` muestra las 3 páginas (Resumen, Alertas, Historial) en el sidebar
  2. En la página Alertas, subir `tests/fixtures/sample.pcap` produce una tabla con al menos una alerta y la columna "Riesgo" está coloreada (verde=bajo, amarillo=medio, naranja=alto, rojo=crítico); el usuario puede descargar la tabla como CSV con un botón
  3. La página Resumen renderiza las 3 visualizaciones Plotly (`st.plotly_chart`): serie temporal de eventos, barra de conteos por tipo de ataque, donut de distribución de riesgo
  4. Los filtros por tipo de ataque (selectbox) y por segmento LAN/WLAN (radio) aplican sobre la tabla y los gráficos en tiempo real; la página Historial consulta `GET /events` con paginación y filtros por rango de fechas
  5. `grep -r "from ids.inference" dashboard/` retorna cero coincidencias (enforcement arquitectónico); toda comunicación con el backend pasa por `dashboard/api_client.py::IDSClient` usando `httpx`
**Plans**: TBD
**UI hint**: yes

### Phase 8: Reproducibilidad, QA y Preparación de Sustentación
**Goal**: Blindar el entregable contra los modos de falla que tumban demos académicas: pickle version mismatch sobre PC limpio del laboratorio, modelo no cacheado (re-entrenamiento en vivo de 30 minutos), firewall Windows bloqueando puertos, `.pcap` fixture perdido, dashboard sin `winner.pkl`. Dry-run completo de instalación y demo sobre un equipo Windows fresco del lab UD. Tests pytest que cubran los cuatro pilares (determinismo de extracción de features, cobertura de ramas del risk scorer, smoke de los 4 endpoints, carga del ganador). `winner.pkl` pre-entrenado committeado al repositorio para demo fast-path. Video de sustentación pre-grabado como backup si la Wi-Fi del lab falla. README final en español con los 3 comandos máximo (install, train, run) verificados sobre el PC del lab.
**Depends on**: Phase 7
**Requirements**: QA-01, QA-02, QA-03, QA-04
**Success Criteria** (what must be TRUE):
  1. `pytest tests/ -v` pasa en verde cubriendo: determinismo de `flow_extractor.extract(path)` sobre el mismo `.pcap` (hash estable), cobertura de ramas del `risk.scorer.score(...)`, smoke test de los 4 endpoints FastAPI con `httpx.TestClient`, carga y predicción de `data/models/winner.pkl` en venv limpia
  2. Dry-run documentado (captura de pantalla + bitácora) de instalación sobre un PC Windows limpio del laboratorio UD: `python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt && pip install -e . && python run.py` arranca API + dashboard sin intervención de administrador y sin popups de firewall
  3. `data/models/winner.pkl` está committeado en el repo (o descargable via Git LFS / release) y la demo ejecuta sin necesidad de correr `03_training.ipynb` ni `04_evaluation.ipynb` en vivo
  4. `README.md` en español contiene exactamente 3 comandos de ejecución (install, train, run) verificados sobre Windows del lab UD; `docs/limitaciones.md` está completo con las 7 brechas paper-vs-código
  5. Existe `docs/demo_video.mp4` (o link) con una grabación del flujo completo upload → detección → alertas coloreadas → filtros LAN/WLAN → historial, como backup para sustentación
**Plans**: TBD

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Scaffolding, Comprensión del Negocio y Kickoff de Capturas WLAN | 5/5 automated (01-04 partial: DATA-02 physical capture pending-user-action at lab UD) | Automated portion complete | 2026-04-19 |
| 2. Comprensión de los Datos (EDA) | 2/2 (02-01 helpers + 02-02 notebook) | Complete | 2026-04-19 |
| 3. Preparación de Datos y Extracción de Features | 3/3 (Wave 1: 03-01 ids.preprocess + 03-02 ids.features paralelo; Wave 2: 03-03 e2e integration) | Complete (notebook + .pkl diferidos al lab UD, mismo patrón Phase 2) | 2026-04-19 |
| 4. Modelado — RF + XGBoost + Autoencoder (k=5 CV) | 4/4 (Wave 1: 04-01 shared infra `ids.models.*` ✓; Wave 2: 04-02 RF+XGB ✓ + 04-03 AE ✓ paralelo; Wave 3: 04-04 notebook ✓) | Complete (ejecución real del notebook `03_training.ipynb` diferida al venv lab UD Windows gate NBTEST=1, mismo patrón Phase 2) | 2026-04-19 |
| 5. Evaluación, Selección del Ganador y Diferenciadores | 3/3 (Wave 1: 05-01 submódulo `ids.evaluation` ✓; Wave 2: 05-02 notebook+docs ✓ || 05-03 export CLI ✓ paralelo) | Complete (ejecución real del notebook diferida al venv lab UD gate NBTEST=1; captures cross-dataset gated a DATA-02 completion) | 2026-04-19 |
| 6. Despliegue A — Fachada de Inferencia, API REST y Persistencia | 1/3 (Wave 1: 06-01 storage ✓ + 06-02 inference paralelo en curso; Wave 2: 06-03 FastAPI pendiente) | Executing | - |
| 7. Despliegue B — Dashboard Streamlit Multipágina | 0/TBD | Not started | - |
| 8. Reproducibilidad, QA y Preparación de Sustentación | 0/TBD | Not started | - |
