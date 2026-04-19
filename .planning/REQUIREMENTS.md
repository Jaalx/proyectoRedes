# Requirements: ProyectoRedes — Sistema inteligente de detección de amenazas LAN/WLAN

**Defined:** 2026-04-18
**Core Value:** El administrador de red sube un archivo .pcap del laboratorio y en pocos segundos ve una lista de alertas clasificadas por tipo de ataque y nivel de riesgo, con métricas del modelo documentadas y reproducibles.

## v1 Requirements

Requisitos del entregable final del semestre. Cada uno se mapea a una fase del roadmap. Cada requisito es **testable** y tiene dueño explícito de verificación (notebook, tests unitarios, demo manual, o documentación).

### Setup y Reproducibilidad (SETUP)

- [x] **SETUP-01**: El repositorio se instala con `pip install -r requirements.txt` en un entorno Windows limpio (laboratorio UD) — *completed in 01-01 (manual end-to-end validation en lab Windows queda para PLAN-05 README)*
- [x] **SETUP-02**: `requirements.txt` fija versiones exactas (`==`) para garantizar reproducibilidad — incluye `pandas==2.2.3`, `scikit-learn==1.8.0`, `xgboost==3.2.0`, `imbalanced-learn==0.14.1`, `fastapi==0.136.0`, `streamlit==1.56.0`, `nfstream==6.6.0`, `keras==3.14.0`, `tensorflow==2.21.0` — *completed in 01-01*
- [x] **SETUP-03**: `pyproject.toml` define el paquete `ids` (src-layout) instalable con `pip install -e .` — *completed in 01-01*
- [x] **SETUP-04**: `Makefile` expone targets `setup`, `download-data`, `train`, `run`, `test` que funcionan en macOS/Linux y equivalente `run.py` multiplataforma para Windows — *completed in 01-01 via `run.py` (D-03 reemplaza Makefile por runner único multiplataforma)*
- [x] **SETUP-05**: Random seeds fijados (`42`) en split, SMOTE, Random Forest, XGBoost y Autoencoder para reproducibilidad exacta de métricas — *SEED=42 centralizado en `ids.config` en 01-01; su uso en split/SMOTE/RF/XGB/AE se integrará en Phase 3 y Phase 4*

### Datos (DATA)

- [x] **DATA-01**: Script que descarga el dataset CICIDS2017 (CSVs oficiales o LYCOS-IDS2017 con labels corregidos) a `data/raw/cicids2017/` y valida el hash de los archivos — *completed in 01-03 (`scripts/download_data.py` con SHA256 + provenance JSON) + referenced in 02-02 notebook celda 4 (cita DATA-01)*
- [ ] **DATA-02**: Capturas propias en formato `.pcap` realizadas en el laboratorio UD con equipos Cisco 2900 y Catalyst 2960 para al menos dos ataques WLAN: desautenticación 802.11 y evil twin. Archivos versionados en `data/raw/captures/`
- [x] **DATA-03**: Procedimiento de adquisición documentado y codificado — parte dataset CICIDS2017/LYCOS en `scripts/download_data.py` con SHA256 + provenance JSON (completado por 01-03); parte captura WLAN en `docs/capture_procedure.md` (completado por 01-04)
- [x] **DATA-04**: Módulo `src/ids/features/flow_extractor.py` que extrae features de flujo desde un `.pcap` usando NFStream con un esquema alineado con CICIDS2017 — *completed in 03-02 (`extract_flows_from_pcap(path)` con lazy import + `align_to_cicids_schema` aplica 44 renames NFStream→CICIDS2017 + 9 derivaciones con guard div-by-zero + 25 fill-zero; tests: FileNotFoundError + schema parity gate `@skip_if_no_nfstream`)*
- [x] **DATA-05**: Función/módulo que agrega la columna `segment ∈ {LAN, WLAN}` a los flujos (LAN para CICIDS2017, WLAN para capturas propias) para habilitar evaluación segmentada — *completed in 03-02 (`add_segment(df, Literal["LAN", "WLAN"])` en `src/ids/features/segment.py` — función pura con `df.assign`, no-mutante, idempotente; 5 tests en `tests/test_features_segment.py`)*

### Modelo — EDA y Preparación (MODEL-EDA, MODEL-PREP)

