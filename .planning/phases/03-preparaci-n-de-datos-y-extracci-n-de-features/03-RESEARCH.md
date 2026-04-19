# Phase 3: Preparación de Datos y Extracción de Features — Research

**Researched:** 2026-04-19
**Domain:** Data preparation + feature extraction (CRISP-DM Fase 3) — `imblearn.Pipeline`, NFStream 6.6 → CICIDS2017 schema alignment, joblib serialization, stratified split
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Proyecto (PROJECT.md / CLAUDE.md / Phase 1-2):**
- Python 3.11; `pandas==2.2.3`, `scikit-learn==1.8.0`, `imbalanced-learn==0.14.1`, `nfstream==6.6.0`, `joblib==1.5.3`, `scapy==2.7.0` (pineados Phase 1)
- Seeds=42 en split/SMOTE/RF/XGB/AE (SETUP-05, centralizado en `ids.config.SEED`)
- Spanish docstrings user-facing, English identifiers; `pathlib.Path` cross-platform; función pura pattern del risk scorer

**Estructura módulos (CONTEXT.md):**
```
src/ids/preprocess/
    __init__.py        # re-exports build_preprocess_pipeline, stratified_split, save_pipeline, load_pipeline
    pipeline.py        # build_preprocess_pipeline() → imblearn.Pipeline
    splits.py          # stratified_split(X, y, test_size=0.2, seed=42)
    serialization.py   # save_pipeline, load_pipeline (joblib bundle)

src/ids/features/
    __init__.py        # re-exports extract_flows_from_pcap, add_segment, align_to_cicids_schema, CICIDS2017_COLUMNS
    flow_extractor.py  # NFStream wrapper → schema-aligned DataFrame
    schema.py          # CICIDS2017_COLUMNS + NFSTREAM_TO_CICIDS + align_to_cicids_schema()
    segment.py         # add_segment(df, "LAN"|"WLAN")
```

**Pipeline design:** `imblearn.pipeline.Pipeline` (NO sklearn); pasos MinMaxScaler → OneHotEncoder(`handle_unknown='ignore'`, `sparse_output=False`) → SMOTE(random_state=42, k_neighbors=5); ColumnTransformer para selección numeric vs categorical (solo `segment` es categorical).

**Test strategy:** unit tests sobre helpers (skip graceful si deps faltan); `test_pipeline_e2e.py` con fixture pequeño; NFStream tests marcados `@pytest.mark.skip_if_no_nfstream` (deps C); fixture `.pcap` sintético con scapy.

### Claude's Discretion

Decisiones tácticas (nombres internos, estructura tests, mock vs real NFStream, bundle keys) son libres bajo el paraguas locked.

### Deferred Ideas (OUT OF SCOPE)

- Entrenamiento RF/XGB/AE → Phase 4
- Feature selection cuantitativa → Phase 4 si tiempo permite
- Evaluación cross-dataset LAN/WLAN → Phase 5
- Inference facade `classify_flows` → Phase 6
- Autoencoder threshold methodology → Phase 4
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DATA-04 | `src/ids/features/flow_extractor.py` extrae features de `.pcap` con NFStream, esquema CICIDS2017 | § NFStream 6.6 API + § CICIDS2017 Schema + § Alignment Table |
| DATA-05 | Columna `segment ∈ {LAN, WLAN}` en cada flujo | § Segment Injection Pattern |
| MODEL-PREP-01 | `imblearn.Pipeline([MinMax, OneHot, SMOTE])` con split 80/20 estratificado ANTES del resampling | § Pipeline Construction + § Stratified Split + § Pitfall 1 (SMOTE leakage) |
| MODEL-PREP-02 | Pipeline serializable a `data/models/preprocess.pkl` con `joblib.dump` / `joblib.load` sin errores | § Serialization with Metadata Bundle |
| MODEL-PREP-03 | Test de esquema confirma compatibilidad columna-a-columna NFStream → CICIDS2017 | § Schema Parity Test + § Synthetic .pcap Fixture |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Versiones pineadas: `pandas==2.2.3`, `scikit-learn==1.8.0`, `imbalanced-learn==0.14.1`, `nfstream==6.6.0`, `joblib==1.5.3`, `scapy==2.7.0`
- **NO pandas 3.x** (breaking changes silenciosos); **NO `sklearn.pipeline.Pipeline` con SMOTE** (bypass silencioso); **NO SQLAlchemy** en Phase 3
- Docstrings español, identifiers inglés; `pathlib.Path` siempre
- GSD workflow: los cambios deben ir por un comando GSD; este research es input para `/gsd-plan-phase`

## Summary

Phase 3 entrega el blindaje contra los pitfalls letales §1-§2 de PITFALLS.md (SMOTE + scaler leakage). Contrato ejecutable: 4 artefactos importables + 1 test de esquema.

1. `ids.preprocess.build_preprocess_pipeline()` → `imblearn.Pipeline` con `ColumnTransformer` (MinMaxScaler numéricas + OneHotEncoder `segment`) + `SMOTE(random_state=42)`.
2. `ids.preprocess.stratified_split(X, y, test_size=0.2, seed=42)` — wrapper determinístico sobre `train_test_split(stratify=y)`.
3. `ids.preprocess.save_pipeline / load_pipeline` — joblib bundle dict `{pipeline, sklearn_version, feature_names, saved_at}` (PITFALLS §10).
4. `ids.features.extract_flows_from_pcap(path)` → `pd.DataFrame` alineado CICIDS2017 (NFStream `statistical_analysis=True` + rename + derivaciones + fill-zero para unmapped).
5. `ids.features.add_segment(df, "LAN"|"WLAN")` — column assignment (DATA-05).

