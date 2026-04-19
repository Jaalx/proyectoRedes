# Phase 3: Preparación de Datos y Extracción de Features - Context

**Gathered:** 2026-04-19
**Status:** Ready for planning
**Mode:** Auto-generated (discuss skipped via workflow.skip_discuss — autonomous chain)

<domain>
## Phase Boundary

Esta fase entrega CRISP-DM Fase 3 con blindaje estructural contra los dos pitfalls letales: SMOTE leakage y scaler leakage. Componentes:

1. **Pipeline de preparación** `imblearn.pipeline.Pipeline([MinMaxScaler, OneHot, SMOTE, passthrough])` serializable a `data/models/preprocess.pkl` con joblib
2. **Split 80/20 estratificado** (stratified train/test) que sucede ANTES de cualquier resampling
3. **Extractor NFStream 6.6** que produce features alineadas con CICIDS2017 desde `.pcap` arbitrarios
4. **Columna `segment ∈ {LAN, WLAN}`** inyectada al dataset (LAN para CICIDS2017, WLAN para capturas propias)
5. **Test de esquema** que confirma que las features extraídas de un `.pcap` son compatibles columna a columna con CICIDS2017

**No entrega:** entrenamiento (Phase 4), evaluación (Phase 5), API (Phase 6), dashboard (Phase 7).

</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion — autonomous chain

Todas las decisiones son discreción de Claude (discuss omitido, `workflow.skip_discuss=true`).

**Locked por proyecto (PROJECT.md / CLAUDE.md / Phase 1-2):**
- Python 3.11, `pandas==2.2.3`, `scikit-learn==1.8.0`, `imbalanced-learn==0.14.1`, `xgboost==3.2.0`, `nfstream==6.6.0`, `joblib==1.5.3` (ya pineados en Phase 1)
- Seeds=42 en split, SMOTE, RF, XGB, AE (SETUP-05; centralizado en `ids.config.SEED`)
- Spanish docstrings user-facing, English identifiers
- `pathlib.Path` cross-platform, no hardcoded separators
- Pattern de función pura (del risk scorer) aplica a helpers

**Decisiones concretas (Claude):**

### Estructura del submódulo `ids.preprocess`

```
src/ids/preprocess/
    __init__.py        # Re-exporta: build_preprocess_pipeline, serialize_pipeline, stratified_split
    pipeline.py        # build_preprocess_pipeline() → imblearn.Pipeline
    splits.py          # stratified_split(X, y, test_size=0.2, seed=42)
    serialization.py   # save_pipeline(pipeline, path), load_pipeline(path) con joblib
```

### Pipeline design

```python
# Pseudocódigo del pipeline
from imblearn.pipeline import Pipeline  # NO sklearn.pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder
from imblearn.over_sampling import SMOTE

pipe = Pipeline([
    ("scaler", MinMaxScaler()),          # numeric features
    ("encoder", OneHotEncoder(handle_unknown='ignore', sparse_output=False)),  # categorical (solo segment)
    ("resampler", SMOTE(random_state=42, k_neighbors=5)),  # solo afecta training
])
```

Nota: en producción la selección numeric vs categorical se hace con `ColumnTransformer` — el pipeline reflejará eso para que `handle_unknown='ignore'` proteja contra categorías no vistas en test.

### Estructura del submódulo `ids.features`

```
src/ids/features/
    __init__.py        # Re-exporta: extract_flows_from_pcap, align_to_cicids_schema, add_segment
    flow_extractor.py  # Wrapper NFStream → pandas DataFrame con schema alineado
    schema.py          # CICIDS2017_COLUMNS constant (lista canónica ~80 features)
    segment.py         # add_segment(df, segment: Literal["LAN", "WLAN"]) → df con columna 'segment'
```

### Gate autonomous execution sin dataset

Igual que Phase 2: los helpers deben funcionar con fixture sintético. Tests unitarios cubren:
- Pipeline construye sin errores (no necesita datos reales para instanciar)
- `save_pipeline` + `load_pipeline` round-trip (serialization)
- Schema alignment: feeding un `pcap` sintético (generado con scapy en fixture) produce un DataFrame con las columnas esperadas
- NFStream puede ser mockeado si el dev host no tiene NFStream instalado (nfstream tiene deps C que fallan en Python 3.14)