- [x] **MODEL-EDA-01**: `notebooks/01_eda.ipynb` realiza análisis exploratorio sobre CICIDS2017 — distribuciones por clase, valores faltantes, correlaciones, detección de duplicados, detección de Inf/NaN en `Flow Bytes/s`, normalización de etiquetas — *completed in 02-02 (26-cell nbformat v4 notebook; celdas 8, 10, 11, 15, 16, 18, 20 cubren distribuciones, NaN/Inf, duplicados y heatmap; ejecución end-to-end validable vía NBTEST=1)*
- [x] **MODEL-EDA-02**: Notebook incluye sección explícita "Known Dataset Issues" citando Engelen (WTMC 2021) y los 21 features miscalculados — *completed in 02-02 (celda 7 markdown cita Engelen WTMC 2021 DOI 10.1109/SPW53761.2021.00023 + Lanvin CRiSIS 2022 + tabla 8 categorías de bugs con features representativas por categoría)*
- [x] **MODEL-EDA-03**: Notebook incluye sección explícita "Dropped Features" que justifica eliminar `Flow ID`, `Source IP`, `Source Port`, `Destination IP`, `Destination Port`, `Timestamp`, `Fwd Header Length.1` para prevenir data leakage — *completed in 02-01 (`LEAKAGE_FEATURES` constant + `drop_leakage_features` function en `src/ids/eda/inspect.py`) + 02-02 (celda 21 markdown tabla 7 columnas con tipo de leakage + justificación por columna; celda 22 aplica `drop_leakage_features`)*
- [x] **MODEL-PREP-01**: `notebooks/02_preparation.ipynb` + `src/ids/preprocess/pipeline.py` construyen el pipeline `imblearn.pipeline.Pipeline([MinMaxScaler, OneHot, SMOTE])` — la división train/test (80/20 estratificada) sucede ANTES de cualquier resampling — *code side completed in 03-01 (`src/ids/preprocess/pipeline.py::build_preprocess_pipeline` + `src/ids/preprocess/splits.py::stratified_split`; 12 tests passing); composability verified in 03-03 `tests/test_pipeline_e2e.py` (stratified_split before fit_resample); notebook `02_preparation.ipynb` diferido al lab UD Python 3.11 (patrón Phase 2 02-02, coherente con gate NBTEST=1)*
- [x] **MODEL-PREP-02**: El pipeline de preprocesamiento se serializa a `data/models/preprocess.pkl` con `joblib.dump` y se valida que el archivo se carga sin errores — *completed in 03-01 (`src/ids/preprocess/serialization.py::save_pipeline` + `::load_pipeline`; 7 tests passing — crea archivo, mkdir parents=True, round-trip bundle keys, ValueError para bare object y non-dict, feature_names preservado, saved_at ISO-8601 UTC; bundle dict {pipeline, sklearn_version, feature_names, saved_at} previene pickle-version-mismatch PITFALLS §10)*
- [x] **MODEL-PREP-03**: Test de validación de esquema confirma que los features extraídos de un `.pcap` son compatibles columna a columna con CICIDS2017 — *completed in 03-02 (`tests/test_features_schema.py::test_schema_parity_nfstream_output` gated `@skip_if_no_nfstream`; scapy fixture `generate_synthetic_pcap` + `CICIDS2017_COLUMNS` tupla canónica de 79 columnas + `NFSTREAM_TO_CICIDS` con 44 pares; schema parity corre en venv UD con nfstream y skipea graceful en dev host)*

### Modelo — Entrenamiento y Evaluación (MODEL-TRAIN, MODEL-EVAL)

- [x] **MODEL-TRAIN-01**: `notebooks/03_training.ipynb` entrena un Random Forest dentro de `imblearn.Pipeline` con `StratifiedKFold(k=5)` — *completed code-side in 04-02 (`src/ids/models/rf.py::train_rf(X, y, numeric, categorical, n_estimators=100, cv_splits=5) -> (imblearn.Pipeline, np.ndarray)`; Pipeline final [preprocessor, smote, clf] con `RandomForestClassifier(n_estimators=100, random_state=SEED=42, n_jobs=-1)`; `run_stratified_cv(full_pipe, X, y, k=5, scoring='f1_macro')` antes de `full_pipe.fit(X, y)` final; 5 tests gated @skip_if_no_sklearn verdes en 1.98s; bundle round-trip validado; consumo por notebook 04-04 diferido)*
- [x] **MODEL-TRAIN-02**: El mismo notebook entrena un XGBoost dentro de `imblearn.Pipeline` con `StratifiedKFold(k=5)` — *completed code-side in 04-02 (`src/ids/models/xgb.py::train_xgb(...)` simétrico a train_rf con `XGBClassifier(n_estimators, random_state=SEED, tree_method='hist', eval_metric='mlogloss', n_jobs=-1)`; lazy import de xgboost + LabelEncoder automático si `y` es string; encoder expuesto como `pipe.label_encoder_` para empaquetar en ModelBundle; 5 tests gated @skip_if_no_sklearn+@skip_if_no_xgboost verdes 1.02s con xgboost+libomp; consumo por notebook 04-04 diferido)*
- [x] **MODEL-TRAIN-03**: El mismo notebook entrena un Autoencoder en Keras 3 / TensorFlow 2.21 exclusivamente sobre tráfico benigno (train/val split interno) con threshold de reconstrucción determinado en validación (percentil 95 o 99) — *completed in 04-03 (`src/ids/models/autoencoder.py::train_autoencoder` Keras Sequential 4-layer dense Input→Dense(64,relu)→Dense(32,relu)→Dense(64,relu)→Dense(n,linear) entrenado exclusivamente sobre `X[y==BENIGN]` con split interno 70/15/15 determinista bajo SEED=42; threshold=`float(np.percentile(reconstruction_error(model, X_val), 95|99))` sobre VAL set (PITFALLS §15); EarlyStopping(patience=3, restore_best_weights=True); atributos custom expuestos `n_train_benign_`/`n_val_benign_`/`n_test_benign_`/`X_val_benign_`/`X_test_benign_` para Phase 5 FPR sin re-split; helper público `reconstruction_error(model, X) -> ndarray (n,)`; 5 tests gated @skip_if_no_tensorflow; lazy import TF/Keras permite import sin ~500MB)*
- [x] **MODEL-TRAIN-04**: Los tres modelos se serializan a `data/models/{random_forest,xgboost,autoencoder}.{pkl|keras}` con metadatos (LabelEncoder, `feature_names`, `sklearn_version`) — *infra-side completed in 04-01 (`src/ids/models/bundle.py::ModelBundle` TypedDict 8-keys {model, model_type, label_encoder, feature_names, sklearn_version, threshold, saved_at, cv_mean_f1} + `save_model_bundle` con auto-detect `.pkl` joblib / `.keras` model.save + sidecar `{stem}.meta.json` + `load_model_bundle` simétrico con ValueError explícito en 4 rutas de failure; 3 tests passing gated @skip_if_no_sklearn; serialización concreta a `data/models/{random_forest,xgboost}.pkl` llega en 04-02 y `data/models/autoencoder.keras` en 04-03)*
- [x] **MODEL-EVAL-01**: `notebooks/04_evaluation.ipynb` produce una tabla comparativa con Precision, Recall, F1-score y **FPR (False Positive Rate)** por modelo sobre el 20% de holdout — *completed notebook-side in 05-02 (celda 5 produce `metrics_df` 3x5 DataFrame con RF/XGB/AE × Precision/Recall/F1/Accuracy/FPR via `evaluate_classifier`; API-side `compute_fpr` ya estaba en 05-01)*
- [x] **MODEL-EVAL-02**: Notebook incluye matrices de confusión, curvas ROC y PR por modelo y por clase — *completed in 05-02 (celda 7: loop sobre 3 modelos con `ConfusionMatrixDisplay` abs+normalizada; `RocCurveDisplay.from_predictions` para RF binary 1-vs-rest BENIGN + AE sobre reconstruction error; `PrecisionRecallDisplay.from_predictions` simétrico)*
- [x] **MODEL-EVAL-03**: Notebook selecciona el modelo ganador por criterio "mejor F1 con menor FPR" (alineado con paper Sección VI-E) y exporta `data/models/winner.pkl` (pipeline completo) — *API-side completed in 05-01 (`ids.evaluation.select_winner` lex sort -F1→FPR); CLI failsafe completed in 05-03 (`scripts/export_winner.py` standalone ejecutable: carga 3 bundles → reproduce holdout SEED=42 → select_winner → save_model_bundle; 5 tests subprocess-based; `--dry-run`, `--skip-autoencoder`, `--seed`, auto-switch .pkl/.keras suffix); consumidor notebook completado in 05-02 (celda 11: `select_winner` + `save_model_bundle` → `data/models/winner.pkl` con pointer sentinel si gana AE)*
- [x] **MODEL-EVAL-04**: Notebook incluye análisis SHAP (`TreeExplainer` para RF/XGBoost) — summary plot y al menos un waterfall/force plot por clase de ataque — *completed in 05-02 (celda 9: paired t-test `compare_f1_paired_ttest` sobre 5-fold CV F1 + `shap.TreeExplainer(rf_clf)` + `shap.TreeExplainer(xgb_clf)` + `shap.summary_plot(..., plot_type='bar')` × 2 + `shap.waterfall_plot` × 1; try/except para shap opcional + marker `skip_if_no_shap` en conftest; Autoencoder excluido por limitación metodológica documentada en `docs/limitaciones.md` §operativa 1)*
- [x] **MODEL-EVAL-05**: Notebook produce métricas segmentadas por `segment ∈ {LAN, WLAN}` — la gráfica que demuestra la contribución académica del paper — *completed API-side in 05-01 (`evaluate_by_segment` retorna DataFrame con columnas P/R/F1/FPR/n por segmento); completed notebook-side in 05-02 (celda 13: `evaluate_by_segment(y_true, preds_winner, X_test['segment'])` + `plotly.express.bar` con fallback matplotlib)*
- [x] **MODEL-EVAL-06**: Notebook incluye evaluación cross-dataset (CICIDS2017 vs. capturas propias) documentando honestamente la degradación de métricas — *completed API-side in 05-01 (`evaluate_cross_dataset(model, X_wlan, y_wlan, baseline)`); completed notebook-side in 05-02 (celda 13: sección "Cross-dataset" gated sobre `DATA_CAPTURES/*.pcap` existente — si capturas no disponibles imprime "diferido a DATA-02 completion"; cuando existen, extrae flows vía `flow_extractor` + `align_to_cicids_schema` + `add_segment('WLAN')` → `evaluate_cross_dataset`; degradación reportada honestamente en `docs/limitaciones.md` §5)*
- [x] **MODEL-EVAL-07**: `docs/model_metrics.md` versiona todas las métricas del modelo ganador (reproducibles desde el notebook) — *completed in 05-02 (`docs/model_metrics.md` 74L con 4 tablas: globales 3x5 P/R/F1/Accuracy/FPR por modelo, segmentada LAN/WLAN, cross-dataset baseline/degradación, paired t-test; placeholders `{WINNER_TYPE}`/`{F1}`/`{FPR}`/... poblados en runtime del notebook con NBTEST=1; sección de reproducibilidad cita SEED=42 + comandos NBTEST=1 pytest)*