**Primary recommendation:** Implementar en 3 plans (§ Plan Decomposition): preprocess, features, integration. Los dos primeros paralelizables en Wave 1; el e2e depende de ambos en Wave 2. Todo debe funcionar **sin dataset real y sin NFStream instalado** (dev host Python 3.14 falla en deps C) — `skip_if_no_nfstream` marker cubre ese gap.

## Architectural Responsibility Map

| Capability | Primary Tier | Rationale |
|------------|-------------|-----------|
| Flow feature extraction desde `.pcap` | Library (`ids.features.flow_extractor`) | Pure wrapper; CPU-bound I/O; sin DB/API/UI |
| Schema alignment CICIDS2017 ↔ NFStream | Library (`ids.features.schema`) | Constante + rename dict + derivaciones — lógica pura |
| Segment injection | Library (`ids.features.segment`) | `df.assign` puro |
| Preprocessing pipeline | Library (`ids.preprocess.pipeline`) | Objeto sklearn-compat instanciable sin datos |
| Stratified split | Library (`ids.preprocess.splits`) | Wrapper sobre sklearn determinístico |
| Pipeline serialization | Library (`ids.preprocess.serialization`) + filesystem | Write-through a `DATA_MODELS / "preprocess.pkl"` |

Toda Phase 3 vive en `src/ids/` como helpers puros. No hay tiers frontend/API/DB.

## Standard Stack

### Core

| Library | Version | Purpose | Source |
|---------|---------|---------|--------|
| pandas | 2.2.3 | DataFrame ops | [VERIFIED: requirements.txt] evita pandas 3.x breaking |
| scikit-learn | 1.8.0 | `MinMaxScaler`, `OneHotEncoder`, `ColumnTransformer`, `train_test_split` | [VERIFIED: requirements.txt] |
| imbalanced-learn | 0.14.1 | `imblearn.pipeline.Pipeline`, `SMOTE` | [VERIFIED: requirements.txt] única forma correcta con resamplers |
| numpy | 2.2–2.5 | transitivo | [VERIFIED: requirements.txt] |
| joblib | 1.5.3 | serialización pipeline + bundle | [VERIFIED: requirements.txt] estándar sklearn |
| nfstream | 6.6.0 | `.pcap` → DataFrame flujos | [VERIFIED: requirements.txt + nfstream.org/docs/api] |
| scapy | 2.7.0 | fixture `.pcap` sintético | [VERIFIED: requirements.txt] |
| pytest | 8.3.5 | test runner (dev-only) | [CITED: CLAUDE.md] pin 8.x |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `imblearn.pipeline.Pipeline` | `sklearn.pipeline.Pipeline` | **NEVER** — silently bypasses `fit_resample` en CV (PITFALLS §1) |
| `joblib.dump(pipeline, path)` | `joblib.dump({...bundle...}, path)` | Bundle previene pickle-version-mismatch (PITFALLS §10) — **use bundle** |
| NFStream 6.6 | CICFlowMeter Python port (`hieulw/cicflowmeter`) | NFStream más mantenido, pip-installable; CICFlowMeter requiere Java o port stale |
| NFStream + scapy | PyShark | PyShark última release 2023 + requiere tshark en PATH (rompe "pip install + run") |
| `pd.get_dummies(df['segment'])` fuera pipeline | `OneHotEncoder` stateful dentro pipeline | Encoder debe serializarse con pipeline — `get_dummies` no |

**Installation:** todo ya en `requirements.txt`. `pip check` verificar.

## NFStream 6.6 API [CITED: nfstream.org/docs/api]

```python
NFStreamer(
    source="file.pcap",               # DEBE ser str, no Path — usar str(path) siempre
    decode_tunnels=True,
    statistical_analysis=False,       # ⚠️ DEBE SER True para CICIDS2017 parity
    n_dissections=20,                 # 0 para desactivar DPI L7 (más rápido)
    idle_timeout=120,
    active_timeout=1800,
    # ... otros kwargs con defaults sensatos
)
df = streamer.to_pandas(columns_to_anonymize=[])
```

### Columnas producidas [CITED: nfstream.org/docs/api]

**Core (28 cols, siempre presentes):**
`id`, `expiration_id`, `src_ip`, `src_mac`, `src_oui`, `src_port`, `dst_ip`, `dst_mac`, `dst_oui`, `dst_port`, `protocol`, `ip_version`, `vlan_id`, `bidirectional_first_seen_ms`, `bidirectional_last_seen_ms`, `bidirectional_duration_ms`, `bidirectional_packets`, `bidirectional_bytes`, `src2dst_{first_seen,last_seen,duration}_ms`, `src2dst_packets`, `src2dst_bytes`, `dst2src_{first_seen,last_seen,duration}_ms`, `dst2src_packets`, `dst2src_bytes`

**Statistical (48 extra, con `statistical_analysis=True`):**
- Packet size (12): `{bidirectional,src2dst,dst2src}_{min,mean,stddev,max}_ps`
- Inter-arrival time (12): `{bidirectional,src2dst,dst2src}_{min,mean,stddev,max}_piat_ms`
- TCP flags (24): `{bidirectional,src2dst,dst2src}_{syn,cwr,ece,urg,ack,psh,rst,fin}_packets`

**Total con statistical=True: ~76 columnas** — suficiente para mapear 79-column CICIDS2017.

## CICIDS2017 Canonical Schema

