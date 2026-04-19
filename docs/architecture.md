# Arquitectura del sistema — ProyectoRedes

**Fase:** 5 — DOC-03
**Última actualización:** 2026-04-19

Este documento describe la arquitectura de componentes del sistema
ProyectoRedes (IDS académico LAN/WLAN) tal como está implementada al cierre
de Fase 5. Complementa `docs/limitaciones.md` (DOC-02) y
`docs/model_metrics.md` (MODEL-EVAL-07).

## Flujo de datos upload → alerta

```mermaid
graph LR
    A[Usuario sube .pcap/CSV] --> B[Streamlit Dashboard]
    B --> C[API FastAPI POST /upload]
    C --> D[ids.features.flow_extractor<br/>NFStream 6.6.0]
    D --> E[ids.features.schema<br/>align_to_cicids_schema]
    E --> F[ids.features.segment<br/>add_segment LAN WLAN]
    F --> G[ids.preprocess pipeline<br/>MinMax + OneHot + SMOTE]
    G --> H[Modelo ganador<br/>data/models/winner.pkl]
    H --> I[ids.risk.scorer<br/>bajo medio alto critico]
    I --> J[SQLite data/ids.db<br/>tabla alerts WAL]
    J --> K[Dashboard Streamlit<br/>tabla coloreada]
    K --> L[st.download_button<br/>CSV export]
```

### Fallback ASCII (si mermaid no renderiza)

```
Usuario
  |
  v
[Streamlit Dashboard] --> st.file_uploader (.pcap / .csv)
  |
  v
[FastAPI /upload]  (httpx desde dashboard/api_client/IDSClient)
  |
  v
[ids.features.flow_extractor]  (NFStream → 80+ features CICIDS-aligned)
  |
  v
[ids.features.schema]  (align_to_cicids_schema)
  |
  v
[ids.features.segment]  (add_segment → "LAN" | "WLAN")
  |
  v
[ids.preprocess pipeline]  (imblearn.Pipeline: scaler + OHE + SMOTE
                            — SMOTE NO se aplica en predict)
  |
  v
[winner.pkl / winner.keras]  (RF | XGB | AE, bundle con metadata)
  |
  v
[ids.risk.scorer]  (label + confianza + tipo → bajo/medio/alto/critico)
  |
  v
[SQLite data/ids.db alerts]  (sqlite3 stdlib + PRAGMA journal_mode=WAL)
  |
  v
[Dashboard Alertas]  (tabla coloreada por nivel_riesgo)
  |
  v
[st.download_button CSV export]
```

## Componentes del paquete `ids`

| Submódulo | Responsabilidad | Fase origen |
|-----------|-----------------|-------------|
| `ids.config` | `SEED=42`, rutas `ROOT / DATA / DATA_MODELS / DATA_CICIDS / DATA_CAPTURES` | Phase 1 |
| `ids.risk.scorer` | `score(label, confidence, attack_type) → nivel_riesgo` puro, determinista | Phase 1 |
| `ids.eda` | `load_or_synth`, `drop_leakage_features`, `normalize_labels` (patrones Phase 2) | Phase 2 |
| `ids.preprocess` | `build_preprocess_pipeline` (imblearn), `stratified_split`, serialize | Phase 3 |
| `ids.features` | `flow_extractor` (NFStream), `schema` (align), `segment` (LAN/WLAN) | Phase 3 |
| `ids.models` | `train_rf`, `train_xgb`, `train_autoencoder`, `ModelBundle` + bundle I/O | Phase 4 |
| `ids.evaluation` | `evaluate_classifier`, `select_winner`, `evaluate_by_segment`, `evaluate_cross_dataset`, `compare_f1_paired_ttest` | **Phase 5 (este plan)** |
| `ids.inference` | `classify_flows(df) → List[AlertRecord]` — fachada única de predicción | Phase 6 |
| `ids.storage` | `sqlite3` raw + PRAGMA WAL + esquema alerts / events | Phase 6 |
| `ids.api` | FastAPI endpoints (`/health`, `/classify`, `/upload`, `/alerts`) | Phase 6 |
| `dashboard.api_client` | `IDSClient` via `httpx` — el dashboard NO importa `ids.inference` | Phase 7 |

## Decisiones arquitectónicas

1. **Fachada única de inferencia:** `classify_flows(df) → List[AlertRecord]`
   es el único punto de entrada para producir alertas. La API y el dashboard
   la consumen exclusivamente — no hay paths paralelos que tiendan a
   derivar. Evita que el API se vuelva "dead code" (el dashboard siempre
   va vía API, nunca vía import directo).

2. **`imblearn.Pipeline` en lugar de `sklearn.Pipeline`:** SMOTE vive dentro
   del pipeline, se aplica **solo durante `fit`**, se bypassa durante
   `predict`. El test set nunca ve SMOTE, blindando contra data leakage
   (PITFALLS §1 del plan global).

3. **Bundle con metadatos:** cada modelo serializado lleva `feature_names`,
   `sklearn_version` (o `keras.__version__`), `label_encoder`, `threshold`
   (solo AE), `cv_mean_f1`, `saved_at` (ISO-8601). Previene
   pickle-version-mismatch silencioso en demo day (PITFALLS §10). Contrato
   formal en `src/ids/models/bundle.py::ModelBundle`.

4. **Dashboard vía API, no import directo:** `dashboard/` importa solo
   `dashboard.api_client.IDSClient` (sobre `httpx`); nunca
   `from ids.inference import classify_flows`. Previene que el API se
   vuelva dead code y fuerza que los contratos HTTP sean los que
   el evaluador ve en Swagger UI.

5. **SQLite con WAL:** `PRAGMA journal_mode=WAL` habilitado al arrancar
   (`ids.storage.connect`) → API y dashboard pueden leer/escribir
   concurrentemente durante la demo sin bloqueos. `sqlite3` stdlib (no
   SQLAlchemy — overkill para 3-4 tablas académicas).

6. **Ganador selector lexicográfico:** `ids.evaluation.select_winner` aplica
   `sorted(models, key=lambda m: (m["f1"], -m["fpr"]), reverse=True)` —
   implementa el criterio paper §VI-E "mayor F1 con menor FPR" sin
   ponderaciones arbitrarias.

7. **SEED centralizado:** `ids.config.SEED = 42` → todas las fuentes de
   aleatoriedad (`stratified_split`, `SMOTE`, `RandomForest`, `XGBoost`,
   `Autoencoder`) heredan el mismo seed → reproducibilidad bit-a-bit
   entre corridas.

## Dependencias entre fases

```
Phase 1 (config + risk)  →  Phase 2 (EDA + eda helpers)
                         →  Phase 3 (preprocess + features)
                         →  Phase 4 (models + bundle)
                         →  Phase 5 (evaluation + winner.pkl)    ← este plan
                         →  Phase 6 (inference + API + storage)
                         →  Phase 7 (dashboard vía IDSClient)
                         →  Phase 8 (QA + empaquetado)
```

La flecha `winner.pkl → Phase 6` es el contrato que hace de esta fase un
gate crítico: Phase 6 no puede exponer `/classify` útil sin el bundle del
ganador.