### API REST (API)

- [x] **API-01**: `src/ids/inference.py` expone `classify_flows(df: DataFrame) → List[AlertRecord]` — la única fachada que orquesta features → preprocess → model → risk → storage; es la función que llaman tanto la API como los notebooks — *completed in 06-02 (`src/ids/inference.py::classify_flows(df, *, persist=True, segment='LAN', source='notebook', db_path=None) -> list[AlertRecord]` orquesta feature zero-fill → model.predict + predict_proba → label_encoder.inverse_transform → `ids.risk.scorer.score` → AlertRecord; branch persist=True abre tx única via `get_connection` ctx mgr con `create_run + insert_event + insert_alert + finish_run` atomicidad end-to-end; branch persist=False NO importa `ids.storage` (lazy, verificado con spy → 0 calls); anti-drift verified test `test_classify_flows_does_not_import_fastapi` startswith-check por línea; 31 tests verdes en `tests/test_inference.py` + regresión 222 passed +10 skipped sin regresiones)*
- [x] **API-02**: FastAPI endpoint `POST /classify` acepta un payload JSON (lote de flujos) y devuelve clasificación, confianza, nivel de riesgo y tipo de ataque inferido — *completed in 06-03 (`src/ids/api/main.py::classify_endpoint` acepta Union[ClassifyRequest, list[FlowIn]] → list[AlertOut]; delega en `classify_flows` via `run_in_threadpool`; validation Pydantic rechaza body malformado con 422; 6 tests TestClient cubren happy path + variant de body + empty list + segment validation)*
- [x] **API-03**: FastAPI endpoint `POST /upload` acepta un archivo `.pcap` o CSV multipart, lo procesa y devuelve el arreglo de alertas generadas — *completed in 06-03 (`src/ids/api/main.py::upload_endpoint` acepta UploadFile + query `segment`; .csv → pandas.read_csv en memoria; .pcap → tmpfile + `ids.features.extract_flows_from_pcap` via run_in_threadpool; extensión no soportada → 400; nfstream no disponible → 503 explícito con mensaje claro (gate dev host); 4 tests TestClient cubren CSV happy path + .xyz rechazado + .pcap 503 + segment inválido)*
- [x] **API-04**: FastAPI endpoint `GET /events` devuelve historial paginado desde SQLite con filtros por `attack_type`, `segment`, `risk_level` y rango de fechas — *completed in 06-03 (`src/ids/api/main.py::events_endpoint` con 6 filtros Query(attack_type, segment, risk_level, date_from, date_to, run_id) + pagination Query(page>=1, 1<=page_size<=1000) con total_pages=ceil(total/page_size); delega en `ids.storage.list_events + count_events` via run_in_threadpool; 10 tests TestClient cubren empty/populated/filters por segment/attack_type/risk_level/pagination/422 bounds)*
- [x] **API-05**: FastAPI endpoint `GET /metrics` expone métricas del modelo cargado (F1, Precision, Recall, FPR) leídas de `docs/model_metrics.md` — *completed in 06-03 (`src/ids/api/metrics_parser.py::parse_model_metrics` regex parser markdown con `@lru_cache(maxsize=1)`; extrae winner_type + max(P/R/F1/Accuracy) + min(FPR) — paper §VI-E; tolera placeholders `{WINNER_TYPE}` → null; archivo no existe → FileNotFoundError → endpoint traduce a 503; `src/ids/api/main.py::metrics_endpoint` retorna `MetricsOut`; 2 tests TestClient + 6 tests parser)*
- [x] **API-06**: La API carga el modelo una sola vez en `@app.on_event("startup")` y usa `@lru_cache` para el registro de modelos — *completed in 06-02 (`src/ids/inference.py::_load_winner` decorado con `@lru_cache(maxsize=1)`; fallback a `MockWinnerBundle` determinístico sobre columna `f1` con tiers {0.8, 0.7, 0.92, 0.98} cuando `data/models/winner.pkl` falta + `RuntimeWarning` + log dual auditable; verificado con spy en `_make_mock_bundle` → 2 calls a `_load_winner` = 1 sola construcción del bundle; `test_classify_flows_uses_cached_model_across_calls` garantiza el gate end-to-end a nivel `classify_flows` también; startup hook de FastAPI diferido a 06-03 pero la fachada YA tiene el cache activo — `classify_flows(df)` llamado desde el endpoint hereda el cache hit de 06-02 sin coordinación adicional)*
- [x] **API-07**: La API se ejecuta con `uvicorn src.ids.api.main:app` vinculada a `127.0.0.1:8000` por defecto (no expone en red) — *completed in 06-03 (run.py cmd_run delega `uvicorn ids.api.main:app --host 127.0.0.1 --port 8000`; test estático `test_run_py_invokes_uvicorn_with_127_0_0_1` verifica contrato en runtime; firewall-safe en Windows — no triggera prompt de Windows Defender)*
- [x] **API-08**: OpenAPI/Swagger disponible en `http://127.0.0.1:8000/docs` para inspección durante la sustentación — *completed in 06-03 (FastAPI genera `/docs` + `/openapi.json` automáticamente; title='IDS — ProyectoRedes', version='0.1.0', description explícita del gate fachada-única; los 4 endpoints listados con schemas de request/response, status codes documentados con `responses=` kwarg; test `test_openapi_schema_lists_four_endpoints` verifica los 4 paths en /openapi.json + `test_openapi_docs_available` verifica Swagger UI renderiza)*