### Runtime test strategy

- Tests unitarios sobre helpers (siempre corren, skip graceful si deps faltan)
- Test de integración `test_pipeline_e2e.py` marcado `@pytest.mark.skip_if_no_pandas` o similar — ejecuta el pipeline completo sobre un fixture pequeño
- Test de NFStream: marcado `@pytest.mark.skip_if_no_nfstream` porque la lib tiene deps nativas

### Paper compliance

- Paper §VI-C Preparación → pipeline con MinMaxScaler + SMOTE documentado
- Tabla III del paper (features) → schema.py tiene constante con esos nombres exactos
- Arquitectura IV del paper (módulo "Preprocesamiento") → corresponde a `ids.preprocess`
- El segment split LAN/WLAN es la contribución diferenciadora del proyecto (paper Sección VI-E)

</decisions>

<canonical_refs>
## Canonical References

- `.planning/PROJECT.md`, `.planning/REQUIREMENTS.md` (MODEL-PREP-01/02/03, DATA-04, DATA-05)
- `.planning/ROADMAP.md` §Phase 3 (goal + success criteria)
- `.planning/research/STACK.md`, `.planning/research/PITFALLS.md` (pitfall #1 SMOTE leakage, #2 scaler leakage)
- `20202020028_EntregaNo3 (1).pdf` (paper IEEE §VI-C y Tabla III)
- `src/ids/config.py` (SEED, paths) — Phase 1
- `src/ids/eda/__init__.py` (load_or_synth, drop_leakage_features, LEAKAGE_FEATURES) — Phase 2

### Research a confirmar en Phase 3 RESEARCH.md

- NFStream 6.6 API: cómo se invoca `NFStreamer(source='file.pcap').to_pandas()`, qué columnas produce, cómo se alinea con CICIDS2017
- Schema CICIDS2017 canónico: lista de las ~80 columnas originales
- imblearn Pipeline vs sklearn Pipeline: importancia del wrapping (SMOTE es resampler, sklearn lo bypasses en predict)
- MinMaxScaler + OneHotEncoder + ColumnTransformer: cómo combinarlos correctamente

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets (Phase 1 + 2)
- `src/ids/config.py` — SEED=42, DATA_CICIDS path
- `src/ids/eda.LEAKAGE_FEATURES` — 7 columnas a excluir
- `src/ids/eda.drop_leakage_features` — función pura para aplicar
- `tests/` — patrón pytest + parametrize

### Established Patterns
- Pure functions preferidas; side effects solo en entry points
- TDD: RED → GREEN → DOCS por plan
- Commits `--no-verify` cuando hay paralelismo
- Coverage ≥95% branch

### Integration Points
- `ids.preprocess` consumido por Phase 4 (training) y Phase 6 (inference facade)
- `ids.features.extract_flows_from_pcap` consumido por Phase 2 (ya definido el contrato en `docs/capture_procedure.md`) y Phase 6 (API /upload)

</code_context>

<specifics>
## Specific Ideas

- **Test de esquema crítico** (MODEL-PREP-03): `tests/test_features_schema.py` debe generar un `.pcap` sintético en memoria (scapy), pasarlo por el extractor NFStream, y assertar columna-a-columna contra la constante `CICIDS2017_COLUMNS`.
- **Serialización con metadatos**: `save_pipeline()` guarda joblib dict `{"pipeline": pipe, "sklearn_version": "...", "feature_names": [...], "saved_at": "iso-date"}` para prevenir pickle-version-mismatch (PITFALLS §10).
- **SMOTE leakage test**: test específico que verifica que SMOTE se aplica SOLO en fit (train), no en predict. Easier de validar con imblearn.pipeline que bypasses resamplers correctamente.

</specifics>

<deferred>
## Deferred Ideas

- Entrenamiento de modelos (RF, XGB, AE) → Phase 4
- Feature selection cuantitativa (mutual info, RFE) → Phase 4 si el tiempo lo permite; de lo contrario queda fuera
- Evaluación cross-dataset LAN vs WLAN → Phase 5
- Inference facade → Phase 6

</deferred>

---

*Phase: 03-preparaci-n-de-datos-y-extracci-n-de-features*
*Context: 2026-04-19 — autonomous chain*