79 columnas canónicas (78 features + Label) en orden oficial UNB. Fuentes: Sharafaldin 2018, Engelen WTMC 2021, github.com/noushinpervez/Intrusion-Detection-CICIDS2017, github.com/zhang-hongpo/SGM-CNN. [VERIFIED: múltiples fuentes concuerdan]

```python
# src/ids/features/schema.py
CICIDS2017_COLUMNS: tuple[str, ...] = (
    # ---- Identificadores (7 leakage cols DROPPED en Phase 2 — NO aparecen aquí) ----
    # Flow ID, Source IP, Source Port, Destination IP, Timestamp, Fwd Header Length.1
    # excluidos por LEAKAGE_FEATURES. Destination Port sí aparece abajo pero también
    # se droppea por LEAKAGE_FEATURES post-Phase-2 → dataset final: 71 features + Label.
    "Destination Port",
    "Flow Duration",
    "Total Fwd Packets", "Total Backward Packets",
    "Total Length of Fwd Packets", "Total Length of Bwd Packets",
    "Fwd Packet Length Max", "Fwd Packet Length Min", "Fwd Packet Length Mean", "Fwd Packet Length Std",
    "Bwd Packet Length Max", "Bwd Packet Length Min", "Bwd Packet Length Mean", "Bwd Packet Length Std",
    "Flow Bytes/s", "Flow Packets/s",
    "Flow IAT Mean", "Flow IAT Std", "Flow IAT Max", "Flow IAT Min",
    "Fwd IAT Total", "Fwd IAT Mean", "Fwd IAT Std", "Fwd IAT Max", "Fwd IAT Min",
    "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std", "Bwd IAT Max", "Bwd IAT Min",
    "Fwd PSH Flags", "Bwd PSH Flags", "Fwd URG Flags", "Bwd URG Flags",
    "Fwd Header Length", "Bwd Header Length",
    "Fwd Packets/s", "Bwd Packets/s",
    "Min Packet Length", "Max Packet Length", "Packet Length Mean", "Packet Length Std", "Packet Length Variance",
    "FIN Flag Count", "SYN Flag Count", "RST Flag Count", "PSH Flag Count",
    "ACK Flag Count", "URG Flag Count", "CWE Flag Count", "ECE Flag Count",
    "Down/Up Ratio", "Average Packet Size",
    "Avg Fwd Segment Size", "Avg Bwd Segment Size",
    "Fwd Avg Bytes/Bulk", "Fwd Avg Packets/Bulk", "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk", "Bwd Avg Packets/Bulk", "Bwd Avg Bulk Rate",
    "Subflow Fwd Packets", "Subflow Fwd Bytes", "Subflow Bwd Packets", "Subflow Bwd Bytes",
    "Init_Win_bytes_forward", "Init_Win_bytes_backward",
    "act_data_pkt_fwd", "min_seg_size_forward",
    "Active Mean", "Active Std", "Active Max", "Active Min",
    "Idle Mean", "Idle Std", "Idle Max", "Idle Min",
    "Label",
)
# Total: 79 columnas. Post-leakage-drop (Phase 2) → 71 features + Label.
```

## NFStream → CICIDS2017 Alignment

Contrato que `align_to_cicids_schema(df)` implementa. Columnas sin equivalente NFStream se emiten con `0` y se documentan como limitación en DOC-02 (Phase 5).

| CICIDS2017 | NFStream (statistical) | Cómo derivar |
|------------|------------------------|--------------|
| `Destination Port` | `dst_port` | rename directo |
| `Flow Duration` | `bidirectional_duration_ms` | rename (ms en ambos) |
| `Total Fwd Packets` | `src2dst_packets` | rename |
| `Total Backward Packets` | `dst2src_packets` | rename |
| `Total Length of Fwd Packets` | `src2dst_bytes` | rename |
| `Total Length of Bwd Packets` | `dst2src_bytes` | rename |
| `Fwd Packet Length {Max,Min,Mean,Std}` | `src2dst_{max,min,mean,stddev}_ps` | rename |
| `Bwd Packet Length {Max,Min,Mean,Std}` | `dst2src_{max,min,mean,stddev}_ps` | rename |
| `Flow Bytes/s` | `bidirectional_bytes / bidirectional_duration_ms * 1000` | derivado; guard `/0` (Inf bug — PITFALLS §4) |
| `Flow Packets/s` | `bidirectional_packets / bidirectional_duration_ms * 1000` | derivado |
| `Flow IAT {Max,Min,Mean,Std}` | `bidirectional_{max,min,mean,stddev}_piat_ms` | rename |
| `Fwd IAT Total` | `src2dst_duration_ms` | aprox (CICFlowMeter suma IATs; NFStream da duración) |
| `Fwd IAT {Max,Min,Mean,Std}` | `src2dst_{max,min,mean,stddev}_piat_ms` | rename |
| `Bwd IAT Total` | `dst2src_duration_ms` | aprox |
| `Bwd IAT {Max,Min,Mean,Std}` | `dst2src_{max,min,mean,stddev}_piat_ms` | rename |
| `Fwd PSH Flags` | `src2dst_psh_packets` | rename |
| `Bwd PSH Flags` | `dst2src_psh_packets` | rename |
| `Fwd URG Flags` | `src2dst_urg_packets` | rename |
| `Bwd URG Flags` | `dst2src_urg_packets` | rename |
| `Fwd Header Length`, `Bwd Header Length` | N/A | **emit 0** (limitación) |
| `Fwd Packets/s` | `src2dst_packets / bidirectional_duration_ms * 1000` | derivado |
| `Bwd Packets/s` | `dst2src_packets / bidirectional_duration_ms * 1000` | derivado |
| `Min/Max Packet Length` | `bidirectional_{min,max}_ps` | rename |
| `Packet Length {Mean,Std}` | `bidirectional_{mean,stddev}_ps` | rename |
| `Packet Length Variance` | `bidirectional_stddev_ps ** 2` | derivado |
| `{FIN,SYN,RST,PSH,ACK,URG} Flag Count` | `bidirectional_{fin,syn,rst,psh,ack,urg}_packets` | rename |
| `CWE Flag Count`, `ECE Flag Count` | `bidirectional_{cwr,ece}_packets` | rename (CICIDS2017 "CWE" = typo por "CWR") |
| `Down/Up Ratio` | `dst2src_packets / src2dst_packets` | derivado; guard `/0` |
| `Average Packet Size` | `bidirectional_bytes / bidirectional_packets` | derivado |
| `Avg Fwd Segment Size` | `src2dst_bytes / src2dst_packets` | derivado |
| `Avg Bwd Segment Size` | `dst2src_bytes / dst2src_packets` | derivado |
| Bulk metrics (6 cols) | N/A | **emit 0** — limitación |
| Subflow metrics (4 cols) | N/A directo | **emit 0** — limitación |
| `Init_Win_bytes_{forward,backward}` | N/A | **emit 0** — limitación |
| `act_data_pkt_fwd`, `min_seg_size_forward` | N/A | **emit 0** — limitación |
| `Active/Idle {Mean,Std,Max,Min}` (8 cols) | N/A | **emit 0** — limitación |