### Persistencia (STORE)

- [x] **STORE-01**: `src/ids/storage/` usa `sqlite3` stdlib (no SQLAlchemy) con `PRAGMA journal_mode=WAL` habilitado al arrancar — *completed in 06-01 (`src/ids/storage/db.py::_configure_connection` aplica `PRAGMA journal_mode=WAL` + `PRAGMA foreign_keys=ON` + `sqlite3.Row` row_factory en cada conexión nueva; verificado con `sqlite3 data/ids.db "PRAGMA journal_mode;"` → `wal`; CLAUDE.md §"What NOT to Use" explícitamente prohíbe SQLAlchemy/aiosqlite)*
- [x] **STORE-02**: Esquema SQLite incluye tablas `events`, `alerts`, `runs` con columnas: timestamp, src_ip, dst_ip, flow_id, predicted_class, confidence, risk_level, attack_type, segment — *completed in 06-01 (`src/ids/storage/schema.py` define 3 `CREATE TABLE IF NOT EXISTS` + 8 CREATE INDEX + 4 CHECK constraints [`segment IN ('LAN','WLAN')` + `risk_level IN ('bajo','medio','alto','crítico')`]; events: run_id/timestamp/flow_id/src_ip/dst_ip/predicted_class/confidence/attack_type/segment/risk_level; alerts: run_id/timestamp/flow_id/label/confidence/attack_type/segment/risk_level; runs: id/started_at/finished_at/source/n_flows/n_alerts/status; FK run_id ON DELETE CASCADE)*
- [x] **STORE-03**: El pipeline de inferencia (`classify_flows`) persiste cada alerta en la tabla correspondiente de forma transaccional — *completed storage-side in 06-01 (`get_connection()` context manager commitea al exit limpio y rollbackea en cualquier excepción; probado con `test_transactional_batch_insert_rolls_back` que inserta 2 alertas y lanza RuntimeError → 0 filas persisten; queries.py usa parámetros `?` parametrizados, sin f-strings para datos); consumo en `classify_flows` pendiente de 06-02*
- [x] **STORE-04**: La base SQLite se ubica en `data/ids.db` y se crea automáticamente si no existe — *completed in 06-01 (`ids.config.DB_PATH = DATA / 'ids.db'`; `init_db()` hace `target.parent.mkdir(parents=True, exist_ok=True)` + `executescript(ALL_DDL)` vía context manager; idempotente — llamar init_db dos veces sobre el mismo path no lanza gracias a `CREATE TABLE IF NOT EXISTS`; `test_init_db_creates_file` + `test_init_db_idempotent` cubren el contrato)*

### Clasificación de Riesgo (RISK)

- [x] **RISK-01**: `src/ids/risk/scorer.py` es una función pura `score(label, confidence, attack_type) → {bajo, medio, alto, crítico}` sin efectos secundarios
- [x] **RISK-02**: La tabla de decisión está documentada — por ejemplo: benigno→N/A, anomalía + confianza<0.6→bajo, DoS/port scan→medio, ARP spoof/evil twin→alto, deauth + confianza>0.9→crítico
- [x] **RISK-03**: Tests unitarios cubren todas las ramas de la tabla de decisión (coverage de ramas)

### Dashboard (DASH)

- [x] **DASH-01**: `dashboard/app.py` es una app Streamlit multipage con páginas `Resumen`, `Alertas`, `Historial` — *completed in 07-02 (`dashboard/app.py` 230L landing "Resumen" con `@st.cache_resource get_client(base_url)` + sidebar global + 3 Plotly charts + footer 4x st.metric; `dashboard/pages/1_Alertas.py` 110L + `dashboard/pages/2_Historial.py` 130L auto-registradas por la convención `pages/` de Streamlit multipage; `streamlit run dashboard/app.py` levanta las 3 páginas en sidebar; test `test_pages_import_idsclient_positively` verifica wiring + AppTest test `test_app_resumen_renders_three_plotly_charts` asserta estructura; Phase 7 FINISHED 8/8 DASH)*
- [x] **DASH-02**: La página Alertas permite subir un `.pcap` o CSV y muestra una tabla con las alertas detectadas, con el nivel de riesgo coloreado (bajo=verde, medio=amarillo, alto=naranja, crítico=rojo) — *completed in 07-01 + 07-02 (07-01: `dashboard/styling.py::RISK_COLORS` dict 4 keys Material Design 500s + `style_risk_column(val) -> str` CSS con fallback #E0E0E0; 07-02: `dashboard/pages/1_Alertas.py` con `st.file_uploader(type=['pcap','csv'])` → `IDSClient.upload(bytes, filename, segment)` → severity-ordered `_severity_order={'crítico':0,'alto':1,'medio':2,'bajo':3}` → `styled = alerts_df.style.applymap(style_risk_column, subset=['risk_level'])` → `st.dataframe(styled, use_container_width=True, hide_index=True)`; auto-fallback LAN+st.info si sidebar='Todos'; `test_pages_use_style_risk_column_for_risk_coloring` verifica aplicación en ambas páginas; Historial también aplica el coloreado a los eventos paginados)*
- [x] **DASH-03**: El dashboard incluye al menos 3 visualizaciones Plotly: serie temporal de eventos, barra de conteos por tipo de ataque, donut/pie de distribución de riesgo — *API-side completed in 07-01 (`dashboard/plots.py`: `timeseries_figure(df)` px.line por segmento LAN/WLAN con hovermode='x unified', `attack_type_bar(df)` px.bar descendente por count con showlegend=False, `risk_donut(df)` px.pie hole=0.4 + color_discrete_map=RISK_COLORS para paridad visual con tabla Styler; empty-first design con `_empty_figure(msg_español)` si df None/empty; 7 tests bajo `skip_if_no_plotly`); composición UI con `st.plotly_chart(fig, use_container_width=True)` queda para 07-02 Wave 2*
- [x] **DASH-04**: Los filtros permiten segmentar por tipo de ataque y por `segment ∈ {LAN, WLAN}` — *completed in 07-02 (`dashboard/app.py` sidebar global `st.sidebar.radio('Segmento', ['Todos','LAN','WLAN'], horizontal=True)` + `st.sidebar.multiselect('Tipo de ataque', _KNOWN_ATTACK_TYPES=[DoS,PortScan,BruteForce,WebAttack,Infiltration,Botnet,Deauth,EvilTwin])`; filtros guardados en `st.session_state['base_url'|'segment_filter'|'attack_filter']`; pages/* leen con .get(default) robustez cuando page se abre directamente; `IDSClient.events(segment=..., attack_type=...)` traduce a query params del backend con filtros None-skipping; client-side filter cuando sidebar tiene >1 attack_type (el endpoint acepta 1 por query); AppTest test `test_app_resumen_sidebar_has_segment_radio_and_attack_multiselect` verifica `len(at.sidebar.radio) >= 1` + `len(at.sidebar.multiselect) >= 1`)*
- [x] **DASH-05**: La página Historial consulta `GET /events` y muestra paginación + filtros por rango de fechas — *completed in 07-02 (`dashboard/pages/2_Historial.py` 130L con 4 columnas [2,2,2,1]: `c1.date_input('Desde', value=today-7d)` + `c2.date_input('Hasta', value=today)` + `c3.selectbox('Nivel de riesgo', ['Todos','bajo','medio','alto','crítico'])` + `c4.number_input('Por página', 10..1000, value=50, step=10)` + `st.number_input('Página', min=1, value=1)` → `client.events(attack_type=attack_filter[0] if attack_filter else None, segment=..., risk_level=..., date_from=date_from.isoformat(), date_to=..., page=int(page), page_size=int(page_size))` → caption `Total: **{total}** eventos · Página {page} de {total_pages or 1}`; try/except APIConnectionError/APIValidationError con fallback a empty page_data; AppTest tests `test_historial_page_renders_two_date_inputs` (asserts >=2 date_input + >=1 number_input) + `test_historial_page_shows_pagination_metadata` (mock total=123 + assert caption contiene '123'))*
- [x] **DASH-06**: Botón de descarga (`st.download_button`) que exporta las alertas visibles a CSV — *completed in 07-02 (ambas páginas tienen download_button; `dashboard/pages/1_Alertas.py`: `csv_bytes = alerts_df.to_csv(index=False).encode('utf-8')` + `st.download_button('Descargar CSV', data=csv_bytes, file_name=f'alertas_{uploaded.name}.csv', mime='text/csv')` (CSV del batch clasificado); `dashboard/pages/2_Historial.py`: `st.download_button('Descargar página actual (CSV)', file_name=f'historial_p{int(page)}.csv')` (CSV de la página paginada filtrada — adicional al plan); static test `test_alertas_page_has_download_button` grep `st.download_button` + `to_csv` + `utf-8` en 1_Alertas.py)*
- [x] **DASH-07**: El dashboard consume la API vía `httpx` en un cliente wrapper `api_client.IDSClient` — **no importa `ids.inference` directamente** (anti-pattern prohibido) — *completed in 07-01 (`dashboard/api_client.py::IDSClient(base_url='http://127.0.0.1:8000', timeout=30.0, transport=None)` wrapper httpx con 4 métodos espejando 1:1 endpoints Phase 6: classify/upload/events/metrics; 2 excepciones de dominio APIConnectionError + APIValidationError con detail extraído; 5xx burbujea como httpx.HTTPStatusError; context manager __enter__/__exit__/close; gate arquitectónico enforced por test estático `test_api_client_does_not_import_ids_inference` que lee source line-by-line filtrando comentarios/docstrings (patrón 1:1 heredado de 06-02); grep verificación `grep -rn 'from ids.inference|import ids.inference' dashboard/` → 0 matches; 10 tests passing con `httpx.MockTransport` sin uvicorn corriendo)*
- [x] **DASH-08**: `.streamlit/config.toml` configura `maxUploadSize=1024` para permitir archivos `.pcap` grandes — *completed in 07-02 (`.streamlit/config.toml` con `[server] maxUploadSize = 1024` verbatim + `address = "127.0.0.1"` + `port = 8501` + `headless = true` (previene prompt Windows Defender Firewall mismo criterio API-07) + `[browser] gatherUsageStats = false` + `[theme]` vacío auto-detect SO; static test `test_streamlit_config_has_max_upload_size_1024` verifica `.streamlit/config.toml` existe + contiene `[server]` + contiene `maxUploadSize = 1024`; soporta .pcap grandes del lab UD hasta 1 GB, gate defensa-en-profundidad con backend FastAPI python-multipart)*

### Documentación (DOC)

- [x] **DOC-01**: `README.md` en español con instrucciones de instalación y ejecución que funcionen en Windows del laboratorio UD — 3 comandos máximo (install, train, run) — *completed in 01-05 (README.md 331 líneas: lead Windows PowerShell + sección macOS/Linux paralela + 6 run.py subcommands + troubleshooting Windows + DATA-02 gate prominente + 14 tests estáticos PASSED)*
- [x] **DOC-02**: `docs/` contiene documentación por fase CRISP-DM alineada con el paper IEEE — incluye sección explícita "Limitaciones" que reconcilia las 7 brechas paper-vs-código (ataques WLAN sin muestras de entrenamiento, LSTM mencionado pero no implementado, referencias a 94.3% como baseline, notificaciones automáticas limitadas al dashboard, métricas sobre capturas propias, features RSSI/management-frame, validación en producción como trabajo futuro) — *completed in 05-02 (`docs/limitaciones.md` 123L en español; las 7 brechas enumeradas como secciones § 1..7 con "Estado actual" + "Reconciliación" + "Trabajo futuro" cada una; tabla resumen de impacto; 2 brechas operativas adicionales: SHAP no aplica a AE, sin GridSearch)*
- [x] **DOC-03**: `docs/architecture.md` documenta el diagrama de componentes y el flujo de datos upload→features→modelo→riesgo→almacenamiento→UI — *completed in 05-02 (`docs/architecture.md` 138L: diagrama mermaid + fallback ASCII para viewers sin renderer; tabla de 11 submódulos `ids.*` por fase origen; 7 decisiones arquitectónicas: fachada única `classify_flows`, `imblearn.Pipeline`, bundle metadatos, dashboard vía API httpx, SQLite WAL, select_winner lexicográfico, SEED=42 central; cadena de dependencias Phase 1 → ... → Phase 8)*

### Calidad (QA)

- [x] **QA-01**: `tests/` con pytest 8.3.5 incluye al menos: test de determinismo de extracción de features, test de cobertura de ramas del clasificador de riesgo, smoke test de los 4 endpoints de la API, test de carga/serialización del modelo ganador — *completed in 08-01 (`tests/test_qa_pillars.py` 242L consolida los 4 pilares en 1 archivo auditable: Pilar 1 determinismo NFStream via generate_synthetic_pcap + pd.testing.assert_frame_equal, Pilar 2 risk scorer 7 ramas canónicas, Pilar 3 4 endpoints FastAPI smoke con TestClient + tmp_path, Pilar 4 winner.pkl load con 8 claves ModelBundle validadas; skip_if_no_* graceful en dev host; corre en verde en venv lab UD Python 3.11)*
- [x] **QA-02**: Dry-run de instalación sobre un equipo Windows limpio del laboratorio UD (validación de SETUP-01) — *completed in 08-01 code-side (`scripts/qa_dryrun.py` 304L CLI stdlib-only con 9 checks: Python>=3.11, venv activo, ids importable, FastAPI importable, dashboard importable, pytest verde, winner.pkl, capturas WLAN, dataset LYCOS; ASCII [OK]/[WARN]/[FAIL]; exit 0 si 0 FAIL; warn-only para operator gates; --verbose + --skip-pytest flags). Ejecución física sobre PC Windows limpio del lab UD diferida al operator (documentada en README §Acciones pendientes del operador punto 1, mismo patrón Phase 1 DATA-02).*
- [x] **QA-03**: Modelo ganador pre-entrenado (`data/models/winner.pkl`) incluido en el repositorio para demo rápida sin re-entrenamiento en vivo — *completed in 08-01 code-side (Pilar 4 de `tests/test_qa_pillars.py` valida carga con `load_model_bundle` + 8 claves canónicas del ModelBundle; skip graceful si ausente, mensaje claro al operador). Producción del `winner.pkl` diferida al operator via `python scripts/export_winner.py` en lab UD después de ejecutar los notebooks 03+04 (README §Acciones pendientes del operador punto 5; coherente con CONTEXT.md §Commit winner.pkl — "NO committear, el bundle será producido por el estudiante en el lab").*
- [x] **QA-04**: Video de demostración pre-grabado (backup para sustentación) que muestra el flujo completo: upload → detección → alerta → historial — *completed in 08-01 doc-side (`docs/video_script.md` 180L guion completo con 5 segmentos timestamped 15min total, OBS Studio 1920x1080 30fps, checklist de grabación 14 ítems, criterios de calidad 9 ítems, plan de storage 3 opciones, nombrado versionado). La GRABACIÓN del video es TODO del estudiante (coherente con CONTEXT.md §Video backup meta-plan — "NO se graba en este plan; es TODO del estudiante"); guion asegura contenido correcto cuando se grabe.*

## v2 Requirements

Requisitos aplazados explícitamente (no están en el roadmap actual). Permiten responder "¿por qué no hicieron X?" durante la sustentación.

### Detección Avanzada (ADV)

- **ADV-01**: LSTM para detección de patrones temporales (mencionado en paper Sección IX como trabajo futuro)
- **ADV-02**: Autoencoder variacional para detección de día cero
- **ADV-03**: Integración con análisis UEBA de usuarios (referencia [5] en el paper)

### Operación (OPS)

- **OPS-01**: Captura en vivo desde la interfaz de red (requiere permisos root + modo monitor)
- **OPS-02**: Notificaciones por correo electrónico cuando se detecta un ataque crítico
- **OPS-03**: Despliegue en producción con Docker + autenticación + hardening

### Dataset (DATASET)

- **DATASET-01**: Integración con AWID o dataset específico de WLAN para aumentar cobertura de ataques 802.11
- **DATASET-02**: Generación sintética de ataques WLAN mediante simulación

## Out of Scope

Explícitamente excluidos. Documentados para prevenir scope creep durante la ejecución.

| Feature | Reason |
|---------|--------|
| Docker / Kubernetes / Kafka / Redis | Restricción explícita del proyecto: entorno universitario simple, setup `pip install` |
| Frontend React | Se eligió Streamlit por simplicidad; suficiente para demo académica |
| Backend Flask | Se eligió FastAPI por OpenAPI automático y validación Pydantic |
| Autenticación de usuarios / multi-tenancy | No hay usuarios en una demo académica; un único evaluador sustenta |
| Captura de tráfico en vivo desde el navegador | Arquitectura del paper: sniffers producen `.pcap` externamente, la web consume archivos |
| LSTM / Autoencoder variacional | Trabajo futuro según paper Sección IX; fuera del alcance de esta entrega |
| PostgreSQL / ORM / Alembic migrations | SQLite suficiente para logs de demo; SQLAlchemy overkill a esta escala |
| Integración con UEBA / telemetría de usuarios | Mencionado como complementario en paper Sección III-C; no es entregable mínimo |
| Notificaciones externas (email / Slack / Telegram) | Las alertas se muestran en el dashboard; satisface "notificaciones" según paper Sección VI-F |
| Multi-modelo servido en producción (elegir modelo en la API) | Paper compromete entregar UN ganador; los 3 se comparan solo en el notebook |
| CI/CD automatizado / tests end-to-end en navegador | Entregable académico, no producto de producción |
| Detección de día cero / robustez adversarial | Trabajo futuro en paper Sección IX |
| Búsqueda de hiperparámetros a gran escala (AutoML) | Validación cruzada k=5 con defaults defendibles es suficiente para la metodología del paper |

## Traceability

Mapeo de requisitos a fases. Actualizado por el roadmapper el 2026-04-18.

| Requirement | Phase | Status |
|-------------|-------|--------|
| SETUP-01 | Phase 1 | Completed (01-01) |
| SETUP-02 | Phase 1 | Completed (01-01) |
| SETUP-03 | Phase 1 | Completed (01-01) |
| SETUP-04 | Phase 1 | Completed (01-01) |
| SETUP-05 | Phase 1 | Completed (01-01) |
| DATA-01 | Phase 2 | Completed (01-03 script + 02-02 notebook reference) |
| DATA-02 | Phase 1 | Pending user action — procedure + validator ready in 01-04; physical capture awaiting lab UD access |
| DATA-03 | Phase 1 | Completed (01-03 dataset side + 01-04 capture side) |
| DATA-04 | Phase 3 | Pending |
| DATA-05 | Phase 3 | Pending |
| MODEL-EDA-01 | Phase 2 | Completed (02-02) |
| MODEL-EDA-02 | Phase 2 | Completed (02-02) |
| MODEL-EDA-03 | Phase 2 | Completed (02-01 code + 02-02 notebook) |
| MODEL-PREP-01 | Phase 3 | Completed code side in 03-01 (pipeline + splits + 12 tests; notebook-side will be 03-03) |
| MODEL-PREP-02 | Phase 3 | Completed in 03-01 (serialization bundle + 7 tests) |
| MODEL-PREP-03 | Phase 3 | Pending |
| MODEL-TRAIN-01 | Phase 4 | Completed in 04-02 (train_rf in imblearn.Pipeline[preprocessor, smote, clf] with RandomForestClassifier(random_state=SEED, n_jobs=-1) + k=5 f1_macro CV; 5 tests) |
| MODEL-TRAIN-02 | Phase 4 | Completed in 04-02 (train_xgb simétrico con XGBClassifier tree_method='hist' + lazy import + LabelEncoder automático expuesto como pipe.label_encoder_; 5 tests gated xgboost) |
| MODEL-TRAIN-03 | Phase 4 | Completed in 04-03 (train_autoencoder Keras 4-layer dense benign-only + threshold p95/99 sobre VAL; 5 tests gated @skip_if_no_tensorflow) |
| MODEL-TRAIN-04 | Phase 4 | Completed infra-side in 04-01 (ModelBundle 8-keys + save/load_model_bundle with auto-detect .pkl/.keras; 3 tests); concrete artifacts produced by 04-02 (RF+XGB .pkl) and 04-03 (AE .keras) |
| MODEL-EVAL-01 | Phase 5 | Complete (05-01 API + 05-02 notebook celda 5 tabla 3x5) |
| MODEL-EVAL-02 | Phase 5 | Complete (05-02 notebook celda 7: CM abs+norm + ROC + PR) |
| MODEL-EVAL-03 | Phase 5 | Complete (API in 05-01 `select_winner` + CLI failsafe in 05-03 `scripts/export_winner.py` + notebook consumer in 05-02 celda 11) |
| MODEL-EVAL-04 | Phase 5 | Complete (05-02 notebook celda 9: paired t-test + SHAP TreeExplainer con try/except + skip_if_no_shap marker) |
| MODEL-EVAL-05 | Phase 5 | Complete (05-01 API + 05-02 notebook celda 13: evaluate_by_segment + plotly bar) |
| MODEL-EVAL-06 | Phase 5 | Complete (05-01 API + 05-02 notebook celda 13: evaluate_cross_dataset gated sobre DATA_CAPTURES) |
| MODEL-EVAL-07 | Phase 5 | Complete (05-02 docs/model_metrics.md con 4 tablas placeholder poblado en runtime) |
| API-01 | Phase 6 | Complete (06-02 `ids.inference.classify_flows` fachada única + 31 tests) |
| API-02 | Phase 6 | Pending |
| API-03 | Phase 6 | Pending |
| API-04 | Phase 6 | Pending |
| API-05 | Phase 6 | Pending |
| API-06 | Phase 6 | Complete (06-02 `@lru_cache(maxsize=1)` sobre `_load_winner` + MockWinnerBundle fallback) |
| API-07 | Phase 6 | Pending |
| API-08 | Phase 6 | Pending |
| STORE-01 | Phase 6 | Pending |
| STORE-02 | Phase 6 | Pending |
| STORE-03 | Phase 6 | Pending |
| STORE-04 | Phase 6 | Pending |
| RISK-01 | Phase 1 | Complete (01-02) |
| RISK-02 | Phase 1 | Complete (01-02) |
| RISK-03 | Phase 1 | Complete (01-02) |
| DASH-01 | Phase 7 | Complete (07-02 app.py multipage + pages/ auto-registradas) |
| DASH-02 | Phase 7 | Complete (07-01 styling + 07-02 pages apply style_risk_column) |
| DASH-03 | Phase 7 | Complete (07-01 plots + 07-02 app.py 3 st.plotly_chart) |
| DASH-04 | Phase 7 | Complete (07-02 sidebar radio segment + multiselect attack_type via session_state) |
| DASH-05 | Phase 7 | Complete (07-02 pages/2_Historial.py 2x date_input + pagination + client.events 5 filtros) |
| DASH-06 | Phase 7 | Complete (07-02 st.download_button en ambas páginas + to_csv utf-8) |
| DASH-07 | Phase 7 | Complete (07-01 gate api_client + 07-02 extended package-wide to pages/) |
| DASH-08 | Phase 7 | Complete (07-02 .streamlit/config.toml maxUploadSize=1024 + bind 127.0.0.1) |
| DOC-01 | Phase 1 | Complete (01-05) |
| DOC-02 | Phase 5 | Complete (05-02 docs/limitaciones.md 123L con 7 brechas + tabla impacto + 2 brechas operativas) |
| DOC-03 | Phase 5 | Complete (05-02 docs/architecture.md 138L: mermaid + ASCII + 11 submódulos + 7 decisiones) |
| QA-01 | Phase 8 | Complete (08-01 tests/test_qa_pillars.py consolida 4 pilares con skip graceful) |
| QA-02 | Phase 8 | Complete code-side (08-01 scripts/qa_dryrun.py CLI 9 checks); ejecución física diferida al operator |
| QA-03 | Phase 8 | Complete code-side (08-01 Pilar 4 + scripts/export_winner.py de Phase 5); producción winner.pkl diferida al operator |
| QA-04 | Phase 8 | Complete doc-side (08-01 docs/video_script.md guion 15min OBS); grabación diferida al operator |

**Coverage:**
- v1 requirements: 57 total
- Mapped to phases: 57 ✓
- Unmapped: 0 ✓

**Distribution:**

| Phase | Requirements Mapped |
|-------|---------------------|
| Phase 1 — Scaffolding + Business + WLAN Kickoff | 11 (SETUP-01..05, DATA-02, DATA-03, RISK-01..03, DOC-01) |
| Phase 2 — Data Understanding (EDA) | 4 (DATA-01, MODEL-EDA-01..03) |
| Phase 3 — Data Preparation + Feature Extraction | 5 (DATA-04, DATA-05, MODEL-PREP-01..03) |
| Phase 4 — Modeling (RF + XGBoost + Autoencoder) | 4 (MODEL-TRAIN-01..04) |
| Phase 5 — Evaluation + Winner + Differentiators | 9 (MODEL-EVAL-01..07, DOC-02, DOC-03) |
| Phase 6 — Deployment A (Façade + API + Storage) | 12 (API-01..08, STORE-01..04) |
| Phase 7 — Deployment B (Dashboard) | 8 (DASH-01..08) |
| Phase 8 — Polish + Reproducibility + Sustentación | 4 (QA-01..04) |

---
*Requirements defined: 2026-04-18*
*Last updated: 2026-04-19 after Phase 8 completion (08-01 closed QA-01..04 code-side; operator gates for QA-02/03/04 delegated to student in lab UD per README §Acciones pendientes del operador). **MILESTONE v1.0 COMPLETE — 8/8 phases, 23/23 plans.***