**Conclusión:** ~50 features rename directo, ~20 derivadas, ~15 fill-zero (limitación). El extractor debe emitir exactamente las 71 features (post-leakage) + `segment` (Label lo añade el caller) en orden canónico — crítico para evitar `sklearn` feature-name-mismatch errors en Phase 4/6.

## Architecture Patterns

### Data Flow

```
notebooks/02_preparation.ipynb
    │
    ▼
ids.eda.load_or_synth ──► CICIDS2017 DataFrame (Phase 2 helper)
    │
    ▼
ids.eda.drop_leakage_features ──► 71 features + Label
    │
    ▼
ids.features.add_segment(df, "LAN") ──► + 'segment' col
    │  (alt path: ids.features.extract_flows_from_pcap(path) + add_segment("WLAN"))
    ▼
ids.preprocess.stratified_split(X, y, 0.2, seed=42)
    │
    ▼  SPLIT FIRST, ALWAYS
(X_train, X_test, y_train, y_test)
    │
    ▼
ids.preprocess.build_preprocess_pipeline()
    │
    ├── ColumnTransformer
    │     ├── MinMaxScaler  (numeric features)
    │     └── OneHotEncoder (segment)
    └── SMOTE(random_state=42, k_neighbors=5)
    │
    ▼  pipe.fit_resample(X_train, y_train) → (X_train_res, y_train_res)
    │
    ▼
ids.preprocess.save_pipeline(pipe, DATA_MODELS/"preprocess.pkl", feature_names)
    │
    ▼
joblib bundle {pipeline, sklearn_version, feature_names, saved_at}
    │
    ▼  consumido por Phase 4 (training) + Phase 6 (inference)
```

### Pattern 1: Pipeline Construction with ColumnTransformer

```python
# src/ids/preprocess/pipeline.py
"""Pipeline de preparación CRISP-DM Fase 3 (MODEL-PREP-01).

Blindaje: SMOTE leakage (PITFALLS §1) resuelto por imblearn.pipeline.Pipeline.
Scaler leakage (PITFALLS §2) resuelto por fit_transform dentro del pipeline.
"""
from __future__ import annotations
from imblearn.pipeline import Pipeline  # NO sklearn.pipeline
from imblearn.over_sampling import SMOTE
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder
from ids.config import SEED


def build_preprocess_pipeline(
    numeric_features: list[str],
    categorical_features: list[str] | None = None,
) -> Pipeline:
    """Construye el pipeline MinMax+OneHot+SMOTE (MODEL-PREP-01).

    Args:
        numeric_features: columnas numéricas (71 features post-leakage).
        categorical_features: default ["segment"].

    Returns:
        imblearn.Pipeline con 2 pasos: preprocessor + smote.
    """
    if categorical_features is None:
        categorical_features = ["segment"]
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", MinMaxScaler(), numeric_features),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False),
             categorical_features),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )
    return Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("smote", SMOTE(random_state=SEED, k_neighbors=5)),
    ])
```

**Nota:** `imblearn.Pipeline` expone `fit_resample(X, y)` — punto donde SMOTE ejecuta. En `predict`/`transform`, los pasos resampler son **silenciosamente omitidos** (correcto), por lo que scaler/encoder se aplican a `X_test` sin leakage.

### Pattern 2: Stratified Split (PRE-resampling)

```python
# src/ids/preprocess/splits.py
from __future__ import annotations
from typing import Tuple
import pandas as pd
from sklearn.model_selection import train_test_split
from ids.config import SEED


def stratified_split(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.2,
    seed: int = SEED,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Split 80/20 estratificado ANTES de cualquier resampling (MODEL-PREP-01).

    Preserva proporción de clases — crítico en CICIDS2017 (BENIGN ~80%,
    Infiltration <0.01%). random_state=seed → reproducibilidad exacta (SETUP-05).

    El test set NO ve SMOTE jamás.
    """
    return train_test_split(
        X, y,
        test_size=test_size,
        stratify=y,
        random_state=seed,
        shuffle=True,
    )
```

**Gate (Success Criteria #2):** el notebook debe ejecutar `stratified_split` **antes** de cualquier `fit_resample`. Celda de assert al final:

```python
import imblearn.pipeline
assert isinstance(pipeline, imblearn.pipeline.Pipeline), \
    "DEBE ser imblearn.Pipeline, no sklearn.Pipeline (PITFALLS §1)"
assert pipeline.steps[0][0] == "preprocessor"
assert pipeline.steps[1][0] == "smote"
assert len(X_test) == int(len(X) * 0.2)  # test set intacto
```

### Pattern 3: Serialization with Metadata Bundle

```python
# src/ids/preprocess/serialization.py
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import joblib
import sklearn


def save_pipeline(pipeline: Any, path: Path, feature_names: list[str]) -> None:
    """Serializa pipeline + metadatos (MODEL-PREP-02 + PITFALLS §10).

    Bundle dict previene pickle-version-mismatch. Si el evaluador carga en
    venv con sklearn diferente, el check `bundle['sklearn_version'] != sklearn.__version__`
    es explícito en lugar de silently broken.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "pipeline": pipeline,
        "sklearn_version": sklearn.__version__,
        "feature_names": list(feature_names),
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(bundle, path)


def load_pipeline(path: Path) -> dict:
    """Carga el bundle (MODEL-PREP-02)."""
    bundle = joblib.load(path)
    if not isinstance(bundle, dict) or "pipeline" not in bundle:
        raise ValueError(
            f"Expected bundle dict with key 'pipeline', got {type(bundle).__name__}. "
            "Archivo obsoleto — re-serializar con save_pipeline()."
        )
    return bundle
```

### Pattern 4: Flow Extractor

```python
# src/ids/features/flow_extractor.py
"""NFStream wrapper → DataFrame CICIDS2017-aligned (DATA-04).

Lazy import: NFStream tiene deps C que fallan en Python 3.14 dev host.
"""
from __future__ import annotations
from pathlib import Path
import pandas as pd
from ids.features.schema import align_to_cicids_schema


def extract_flows_from_pcap(path: Path) -> pd.DataFrame:
    """Extrae flujos de .pcap alineados con CICIDS2017.

    Args:
        path: ruta al .pcap (debe existir).

    Returns:
        DataFrame con `CICIDS2017_COLUMNS` menos Label (caller lo añade).
        Columnas sin equivalente NFStream directo emiten 0.

    Raises:
        FileNotFoundError si path no existe.
        ImportError si nfstream no instalado (permite test skipear).
    """
    if not path.exists():
        raise FileNotFoundError(f"pcap not found: {path}")

    from nfstream import NFStreamer  # lazy — permite import sin nfstream

    streamer = NFStreamer(
        source=str(path),              # str, no Path
        statistical_analysis=True,     # requerido para *_ps, *_piat_ms
        n_dissections=0,               # sin DPI L7 → más rápido
        idle_timeout=120,
        active_timeout=1800,
    )
    raw_df = streamer.to_pandas(columns_to_anonymize=[])
    return align_to_cicids_schema(raw_df)
```

### Pattern 5: Segment Column Injection

```python
# src/ids/features/segment.py
from __future__ import annotations
from typing import Literal
import pandas as pd


def add_segment(df: pd.DataFrame, segment: Literal["LAN", "WLAN"]) -> pd.DataFrame:
    """Añade columna 'segment' con valor constante (DATA-05).

    No muta input (retorna copia via df.assign). Idempotente.
    Literal strict: type checker prohibe otros valores.
    """
    return df.assign(segment=segment)
```

**Decisión `df.assign` vs `ColumnTransformer passthrough`:** `df.assign(segment="LAN")` es correcto — segment es feature **producida por el loader/extractor**, no transformación aplicable a cualquier fila. El `ColumnTransformer` del pipeline la recibe como input categorical normal y le aplica `OneHotEncoder`. No mezclar responsabilidades.

### Anti-Patterns to Avoid

- `sklearn.pipeline.Pipeline` con SMOTE — bypass silencioso del resampler [CITED: imblearn common_pitfalls]
- SMOTE antes del split — leakage catastrófico (PITFALLS §1)
- `MinMaxScaler().fit_transform(X_all)` antes del split — leakage secundario (PITFALLS §2)
- `joblib.dump(pipeline, path)` sin bundle — pickle-version-mismatch en demo day (PITFALLS §10)
- Hardcodear `/` o `\\` en rutas — CLAUDE.md prohíbe; usar `pathlib.Path` + `ids.config.DATA_MODELS`
- Importar `nfstream` at module top-level — rompe `import ids.features` en dev host Python 3.14
- `pd.get_dummies` fuera del pipeline — encoder stateful debe serializarse con el pipeline
- Reordenar columnas al cargar — pipeline espera orden de `bundle['feature_names']`

## Don't Hand-Roll

| Problem | Don't Build | Use Instead |
|---------|-------------|-------------|
| SMOTE en CV | Loop manual con `SMOTE().fit_resample` por fold | `imblearn.Pipeline` dentro de `cross_val_score` |
| Stratified split | `np.random.permutation` + bucketing | `train_test_split(stratify=y, random_state=42)` |
| MinMax scaling | `(x - x.min()) / (x.max() - x.min())` | `MinMaxScaler` (stateful, serializable) |
| OneHotEncoder | `pd.get_dummies` | `OneHotEncoder(handle_unknown='ignore')` |
| Flow extraction | Parsear TCP/IP con socket + struct | `nfstream.NFStreamer` |
| Pcap para test | Hex-encode paquetes | `scapy.Ether/IP/TCP` + `scapy.wrpcap` |
| Joblib vs pickle | `pickle.dump` | `joblib.dump(bundle, path)` |

**Key insight:** Lo único hand-rolled en Phase 3 es el **mapeo NFStream → CICIDS2017** (rename dict + derivaciones aritméticas). Todo lo demás son wrappers delgados sobre primitivas de librería.

## Runtime State Inventory

Phase 3 es **greenfield** (módulos nuevos). No hay state inventory a revisar.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None | — |
| Live service config | None | — |
| OS-registered state | None | — |
| Secrets/env vars | None | — |
| Build artifacts | `src/ids.egg-info/` existe; añadirá nuevos submódulos `preprocess/` + `features/` al import path | Python importa directo desde src-layout; reinstall opcional |

## Common Pitfalls

### Pitfall 1: SMOTE antes del split [CITED: PITFALLS.md §1]

**Letalidad alta.** F1 rare classes reportado > 0.95 → realidad 50-70%. Split SIEMPRE primero; SMOTE dentro de `imblearn.Pipeline` entrenado solo en `X_train`. Warning signs: test set con misma cardinalidad por clase que train.

### Pitfall 2: Scaler leakage [CITED: PITFALLS.md §2]

`MinMaxScaler().fit_transform(X_all)` antes del split filtra min/max. Fix: scaler dentro del pipeline — `pipe.fit_resample(X_train, y_train)` lo entrena solo en train.

### Pitfall 3: `sklearn.Pipeline` con SMOTE

Funciona técnicamente pero `cross_val_score` no ejecuta `fit_resample` en los folds — leakage invisible. Usar `imblearn.pipeline.Pipeline` (drop-in).

### Pitfall 4: NFStream no instalable en Python 3.14 dev host [ASSUMED, requires verify]

Dev host del autor es Python 3.14; NFStream 6.6 wheels prebuilt son 3.9-3.13. Mitigación: lazy import + `@pytest.mark.skip_if_no_nfstream`.

```python
# tests/conftest.py
import pytest

def _has_nfstream() -> bool:
    try:
        import nfstream  # noqa: F401
        return True
    except ImportError:
        return False

skip_if_no_nfstream = pytest.mark.skipif(
    not _has_nfstream(), reason="nfstream C deps not available on this host"
)
```

### Pitfall 5: Feature-name mismatch training ↔ inference [CITED: PITFALLS.md §14]

`pipeline.fit(X_train)` memoriza `feature_names_in_` en orden. Inference con columnas en orden diferente → `UserWarning` o valores swapeados silenciosamente. Fix: guardar `feature_names` en bundle; caller debe `X = X[bundle['feature_names']]` antes de `transform`.

### Pitfall 6: Flow Bytes/s produce Inf cuando Flow Duration == 0 [CITED: PITFALLS.md §4]

CICFlowMeter bug heredado; NFStream `bidirectional_duration_ms == 0` en flujos 1-paquete. Fix: en `align_to_cicids_schema`, wrap division con `.where(denom != 0, 0)` o `np.divide(..., where=denom!=0)`.

### Pitfall 7: OneHotEncoder `handle_unknown='error'` rompe en test

Si un `.pcap` de inference produce `segment` no visto en training, `transform` lanza. Fix: `handle_unknown='ignore'` — columns unseen emiten all-zeros.

## Code Examples

### Synthetic `.pcap` Fixture (scapy)

```python
# tests/fixtures/__init__.py
"""Fixture generator para Phase 3 tests (MODEL-PREP-03)."""
from __future__ import annotations
from pathlib import Path
from scapy.all import Ether, IP, TCP, wrpcap


def generate_synthetic_pcap(path: Path, n_packets: int = 20) -> Path:
    """Genera .pcap con N paquetes TCP/IP bidirectionales.

    IPs 10.0.0.1 ↔ 10.0.0.2 → 1-2 flujos válidos para NFStream.
    Suficiente para test de esquema, NO para test de distribución.
    """
    packets = []
    for i in range(n_packets):
        direction = i % 2
        src_ip, dst_ip = ("10.0.0.1", "10.0.0.2") if direction == 0 else ("10.0.0.2", "10.0.0.1")
        src_port, dst_port = (45678, 80) if direction == 0 else (80, 45678)
        pkt = (
            Ether(src="00:11:22:33:44:55", dst="66:77:88:99:aa:bb")
            / IP(src=src_ip, dst=dst_ip)
            / TCP(sport=src_port, dport=dst_port, flags="PA",
                  seq=i * 100, ack=(i + 1) * 100)
            / ("X" * 40)
        )
        packets.append(pkt)
    wrpcap(str(path), packets)
    return path
```

### Schema Parity Test (MODEL-PREP-03)

```python
# tests/test_features_schema.py
from pathlib import Path
import pytest
from ids.features import CICIDS2017_COLUMNS, extract_flows_from_pcap
from tests.fixtures import generate_synthetic_pcap
from tests.conftest import skip_if_no_nfstream


@skip_if_no_nfstream
def test_schema_parity(tmp_path: Path) -> None:
    """Features extraídas de .pcap son CICIDS2017-compatibles columna-a-columna."""
    pcap_path = generate_synthetic_pcap(tmp_path / "syn.pcap", n_packets=20)
    df = extract_flows_from_pcap(pcap_path)

    # Label lo añade el caller (notebook / loader) — no el extractor.
    expected = [c for c in CICIDS2017_COLUMNS if c != "Label"]
    assert list(df.columns) == expected, (
        f"mismatch: extra={set(df.columns) - set(expected)}, "
        f"missing={set(expected) - set(df.columns)}"
    )
    assert len(df) >= 1, "scapy synthetic pcap should produce >= 1 flow"
```

### Save/Load Round-Trip (MODEL-PREP-02)

```python
# tests/test_preprocess_serialization.py
from pathlib import Path
import pandas as pd
from ids.preprocess import build_preprocess_pipeline, load_pipeline, save_pipeline


def test_save_load_round_trip(tmp_path: Path) -> None:
    numeric = ["a", "b", "c"]
    pipe = build_preprocess_pipeline(numeric_features=numeric, categorical_features=["segment"])
    out = tmp_path / "preprocess.pkl"

    save_pipeline(pipe, out, feature_names=numeric + ["segment"])
    assert out.exists()

    bundle = load_pipeline(out)
    assert "pipeline" in bundle
    assert "sklearn_version" in bundle
    assert "feature_names" in bundle
    assert bundle["feature_names"] == numeric + ["segment"]
```

### E2E Integration (Plan 03-03)

```python
# tests/test_pipeline_e2e.py
from pathlib import Path
import numpy as np
import pandas as pd
from ids.config import SEED
from ids.features import add_segment
from ids.preprocess import (
    build_preprocess_pipeline, load_pipeline, save_pipeline, stratified_split,
)


def test_pipeline_e2e(tmp_path: Path) -> None:
    rng = np.random.default_rng(SEED)
    # Synthetic: 500 rows, 3 numeric, imbalanced 80/20
    df = pd.DataFrame({
        "feat_a": rng.normal(0, 1, 500),
        "feat_b": rng.uniform(0, 100, 500),
        "feat_c": rng.integers(0, 10, 500),
        "Label": ["BENIGN"] * 400 + ["DoS"] * 100,
    })
    df = add_segment(df, "LAN")
    X, y = df.drop(columns=["Label"]), df["Label"]

    X_train, X_test, y_train, y_test = stratified_split(X, y, test_size=0.2, seed=SEED)
    numeric = ["feat_a", "feat_b", "feat_c"]
    pipe = build_preprocess_pipeline(numeric_features=numeric, categorical_features=["segment"])
    X_res, y_res = pipe.fit_resample(X_train, y_train)

    # SMOTE balanceó train
    assert (y_res == "DoS").sum() == (y_res == "BENIGN").sum()
    # Test set intacto
    assert len(X_test) == 100

    # Round-trip via joblib
    out = tmp_path / "preprocess.pkl"
    save_pipeline(pipe, out, feature_names=list(X_train.columns))
    bundle = load_pipeline(out)
    X_test_transformed = bundle["pipeline"].transform(X_test)
    assert X_test_transformed.shape[0] == 100  # transform no resamplea
```

## State of the Art

| Old | Current | When Changed |
|-----|---------|--------------|
| `sklearn.Pipeline([scaler, smote, clf])` | `imblearn.Pipeline([scaler, smote, clf])` | imblearn 0.4+ (2018) |
| `pickle.dump(pipeline, f)` | `joblib.dump({bundle}, path)` | sklearn 0.20+ recommendation |
| `OneHotEncoder(sparse=True)` | `OneHotEncoder(sparse_output=True)` | sklearn 1.2+ rename |
| CICFlowMeter Java | NFStream 6.6 Python-native | 2021+ IDS research |

**Deprecated:** `sparse=` kwarg, `.h5` Keras format (flag for Phase 4), `pd.get_dummies` dentro del pipeline.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | CICIDS2017 tiene 79 columnas en el orden documentado | § Schema | MEDIUM — si orden varía por CSV, `test_schema_parity` falla. Mitigación: Plan 03-02 verifica contra CSV real antes de hardcodear, o test set-level en lugar de list-level |
| A2 | NFStream 6.6 emite `bidirectional_duration_ms` en ms (no s) | § Alignment | MEDIUM — si unidades difieren, `Flow Bytes/s` queda mal escalado |
| A3 | NFStream NO instalable en Python 3.14 dev host | § Pitfall 4 | LOW — si instala, solo se hacen skip_if_no_nfstream innecesariamente. Verificar con `pip install nfstream` en dev loop |
| A4 | scapy-synthetic .pcap con flags parciales (PA) es parseable por NFStream como flujo válido | § Fixture | HIGH — si NFStream requiere 3-way handshake completo, el fixture no produce flujos. Mitigación: Plan 03-02 incluye smoke test que confirma nflows >= 1; si falla, añadir SYN/SYN-ACK/ACK en sequence |
| A5 | `src2dst_duration_ms` ≈ `Fwd IAT Total` de CICFlowMeter | § Alignment | LOW — aproximación académicamente defendible; documentar en DOC-02 como limitación |
| A6 | `imblearn.Pipeline` + `ColumnTransformer` + SMOTE funciona en imblearn 0.14.1 | § Pattern 1 | LOW — patrón ampliamente documentado en imblearn docs |
| A7 | `joblib.dump` de dict con `imblearn.Pipeline` round-trip sin corrupción | § Pattern 3 | LOW — joblib maneja dicts con objetos sklearn transparentemente |

**Flag para planner:** A1, A2, A4 son los riesgosos. Plan 03-02 debería incluir una tarea inicial de verificación (cargar CSV real + print `list(df.columns)` + smoke test scapy→NFStream con `nflows >= 1`) antes del RED-GREEN-DOCS loop.

## Open Questions

1. **¿CICIDS2017_COLUMNS hardcoded o derivado?**
   - Hardcode preferido (estable en 8 CSVs oficiales); test set-level `assert set(df.columns) == set(CICIDS2017_COLUMNS)` para permitir orden variable entre CSVs; `align_to_cicids_schema` impone orden al output.

2. **¿Flow Bytes/s replica Inf legacy o produce 0?**
   - Recomendación: producir 0 (hygienic); documentar en DOC-02 como mejora vs original (Phase 2 ya hace `replace([np.inf], np.nan).dropna()` en loader).

3. **¿Subflow metrics aproximados o 0?**
   - Recomendación: emitir 0 en Phase 3; medir feature_importance en Phase 4 — si subflow está en top-20, iterar aproximador; si no, dejar 0 permanente.

## Environment Availability

| Dependency | Required By | Available | Fallback |
|------------|------------|-----------|----------|
| Python 3.11 (lab) / 3.14 (dev) | Todo | ✓ | — |
| pandas 2.2.3, sklearn 1.8.0, imblearn 0.14.1, joblib 1.5.3 | pipeline | Depends on venv | — (pineados) |
| nfstream 6.6.0 | DATA-04 extractor | ⚠️ C deps fallan en 3.14 dev | `skip_if_no_nfstream` marker; test de esquema corre en lab 3.11 o CI |
| scapy 2.7.0 | fixture `.pcap` | ✓ (pure Python en 3.14) | — |
| CICIDS2017 .csv real | notebook e2e real | ❌ data/raw/cicids2017/ gitignored; 01-03 tiene script pero download pending lab | `ids.eda.load_or_synth` (Phase 2) retorna synthetic DF |
| Captura WLAN .pcap propia | DATA-02 input externo | ❌ pending user action en lab UD | scapy-generated `.pcap` etiquetado `segment="WLAN"` |

**Missing with NO fallback:** None. Dev host corre todo con fixtures sintéticos; validation real corre en venv Windows lab 3.11.

## Plan Decomposition (hint for planner)

| Plan | Title | Scope | Depends on | Wave | Parallel |
|------|-------|-------|------------|------|----------|
| 03-01 | Pipeline + splits + serialization | `src/ids/preprocess/*.py` + unit tests | Phase 2 helpers | Wave 1 | ✓ (con 03-02) |
| 03-02 | Flow extractor + schema + segment | `src/ids/features/*.py` + unit tests | CONTEXT + scapy | Wave 1 | ✓ (con 03-01) |
| 03-03 | E2E integration + `notebooks/02_preparation.ipynb` + `data/models/preprocess.pkl` | `tests/test_pipeline_e2e.py` + notebook + artefacto | 03-01 + 03-02 | Wave 2 | — (gate) |

**Rationale:** 03-01 y 03-02 no se importan entre sí (solo se juntan en 03-03). 03-03 es único que toca notebook + disco + pipeline e2e — debe ser atomic. Commit `--no-verify` aceptable en Wave 1 (convención Phase 2).

## Sources

### Primary (HIGH confidence)

- [CITED: .planning/research/STACK.md] — stack + versions verified PyPI 2026-04-18
- [CITED: .planning/research/PITFALLS.md §1-§4, §9-§10, §14] — SMOTE/scaler leakage, feature extraction mismatch, pickle-version-mismatch, LabelEncoder inconsistency
- [CITED: CLAUDE.md] — prescriptive stack, pandas 2.2.3 pin
- [CITED: requirements.txt] — versiones vivas
- [CITED: src/ids/eda/inspect.py] — LEAKAGE_FEATURES + drop_leakage_features (Phase 2)
- [CITED: src/ids/config.py] — SEED=42, DATA_MODELS path
- [CITED: https://www.nfstream.org/docs/api] — NFStreamer constructor + NFFlow attributes
- [CITED: https://scikit-learn.org/stable/modules/compose.html] — ColumnTransformer
- [CITED: https://imbalanced-learn.org/stable/common_pitfalls.html] — imblearn.Pipeline vs sklearn.Pipeline correctness
- [CITED: https://scikit-learn.org/stable/modules/model_persistence.html] — joblib recommendation

### Secondary (MEDIUM confidence)

- [CITED: github.com/noushinpervez/Intrusion-Detection-CICIDS2017] — 79-column schema reference
- [CITED: github.com/zhang-hongpo/SGM-CNN] — CICIDS2017 preprocessing notebook
- [CITED: intrusion-detection.distrinet-research.be/WTMC2021/extended_doc.html] — Engelen CICFlowMeter bugs

### Tertiary (LOW confidence — validar en Plan 03-02)

- [ASSUMED: A3] NFStream install en Python 3.14 macOS dev — verificar `pip install nfstream`
- [ASSUMED: A4] scapy-synthetic `.pcap` con flags "PA" parseable por NFStream — smoke test en Plan 03-02

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH (pineado + verified PyPI)
- Architecture: HIGH (imblearn.Pipeline + ColumnTransformer + joblib bundle son patterns oficiales)
- CICIDS2017 schema: MEDIUM (orden hardcoded; mitigar con set-level test)
- NFStream→CICIDS2017 alignment: MEDIUM (~50 HIGH direct, ~20 MEDIUM derived, ~15 LOW fill-zero)
- Pitfalls: HIGH (catalogados en PITFALLS.md)
- Environment: HIGH (dev host + lab venv conocidos)

**Research date:** 2026-04-19
**Valid until:** 2026-05-19 (30 days, stack estable)
