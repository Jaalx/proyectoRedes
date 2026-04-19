# Phase 2: Comprensión de los Datos (EDA) — Research

**Researched:** 2026-04-19
**Domain:** EDA CRISP-DM Fase 2 sobre CICIDS2017 / LYCOS-IDS2017 — desinfección pre-modelado en notebook Jupyter
**Confidence:** HIGH (stack ya locked en CLAUDE.md + Phase 1; bugs del dataset citados en papers peer-reviewed; fixture sintético es código nuevo bajo control total)

## Summary

Fase 2 produce **`notebooks/01_eda.ipynb`** apoyado por helpers testeables en **`src/ids/eda/`** que documentan los bugs conocidos de CICIDS2017 (21 features miscalculados per Engelen WTMC 2021; Inf/NaN en `Flow Bytes/s` + `Flow Packets/s`; ~5% duplicados; etiquetas inconsistentes `BENIGN` vs `Benign`) y la lista exacta de 7 features a dropear por data leakage antes de que Phase 3 construya el pipeline. El desafío operativo único es que el dataset real (~1.5 GB LYCOS) no está presente en el dev host de Claude (macOS Python 3.14); el notebook se diseña con un **gate binario `real-vs-synth`** que genera un fixture estratificado de ~5 000 filas con los bugs inyectados deliberadamente para que `jupyter nbconvert --execute` pase en ambos modos.

**Primary recommendation:** 3 plans de grano fino (helpers + tests → notebook → integración WLAN + export HTML). Variante 2-plan también viable si el planner prefiere menor overhead de merge, pero con waves más largos.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions (desde Phase 1 + PROJECT.md + CLAUDE.md)

- **D-15 (Phase 1):** Dataset es **LYCOS-IDS2017** (no CICIDS2017 original), descargado con `scripts/download_data.py` ya funcional
- **D-17 (Phase 1):** Subsample estratificado (~500 k filas) para iteración; `SAMPLE_SIZE` parametrizado en el notebook
- **Stack:** Python 3.11, pandas 2.2.3 (NO 3.x), seaborn/matplotlib, `pathlib.Path` para rutas
- **Idioma:** español en celdas markdown (evaluador académico colombiano)
- **Herramientas:** JupyterLab 4.5.6 ya está en `requirements-dev.txt`
- **Seed:** 42 desde `ids.config.SEED`
- **Gate crítico — ejecución sin dataset presente:**
  1. Si `data/raw/cicids2017/*.csv` existe → ejecutar EDA completo sobre el dataset real
  2. Si NO existe → ejecutar sobre un fixture sintético estratificado (~5 k filas, mismas columnas, mismos tipos) generado on-the-fly en la primera celda
  3. Celda markdown prominente indica el modo activo y reitera los hallazgos esperados sobre el dataset real
  4. `jupyter nbconvert --execute` debe funcionar en ambos modos

### Claude's Discretion

- Notebook: `notebooks/01_eda.ipynb`
- Módulos helper: `src/ids/eda/loader.py` (carga CSV LYCOS o fixture sintético), `src/ids/eda/inspect.py` (inspección: nulos, Inf/NaN, duplicados, distribución de clases)
- Tests unitarios sobre los helpers: `tests/test_eda_loader.py`, `tests/test_eda_inspect.py` (NO sobre el notebook, que se valida con `nbconvert --execute`)
- Features a dropear por leakage (7 columnas): `Flow ID`, `Source IP`, `Source Port`, `Destination IP`, `Destination Port`, `Timestamp`, `Fwd Header Length.1` — función pura `drop_leakage_features(df) → df` en `src/ids/eda/inspect.py`
- Celdas markdown obligatorias: "Known Dataset Issues" (cita Engelen 2021 + categorías de 21 features), "Dropped Features" (7 columnas + justificación), "Resumen cuantitativo" al final
- Cross-platform: el notebook usa `pathlib.Path` y `ids.config.DATA_CICIDS`

### Deferred Ideas (OUT OF SCOPE)

- Feature selection cuantitativa (RFE, mutual info) → Phase 3
- SHAP feature importance exploratoria → Phase 5
- Extracción de features desde `.pcap` → Phase 3 (DATA-04)
- Notebook comparativo CICIDS2017 original vs. LYCOS → opcional Phase 5 DOC-02 si hay tiempo
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DATA-01 | Script que descarga el dataset CICIDS2017 (LYCOS con labels corregidos) a `data/raw/cicids2017/` y valida el hash | `scripts/download_data.py` ya existe desde Phase 1 (01-03). Esta fase la **referencia** desde el notebook (cita fuente, hash, tamaño) pero no la modifica. La "parte DATA-01" pendiente = hash real pineado tras primera descarga en lab UD. |
| MODEL-EDA-01 | Notebook realiza EDA completo (distribuciones, nulos, correlaciones, duplicados, Inf/NaN, normalización de etiquetas) | §1 estructura ZIP LYCOS, §4 distribución esperada, §6 estructura notebook |
| MODEL-EDA-02 | Sección markdown "Known Dataset Issues" citando Engelen WTMC 2021 + 21 features miscalculados | §2 inventario de bugs Engelen con categorías verbatim |
| MODEL-EDA-03 | Sección markdown "Dropped Features" justificando drop de 7 columnas por leakage | §3 tabla de justificación 1-línea por feature |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Cargar CSV LYCOS (real) o fixture sintético | Library (`src/ids/eda/loader.py`) | Notebook (consumer) | Función pura testeable — el notebook la llama una vez; tests validan el contrato sin ejecutar el notebook |
| Inspección (nulos, Inf, duplicados, clases) | Library (`src/ids/eda/inspect.py`) | Notebook (consumer) | Misma razón: helpers reusables en Phase 3 (preprocess.pipeline) que también hará inspección |
| Drop de features por leakage | Library (`src/ids/eda/inspect.py::drop_leakage_features`) | Phase 3 pipeline | Función pura → Phase 3 la puede importar directamente; no re-implementar |
| Normalización de labels (`BENIGN` vs `Benign`) | Library (`src/ids/eda/inspect.py::normalize_labels`) | Phase 3 target encoder | Misma lógica la necesita el LabelEncoder; centralizar |
| Visualización (histogramas, heatmap) | Notebook puro | — | Inline markdown/plots, no reusables; matplotlib/seaborn |
| Documentación de bugs conocidos (markdown) | Notebook puro | — | Contenido literario-académico; no código |
| Integración WLAN (conteo frames .pcap) | Notebook usa scapy con **lazy import** (como en Phase 1 `verify_capture.py`) | — | Patrón ya establecido: scapy opcional en dev host macOS |

## Standard Stack

**Todo locked en Phase 1 — no hay alternativas a investigar.**

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pandas | 2.2.3 | DataFrame manipulation, CSV load | Phase 1 lock; `read_csv` con `encoding` fallback UTF-8 → latin-1 |
| numpy | 2.2.x | Array math, `np.random.default_rng(42)` para fixture | Compatible con pandas 2.2.3 |
| matplotlib | 3.9+ (transitive) | Base de seaborn | Transitivo; no pinear explícito |
| seaborn | 0.13+ (transitive) | Heatmap de correlaciones, countplot | `sns.heatmap(df.corr())` + `sns.countplot` — idiomático para EDA |
| jupyterlab | 4.5.6 | Entorno notebook | Ya en `requirements-dev.txt` (Phase 1) |
| nbconvert | ≥7.16 | Ejecución headless + export HTML | Ya en `requirements-dev.txt` |
| scapy | 2.7.0 | Conteo de frames en `.pcap` WLAN (integración) | Lazy import (patrón Phase 1 `verify_capture.py`) — no falla en dev host |
| pytest | 8.3.5 | Tests helpers | Ya en `requirements-dev.txt`; `fail_under=95` en `pyproject.toml` |

**Verificación de versiones** [VERIFIED: Phase 1 `requirements.txt` + `requirements-dev.txt` at commit HEAD 2026-04-19]

```bash
# Ya instalado por Phase 1; nada nuevo que agregar.
# Validar localmente en lab UD:
python -c "import pandas, numpy, matplotlib, seaborn; print(pandas.__version__, numpy.__version__)"
```

**NO AGREGAR** a `requirements.txt` o `requirements-dev.txt` en esta fase. Todo lo necesario ya está pineado.

### Alternativas Consideradas

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| matplotlib+seaborn | plotly | plotly ya está pineado (Phase 7 dashboard). Se puede usar aquí para gráficos interactivos, pero el HTML exportado por `nbconvert` con plotly embeds es más pesado que PNG matplotlib. **Quedarse con matplotlib/seaborn para EDA estático.** |
| `pandas.read_csv` por archivo | `pd.concat` de los 8 CSVs LYCOS | Estándar: leer los 8 con comprehensión + concat. `loader.py` lo hace transparente. |
| `nbval` o `pytest-notebook` | Ejecución nbconvert manual | `nbconvert --execute` es cero-deps y suficiente. `nbval` agrega complejidad + otra dep. |

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Detección de Inf/NaN por columna | Loop manual con `math.isinf` | `df.replace([np.inf, -np.inf], np.nan).isna().sum()` | Idiomático pandas; una línea; vectorizado |
| Detección de duplicados | Hash manual o `set()` de tuplas | `df.duplicated().sum()` + `df.duplicated(keep=False)` | O(n) vectorizado |
| Heatmap de correlaciones | Matplotlib imshow manual + colorbar | `sns.heatmap(df.corr(numeric_only=True), cmap='coolwarm')` | 1 línea; título, escala, anotaciones gratis |
| Distribución estratificada para fixture | Sampling manual con for-loops | `numpy.random.default_rng(42).choice(labels, size=n, p=probs)` | Determinista con seed; misma API que sklearn usa |
| Parsing de 802.11 frames | `dpkt` o parser propio | `scapy.all.rdpcap(path)` + filtrar por `Dot11` | Ya decidido en Phase 1; lazy import |
| Label normalization | String replace manual | `df['Label'].str.strip().str.upper()` + mapping dict | Vectorizado; idempotente |

**Key insight:** pandas + numpy cubren TODA la inspección EDA en ≤ 50 líneas de helpers. No escribir nada que no sea una composición de `pandas.Series` + `numpy` sobre el DataFrame.

## Focus Area 1 — LYCOS-IDS2017 Estructura del ZIP

### Qué sabemos verificado

| Dato | Valor | Fuente |
|------|-------|--------|
| CICIDS2017 original: estructura | **8 CSVs, uno por día/sesión** (Monday-WorkingHours.pcap_ISCX.csv, Tuesday-WorkingHours.pcap_ISCX.csv, Wednesday-workingHours.pcap_ISCX.csv, Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv, Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv, Friday-WorkingHours-Morning.pcap_ISCX.csv, Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv, Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv) | [VERIFIED: UNB canonical README + multiple academic papers cross-referenced, WebSearch 2026-04-19] |
| CICIDS2017 features | 80+ flow features (CICFlowMeter-derived) | [VERIFIED: UNB readme] |
| LYCOS-IDS2017 generation | LycoSTand tool re-procesa los PCAPs originales de CIC; **un CSV por archivo PCAP** (por tanto, similar granularidad ~8 archivos) | [CITED: Lanvin et al. ACM WI-IAT 2021 — "a CSV file is created for each PCAP file"] |
| LYCOS features count | **82 features** (vs 80+ del original; reincluye fixes de Engelen + algunas extras de LycoSTand) | [CITED: dl.acm.org/doi/fullHtml/10.1145/3486622.3493973] |
| LYCOS file listing canonical | **No enumerado verbatim en páginas públicas**; el repo GitHub mirror usa directorios `cicids2017/csv_files/` y `pcap_lycos/` con archivos comprimidos | [VERIFIED: github.com/17204612710214/lycos-ids2017] |

### Qué asumimos

**[ASSUMED]** LYCOS distribuye ~8 CSVs equivalentes en nomenclatura a los 8 días/sesiones de CIC (Monday, Tuesday, …), ya que su pipeline de generación es 1-a-1 desde los PCAPs de CIC. La verificación exacta requiere descargar el ZIP (1.5 GB) en el lab UD — **fuera del loop GSD por política D-03 de Phase 1**.

### Implicación para el planner

El `loader.py` debe funcionar con **cualquier número de CSVs** en `data/raw/cicids2017/`. Implementación:

```python
# src/ids/eda/loader.py — load real dataset
from pathlib import Path
import pandas as pd

def load_real(data_dir: Path) -> pd.DataFrame:
    """Carga TODOS los CSVs de data_dir y los concatena. Funciona con 1 o N archivos."""
    csv_files = sorted(data_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSVs en {data_dir}")
    dfs = []
    for f in csv_files:
        try:
            dfs.append(pd.read_csv(f, encoding="utf-8", low_memory=False))
        except UnicodeDecodeError:
            dfs.append(pd.read_csv(f, encoding="latin-1", low_memory=False))
    return pd.concat(dfs, ignore_index=True)
```

Confidence: **HIGH** — el patrón `glob("*.csv")` tolera cualquier estructura.

## Focus Area 2 — 21 Features Miscalculados (Engelen WTMC 2021)

### Lo que verificamos

El paper Engelen, Rimmer, Joosen (WTMC 2021, IEEE S&P Workshops) documenta **21 features miscalculated** en CICFlowMeter-V3, la herramienta que generó el CICIDS2017 original. La fuente canónica es el paper PDF + su GitHub fork (`GintsEngelen/CICFlowMeter`) + página de documentación extendida (`intrusion-detection.distrinet-research.be/WTMC2021`).

**Lista verbatim NO está publicada en la web abierta** — el paper PDF tiene la tabla pero no la página HTML pública. Lo que sí se puede citar verbatim son las **categorías** de bugs [CITED: intrusion-detection.distrinet-research.be/WTMC2021/tools_datasets.html]:

| Categoría | Features afectadas | Nombre del bug |
|-----------|---------------------|----------------|
| TCP flag counts | `FIN Flag Count`, `SYN Flag Count`, `RST Flag Count`, `PSH Flag Count`, `ACK Flag Count`, `URG Flag Count`, `CWE Flag Count`, `ECE Flag Count` | Sólo se incrementa para el primer paquete, no cada uno |
| PSH/URG flag directionals | `Fwd PSH Flags`, `Bwd PSH Flags`, `Fwd URG Flags`, `Bwd URG Flags` | Mismo bug de contador |
| Bulk features (Fwd y Bwd) | `Fwd Avg Bytes/Bulk`, `Fwd Avg Packets/Bulk`, `Fwd Avg Bulk Rate`, `Bwd Avg Bytes/Bulk`, `Bwd Avg Packets/Bulk`, `Bwd Avg Bulk Rate` | División entera en lugar de flotante; no actualizadas en tiempo |
| Subflow features | `Subflow Fwd Packets`, `Subflow Fwd Bytes`, `Subflow Bwd Packets`, `Subflow Bwd Bytes` | Mismo patrón de bulk |
| Idle/Active times | `Active Mean`, `Active Std`, `Active Max`, `Active Min`, `Idle Mean`, `Idle Std`, `Idle Max`, `Idle Min` | Timestamp absoluto codificado en estadísticas (fixed 20/10/2021 per Engelen changelog) |
| Down/Up ratio | `Down/Up Ratio` | Cálculo incorrecto (fixed 24/11/2021) |
| Duplicate column | `Fwd Header Length.1` | Pandas añade `.1` al duplicado (CICFlowMeter escribió `Fwd Header Length` 2 veces) |
| NaN/Infinity sin check de división por cero | `Flow Bytes/s`, `Flow Packets/s` | Cuando `Flow Duration == 0`, NaN/Inf silencioso |

**Count check:** la tabla anterior enumera 8+4+6+4+8+1+1+2 = **34 nombres únicos**; el paper reporta **21 features** distintos — probable porque algunos se cuentan como 1 (por ejemplo "TCP Flag Counts" = 1 clase, no 8 separados). **[ASSUMED]** la agregación exacta.

### Estrategia recomendada para el notebook

En lugar de enumerar "21 nombres exactos" (que no se pueden obtener sin descargar el paper PDF que tiene licencia IEEE), el notebook debe:

1. **Celda markdown "Known Dataset Issues"** cita Engelen et al. WTMC 2021 explícitamente con DOI/URL
2. **Enumera las categorías** (arriba) con los nombres representativos de cada una
3. **Ejecuta verificación heurística** sobre las columnas sospechosas: `df[['Flow Bytes/s', 'Flow Packets/s']].replace([np.inf, -np.inf], np.nan).isna().sum()` (detecta los NaN por Duration=0), `df[['Fwd Header Length.1']].describe()` (demuestra la columna duplicada), etc.
4. **Documenta que LYCOS ya corrige estos bugs** — per Lanvin 2022, LycoSTand implementa los fixes de Engelen. Por tanto, si el EDA se ejecuta sobre LYCOS, algunos de estos bugs pueden NO aparecer; el notebook lo documenta como hallazgo positivo.

### Fuentes

- Engelen, Rimmer, Joosen, "Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study", WTMC 2021 (IEEE S&P Workshops) — https://ieeexplore.ieee.org/document/9474286 [CITED]
- Extended documentation — https://intrusion-detection.distrinet-research.be/WTMC2021/ [CITED]
- Fixed CICFlowMeter — https://github.com/GintsEngelen/CICFlowMeter [CITED]
- Categorías de bugs extraídas del extended_doc — [VERIFIED: WebFetch 2026-04-19]

## Focus Area 3 — 7 Features a Dropear por Leakage

Locked en CONTEXT.md. Aquí va la justificación 1-línea (por requisito MODEL-EDA-03).

| # | Feature | Tipo de leakage | Justificación (1 línea) |
|---|---------|-----------------|-------------------------|
| 1 | `Flow ID` | Identificador único | Hash `<src:srcPort-dst:dstPort-protocol>`; el modelo memoriza filas en vez de aprender patrones |
| 2 | `Source IP` | 5-tuple leak | IP del atacante en CIC2017 es constante por tipo de ataque → shortcut trivial |
| 3 | `Source Port` | 5-tuple leak | Puerto efímero; correlacionado con `Flow ID` y con tipos de ataque específicos (ej. PortScan usa puertos específicos) |
| 4 | `Destination IP` | 5-tuple leak | IP del servidor objetivo es constante en el lab CIC → leak directo |
| 5 | `Destination Port` | 5-tuple leak | Puerto 80/443 → BENIGN con alta probabilidad; puerto 21/22 → brute-force; shortcut no generalizable |
| 6 | `Timestamp` | Temporal leak | El orden cronológico codifica qué ataque sucedió cuándo (CIC generó ataques por ventanas de día); modelo aprende el schedule, no el comportamiento |
| 7 | `Fwd Header Length.1` | Duplicate column | Pandas añadió `.1` porque CICFlowMeter escribe `Fwd Header Length` dos veces; colinealidad perfecta → ruido o shortcut |

**Implementation:**

```python
# src/ids/eda/inspect.py
LEAKAGE_FEATURES = (
    "Flow ID",
    "Source IP",
    "Source Port",
    "Destination IP",
    "Destination Port",
    "Timestamp",
    "Fwd Header Length.1",
)

def drop_leakage_features(df: pd.DataFrame) -> pd.DataFrame:
    """Eliminar columnas de data leakage antes del modelado (MODEL-EDA-03).

    Idempotente: si alguna columna no existe, se ignora silenciosamente.
    No muta el DataFrame original (retorna copia).
    """
    cols_to_drop = [c for c in LEAKAGE_FEATURES if c in df.columns]
    return df.drop(columns=cols_to_drop)
```

**Tests (tests/test_eda_inspect.py):**

- `test_drop_leakage_all_present` — DataFrame con las 7 columnas → retorna con 0 de ellas
- `test_drop_leakage_idempotent` — llamar dos veces produce mismo resultado
- `test_drop_leakage_partial` — solo 3 de 7 presentes → solo drop las 3
- `test_drop_leakage_none_present` — 0 columnas → DataFrame sin cambios
- `test_drop_leakage_no_mutation` — el input no se muta

Confidence: **HIGH** — lista locked en CONTEXT.md; justificaciones son ortodoxia estándar de data leakage en CICIDS2017.

## Focus Area 4 — Distribución de Clases Esperada en CICIDS2017

### Valores esperados (citar en notebook)

Distribución canónica en el paper CIC original (Sharafaldin 2018) y en múltiples análisis peer-reviewed [CITED: WebSearch 2026-04-19, cross-referenced con researchgate.net/publication/329045441 y mdpi.com/1424-8220/23/20/8642]:

| Clase | Instancias aproximadas | Porcentaje |
|-------|------------------------|------------|
| BENIGN | 2 359 087 | **83.34%** |
| DoS Hulk | 231 072 | 8.16% |
| PortScan | 158 930 | 5.61% |
| DDoS | 41 835 | 1.48% |
| DoS GoldenEye | ~10 293 | 0.36% |
| FTP-Patator | ~7 938 | 0.28% |
| SSH-Patator | ~5 897 | 0.21% |
| DoS slowloris | ~5 796 | 0.20% |
| DoS Slowhttptest | ~5 499 | 0.19% |
| Bot | ~1 966 | 0.07% |
| Web Attack – Brute Force | ~1 507 | 0.05% |
| Web Attack – XSS | ~652 | 0.02% |
| Infiltration | ~36 | <0.01% |
| Web Attack – SQL Injection | ~21 | <0.01% |
| Heartbleed | ~11 | <0.01% |
| **Total** | ~2 830 540 | 100% |

**Tolerancia esperada en LYCOS:** LYCOS re-etiqueta (Lanvin 2022) — el total es similar pero pueden haber cambios en clases específicas (ej. PortScan aumentó según Lanvin 2023 por labels corregidos). El notebook NO debe hacer `assert pct == 83.34` sino tolerancia ±2% para BENIGN.

### Implicación para el notebook

- Celda que imprime `df['Label'].value_counts(normalize=True) * 100` — es el hallazgo headline de EDA
- Gráfico countplot (`sns.countplot(data=df, y='Label', order=df['Label'].value_counts().index)`) — visualización estándar para class imbalance
- Celda markdown explícitamente menciona "BENIGN domina con ~80-83% → justifica SMOTE en Phase 3"
- Enlace a Phase 3: "por esto Phase 3 usa `imblearn.pipeline.Pipeline` con SMOTE antes del entrenamiento"

### Uso para validar el fixture

El fixture sintético debe reproducir la **forma** de esta distribución (dominancia benign + cola larga de ataques) aunque no los valores exactos. Proporciones sugeridas:

| Clase en fixture | % | Razón |
|------------------|---|-------|
| BENIGN | 80% | Reproduce el imbalance real |
| DoS Hulk | 10% | Ataque más frecuente en el real |
| PortScan | 6% | Segundo más frecuente |
| DDoS | 3% | Tercero |
| FTP-Patator | 1% | Para demostrar "hay clases raras" |

5 clases es suficiente — no necesitamos las 15 completas para que el notebook tenga valor demostrativo.

## Focus Area 5 — Fixture Sintético

### Diseño completo

**Contrato:** `src/ids/eda/loader.py::load_or_synth(data_dir: Path, n_rows: int = 5000, seed: int = 42) -> tuple[pd.DataFrame, Literal["real", "synth"]]`

Retorna el DataFrame + un string que indica el modo. El notebook usa el string para renderizar un banner markdown.

**Algoritmo (pseudocódigo):**

```python
def load_or_synth(data_dir: Path, n_rows: int = 5000, seed: int = 42):
    csvs = list(data_dir.glob("*.csv")) if data_dir.exists() else []
    if csvs:
        return load_real(data_dir), "real"
    return synth_cicids(n_rows=n_rows, seed=seed), "synth"
```

**Fixture sintético `synth_cicids(n_rows, seed)`:**

```python
import numpy as np
import pandas as pd

# Subset de ~20 features numéricas representativas de CICIDS2017
# (no 80 — lo importante es que demuestre los bugs + distribución + drop)
_FEATURE_COLS = [
    "Flow ID",                      # leakage → será dropeada
    "Source IP", "Source Port",
    "Destination IP", "Destination Port",
    "Protocol", "Timestamp",
    "Flow Duration",
    "Total Fwd Packets", "Total Backward Packets",
    "Total Length of Fwd Packets", "Total Length of Bwd Packets",
    "Fwd Packet Length Mean", "Bwd Packet Length Mean",
    "Flow Bytes/s",                 # ← inyectaremos Inf/NaN aquí
    "Flow Packets/s",               # ← también aquí
    "Flow IAT Mean", "Flow IAT Std",
    "Fwd Header Length",
    "Fwd Header Length.1",          # ← columna duplicada deliberada
    "Label",
]

_CLASS_PROBS = {
    "BENIGN":      0.80,
    "DoS Hulk":    0.10,
    "PortScan":    0.06,
    "DDoS":        0.03,
    "FTP-Patator": 0.01,
}

def synth_cicids(n_rows: int = 5000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # 1) Labels estratificadas
    labels = rng.choice(list(_CLASS_PROBS.keys()), size=n_rows,
                        p=list(_CLASS_PROBS.values()))

    # 2) Features numéricas: lognormal simula distribución de tráfico de red
    data = {
        "Flow ID": [f"flow_{i:06d}" for i in range(n_rows)],
        "Source IP": rng.choice(["192.168.10.50", "192.168.10.51"], size=n_rows),
        "Source Port": rng.integers(1024, 65535, size=n_rows),
        "Destination IP": rng.choice(["192.168.10.25", "192.168.10.3"], size=n_rows),
        "Destination Port": rng.choice([80, 443, 22, 21, 8080], size=n_rows),
        "Protocol": rng.choice([6, 17], size=n_rows),  # TCP / UDP
        "Timestamp": pd.date_range("2017-07-03 09:00", periods=n_rows, freq="s"),
        "Flow Duration": rng.integers(0, 1_000_000, size=n_rows),  # 0 → NaN/Inf en Bytes/s
        "Total Fwd Packets": rng.integers(1, 100, size=n_rows),
        "Total Backward Packets": rng.integers(0, 100, size=n_rows),
        "Total Length of Fwd Packets": rng.lognormal(8, 2, size=n_rows).astype(int),
        "Total Length of Bwd Packets": rng.lognormal(8, 2, size=n_rows).astype(int),
        "Fwd Packet Length Mean": rng.lognormal(5, 1, size=n_rows),
        "Bwd Packet Length Mean": rng.lognormal(5, 1, size=n_rows),
        "Flow Bytes/s": rng.lognormal(10, 3, size=n_rows),
        "Flow Packets/s": rng.lognormal(3, 2, size=n_rows),
        "Flow IAT Mean": rng.lognormal(7, 2, size=n_rows),
        "Flow IAT Std": rng.lognormal(6, 2, size=n_rows),
        "Fwd Header Length": rng.integers(20, 60, size=n_rows),
        "Fwd Header Length.1": rng.integers(20, 60, size=n_rows),  # deliberately same distribution
        "Label": labels,
    }
    df = pd.DataFrame(data, columns=_FEATURE_COLS)

    # 3) INYECTAR BUGS DELIBERADOS para demostrar detección:

    # 3a) 50 filas con Inf en Flow Bytes/s (división por Duration=0)
    inf_idx = rng.choice(n_rows, size=50, replace=False)
    df.loc[inf_idx, "Flow Bytes/s"] = np.inf

    # 3b) 30 filas con NaN en Flow Bytes/s
    nan_idx = rng.choice(n_rows, size=30, replace=False)
    df.loc[nan_idx, "Flow Bytes/s"] = np.nan

    # 3c) ~200 filas duplicadas (5% del total aprox — espejo del real)
    dup_src = rng.choice(n_rows, size=200, replace=False)
    dup_rows = df.iloc[dup_src].copy()
    df = pd.concat([df, dup_rows], ignore_index=True)

    # 3d) Etiquetas inconsistentes BENIGN vs Benign en ~10% de las benign
    benign_mask = df["Label"] == "BENIGN"
    benign_idx = df[benign_mask].sample(frac=0.1, random_state=seed).index
    df.loc[benign_idx, "Label"] = "Benign"

    return df
```

**Propiedades garantizadas del fixture (contratos testeables):**

| Propiedad | Test |
|-----------|------|
| `n_rows + 200` filas aproximadamente (5000 + dup) | `test_synth_has_expected_row_count` |
| Columna `Label` contiene tanto `BENIGN` como `Benign` | `test_synth_has_label_inconsistency` |
| `Flow Bytes/s` tiene `np.inf` values | `test_synth_has_inf_values` |
| `Flow Bytes/s` tiene `np.nan` values | `test_synth_has_nan_values` |
| `df.duplicated().sum() > 100` | `test_synth_has_duplicates` |
| Proporción BENIGN + Benign combinadas ≈ 80% | `test_synth_benign_proportion` (tolerancia ±3%) |
| Reproducibilidad: `synth(seed=42) == synth(seed=42)` | `test_synth_reproducible` |
| Todas las 21 columnas esperadas presentes | `test_synth_has_schema` |

Confidence: **HIGH** — código 100% bajo control de Claude; tests determinan el contrato.

## Focus Area 6 — Jupyter Notebook Format

### Kernel y metadata

- **Kernel:** `python3` (auto-detectado en tiempo de ejecución por `nbconvert`; NO hardcodear path absoluto del kernel — rompe cross-platform)
- **Metadata:** `language_info.name = python`, `language_info.version = 3.11.x` (se auto-puebla)
- **NO incluir** `kernelspec.display_name = "Python 3 (ipykernel)"` con path — usar el default que nbconvert resuelve

### Orden de celdas (prescriptivo)

```
[1] markdown — Título + CRISP-DM Fase 2 intro (3 líneas)
[2] code    — imports (pandas, numpy, matplotlib, seaborn, pathlib, ids.config, ids.eda.loader, ids.eda.inspect)
[3] code    — config: SEED, SAMPLE_SIZE=500_000 (parametrizable), paths de ids.config
[4] markdown — "Carga del dataset"; explicación del modo real-vs-synth
[5] code    — df, mode = load_or_synth(DATA_CICIDS, n_rows=5000, seed=SEED); print(f"Modo: {mode}, filas: {len(df)}")
[6] markdown — BANNER condicional (Claude genera 2 variantes en la misma celda, separadas por f-string — ver §abajo)
[7] markdown — "## Known Dataset Issues" (cita Engelen WTMC 2021 + categorías de 21 features) → satisface MODEL-EDA-02
[8] code    — inspección automática: inf_count, nan_count, duplicate_count = inspect_issues(df); print(...)
[9] markdown — "## Distribución de clases"
[10] code   — df['Label'].value_counts(normalize=True) * 100
[11] code   — sns.countplot(...) — plot clases
[12] markdown — "## Normalización de etiquetas"
[13] code   — df['Label'] = normalize_labels(df['Label']); verificar BENIGN + Benign → BENIGN
[14] markdown — "## Valores faltantes y anómalos"
[15] code   — df.isna().sum().sort_values(ascending=False).head(10)
[16] code   — replace Inf → NaN + re-count
[17] markdown — "## Duplicados"
[18] code   — before = len(df); df = df.drop_duplicates(); print(f"{before - len(df)} duplicados eliminados")
[19] markdown — "## Correlaciones entre features numéricas"
[20] code   — fig, ax = plt.subplots(...); sns.heatmap(df.select_dtypes('number').corr(), ...)
[21] markdown — "## Dropped Features" (lista 7 con justificación 1-línea) → satisface MODEL-EDA-03
[22] code   — df = drop_leakage_features(df); print(df.columns.tolist())
[23] markdown — "## Integración WLAN (capturas propias del lab UD)"
[24] code   — conteo de frames en los 2 .pcap si existen (lazy import scapy); else placeholder referenciando docs/capture_procedure.md
[25] markdown — "## Resumen cuantitativo"
[26] code   — summary = {"total_rows": ..., "pct_benign": ..., "n_features_retained": ..., ...}; print(json.dumps(summary, indent=2))
```

**Total: 26 celdas** (~13 code, ~13 markdown).

### Banner markdown condicional (celda [6])

Como `nbconvert --execute` no soporta celdas condicionales nativas, el truco estándar es usar `IPython.display.Markdown` desde code + un if:

```python
# Celda 5.5 (code): opcionalmente insertar banner según modo
from IPython.display import Markdown, display
if mode == "synth":
    display(Markdown(
        "> ⚠️ **MODO FIXTURE SINTÉTICO**\n\n"
        "El dataset LYCOS-IDS2017 real no está presente en `data/raw/cicids2017/`.\n"
        "Este notebook está ejecutándose sobre un fixture estratificado de ~5 000 filas\n"
        "generado con `np.random.default_rng(42)` que reproduce los bugs conocidos\n"
        "(Inf/NaN, duplicados, etiquetas inconsistentes) pero NO las distribuciones\n"
        "completas del dataset real.\n\n"
        "**Para ejecutar en modo real:** `python scripts/download_data.py` desde el lab UD.\n"
    ))
else:
    display(Markdown("> ✅ **MODO DATASET REAL** — ejecutando sobre LYCOS-IDS2017."))
```

### Salidas deterministas

- `np.random.seed(42)` NO es suficiente para pandas operations — usar `np.random.default_rng(42)` + pasar al DataFrame
- `df.sample(random_state=42)` en cualquier sampleo
- Para seaborn heatmap: el orden de columnas determinista (post-drop-leakage) garantiza layout idéntico
- **NO incluir** `%matplotlib inline` — ya es default en JupyterLab 4 y rompe nbconvert en algunos casos
- **Incluir** `plt.show()` al final de cada celda con figura (aunque JupyterLab lo hace implícito, nbconvert a veces pierde la última figura)

### `nbconvert` invocación canónica

```bash
# Ejecución headless (valida que no hay errores)
jupyter nbconvert --execute --to notebook --inplace notebooks/01_eda.ipynb

# Export HTML (artefacto para sustentación)
jupyter nbconvert --execute --to html notebooks/01_eda.ipynb --output-dir docs/notebooks/
```

**Timeout:** Por default `nbconvert` tiene timeout de 30s por celda. Para LYCOS real (puede tardar 60s en cargar los 8 CSVs), agregar `--ExecutePreprocessor.timeout=300`. Para el fixture sintético, 30s es sobrado.

## Focus Area 7 — Test Strategy

### Recomendación al planner: **(b) + (a) opcional**

**(b) Tests unitarios sobre helpers — siempre corren, forman parte de la suite estándar:**

```
tests/test_eda_loader.py
  - test_load_or_synth_no_csv_returns_synth_mode
  - test_load_or_synth_with_csv_returns_real_mode  (usa tmp_path + fixture CSV mini)
  - test_synth_is_reproducible_with_seed
  - test_synth_has_expected_schema
  - test_synth_injects_inf_values
  - test_synth_injects_nan_values
  - test_synth_injects_duplicates
  - test_synth_has_label_inconsistency
  - test_load_real_tries_utf8_then_latin1_fallback  (crea CSV con CP-1252 bytes)
  - test_load_real_raises_when_no_csvs

tests/test_eda_inspect.py
  - test_drop_leakage_all_seven_present
  - test_drop_leakage_idempotent
  - test_drop_leakage_partial_columns
  - test_drop_leakage_no_mutation_of_input
  - test_normalize_labels_benign_variants
  - test_normalize_labels_idempotent
  - test_inspect_counts_infs
  - test_inspect_counts_nans
  - test_inspect_counts_duplicates
  - test_inspect_returns_class_distribution
```

**~20 tests unitarios**, todos < 500 ms. Satisfacen `fail_under=95` de `pyproject.toml`.

**(a) Test condicional de ejecución del notebook:**

```python
# tests/test_eda_notebook.py
import os
import subprocess
import pytest

@pytest.mark.skipif(
    os.environ.get("NBTEST") != "1",
    reason="Notebook execution test — set NBTEST=1 to run (~30s)"
)
def test_notebook_executes_end_to_end():
    """Ejecuta el notebook en modo headless y falla si alguna celda lanza excepción.

    Este test corre sobre el fixture sintético (no requiere dataset real), lo que
    lo hace reproducible en CI / dev host. Cuando corre en el lab UD con el dataset
    real descargado, también pasa (y es el gate pre-sustentación).
    """
    result = subprocess.run(
        [
            "jupyter", "nbconvert",
            "--execute", "--to", "notebook",
            "--ExecutePreprocessor.timeout=300",
            "--output", "/tmp/01_eda_test_output.ipynb",
            "notebooks/01_eda.ipynb",
        ],
        capture_output=True, text=True, timeout=360,
    )
    assert result.returncode == 0, f"nbconvert failed:\n{result.stderr}"
```

**Invocación manual:**

```bash
NBTEST=1 pytest tests/test_eda_notebook.py -v
```

Se omite por default para no ralentizar `pytest tests/` (que Phase 1 corre en ~2s).

### Variante descartada: `nbval` o `pytest-notebook`

Agregan deps (`nbval`, `jupyter-server`) no pineadas. No justifica complejidad para un solo notebook en la fase. `subprocess` + `nbconvert` es stdlib + ya-instalado.

## Focus Area 8 — Cross-Platform

### Garantías ya establecidas

- `pathlib.Path` en todo el código (Phase 1 pattern) — funciona idéntico en Windows/macOS/Linux
- `ids.config.DATA_CICIDS` resuelve desde `Path(__file__).resolve().parent.parent.parent` → robusto a cwd
- `pandas 2.2.3` + `numpy 2.2.x` + `jupyterlab 4.5.6` son idénticos cross-platform
- Scapy tiene lazy import pattern ya establecido en `scripts/verify_capture.py` de Phase 1

### Pitfalls a documentar para el planner

#### Encoding de CSVs

CICIDS2017 CSVs **se han reportado** tanto en UTF-8 (UNB) como en CP-1252/latin-1 (mirrors, post-edición en Windows). El loader debe:

```python
try:
    df = pd.read_csv(path, encoding="utf-8", low_memory=False)
except UnicodeDecodeError:
    df = pd.read_csv(path, encoding="latin-1", low_memory=False)
```

**[VERIFIED: pandas 2.2.3 docs + common CICIDS2017 dataset post-processing issues]**

#### Column whitespace padding

CICFlowMeter original escribe algunas columnas con espacio al inicio (ej. ` Flow Duration`, ` Source IP`). LYCOS puede o no replicar esto. **Solución defensiva en `loader.py`:**

```python
df.columns = df.columns.str.strip()  # elimina whitespace en headers
```

[CITED: referenciado en varios análisis académicos de CICIDS2017 — bug documentado]

#### Separador decimal

No debería haber problema (pandas acepta `.` por default), pero si algún mirror exporta con `,` como decimal (formato europeo), `read_csv(decimal=',')` lo arregla. **[ASSUMED: LYCOS usa `.`; verificar en primera descarga en lab UD.]** Bandera para el planner: si falla carga en lab UD, probar `decimal=","`.

#### Line endings

Pandas maneja `\r\n` vs `\n` transparente. No acción requerida.

### Windows-specific pitfall (plotly/matplotlib)

En Windows Server/Lab UD, matplotlib a veces usa backend `Agg` por defecto en contexto headless → figuras no se renderizan. En notebook esto no aplica (Jupyter siempre usa `inline`), pero si el test notebook corre vía `subprocess` en lab, agregar al inicio:

```python
import matplotlib
matplotlib.use("Agg")  # noqa — headless-safe
```

**Solo en el test-wrapper**, NO en el notebook (no rompe, pero es ruido innecesario en el HTML exportado).

## Focus Area 9 — Reproducibility on Dev Host

### Situación verificada

```
Dev host de Claude (macOS):
  python3 --version         → Python 3.14.3
  python3 -c "import pandas" → ModuleNotFoundError

pyproject.toml:
  requires-python = ">=3.11,<3.12"
```

El dev host **no tiene el entorno Python 3.11** con las deps del proyecto. Solución ya aplicada en Phase 1 para situaciones similares:

- `01-01` (pip install -e .) → diferido al lab Windows UD; smoke test alternativo con `PYTHONPATH=src python -c "import ids"` en 3.14
- `01-03` (scripts/download_data.py) → tests con fixtures locales + `tmp_path`; descarga real diferida
- `01-04` (verify_capture.py) → lazy import scapy; tests no requieren scapy instalado

### Estrategia para Phase 2

**Los tests unitarios (`tests/test_eda_loader.py`, `tests/test_eda_inspect.py`) NO deben requerir pandas instalado en 3.14** — **INVIABLE**, porque el código real usa pandas. Por tanto:

**Opción A (recomendada):** Tests sí requieren pandas 2.2.3 + numpy 2.2.x. **Usuario debe tener un venv 3.11 con las deps de `requirements.txt` instaladas** para ejecutar los tests (misma situación que Phase 3+ necesitará). Esto NO es regresión: Phase 1 ya funciona en 3.14 porque no tenía imports de pandas. Phase 2 es el **primer punto** donde el proyecto realmente necesita el stack de ML instalado.

**Decisión para el planner:**

1. Documentar en README (sección "ejecutar tests") que a partir de Phase 2, los tests requieren el venv 3.11 con `pip install -r requirements.txt`
2. `pyproject.toml` ya pinea `requires-python = ">=3.11,<3.12"` — `pip install -e .` fallará en 3.14 por diseño; esto es correcto
3. Los tests escritos en Phase 2 simplemente asumen pandas importable. Si el venv no está activo, `pytest` falla con claridad ("ModuleNotFoundError: pandas") — ese fallo ES la comunicación al usuario
4. El **notebook** corre en el kernel del venv 3.11 con pandas — NO en el dev host directamente

**Opción B (alternativa):** Mock pandas en los tests con `pytest.importorskip("pandas")` — descartada porque colisiona con el principio TDD del proyecto (tests deben ejercitar código real).

### Verificación pre-merge

Antes de mergear Phase 2, el usuario ejecuta desde su venv 3.11 (macOS o Windows UD):

```bash
source .venv/bin/activate   # o .venv\Scripts\activate en Windows
pytest tests/test_eda_loader.py tests/test_eda_inspect.py -v
# Opcional:
NBTEST=1 pytest tests/test_eda_notebook.py -v
jupyter nbconvert --execute notebooks/01_eda.ipynb --to html --output-dir docs/notebooks/
```

**[VERIFIED: Phase 1 patterns via STATE.md Key Decisions]**
**[VERIFIED: pyproject.toml already pins Python 3.11-only]**

## Project Constraints (from CLAUDE.md)

Directivas actionables extraídas de `CLAUDE.md` que el planner DEBE respetar:

1. **Stack locked:** Python 3.11, pandas 2.2.3 (NO 3.x), scikit-learn 1.8.0, numpy 2.2.x — no negociable
2. **No agregar nuevas deps:** todo lo necesario ya está en `requirements.txt` / `requirements-dev.txt` (Phase 1)
3. **Idioma:** docstrings en español cuando son cara-al-usuario; identificadores en inglés (Phase 1 pattern)
4. **GSD workflow:** cambios via `/gsd:execute-phase` — no Edit/Write sin plan activo
5. **TDD obligatorio:** commit RED (`test(...)`) antes de commit GREEN (`feat(...)`) para módulos code (Phase 1 §01-02 policy)
6. **Coverage:** `fail_under=95` branch (configurado en `pyproject.toml`)
7. **Paths:** usar `pathlib.Path` + `ids.config.DATA_*`, nunca string concatenation
8. **No Docker, no PyShark, no CICFlowMeter-Java** — ecosystem bans (CLAUDE.md "What NOT to Use")
9. **Seeds:** 42 desde `ids.config.SEED`
10. **Sync commits triples** (cuando aplica): código + tests + doc en un solo commit (Phase 1 §01-02 §9 pattern)

## Runtime State Inventory

**No aplica:** Phase 2 es greenfield (crear notebook + helpers nuevos). No hay renames, refactors, o migraciones. Omitido.

## Common Pitfalls

### Pitfall 1: `nbconvert --execute` timeout en modo real (LYCOS)

**What goes wrong:** `nbconvert` default timeout es 30s/celda. Cargar 8 CSVs de LYCOS (~1.5 GB descomprimidos) en pandas puede tomar 60-120s en un laptop de lab.
**Why it happens:** pandas `read_csv` en archivos grandes sin `chunksize` carga todo en memoria, single-threaded.
**How to avoid:** Ejecutar con `--ExecutePreprocessor.timeout=300`. Documentar en docstring del notebook. Para subsample: el notebook usa `SAMPLE_SIZE=500_000` (D-17) en modo real → `df = df.sample(n=SAMPLE_SIZE, random_state=42)` reduce memoria.
**Warning signs:** `CellTimeoutError` en stderr de nbconvert.

### Pitfall 2: Seaborn/matplotlib muta estado global entre celdas

**What goes wrong:** Una celda configura `plt.style.use('ggplot')` o `sns.set_theme(...)`, ejecutas notebook dos veces, segunda ejecución produce plots diferentes.
**Why it happens:** matplotlib rcParams son globales, no se resetean entre ejecuciones.
**How to avoid:** Configurar tema UNA VEZ en la celda [3] (config): `sns.set_theme(style="whitegrid", palette="deep")`. No cambiar style en otras celdas. Cerrar figuras con `plt.close('all')` al final del notebook.
**Warning signs:** Plots con colores diferentes entre runs; HTML export varía.

### Pitfall 3: pandas 2.2 `FutureWarning` en ejecución

**What goes wrong:** pandas 2.2.3 emite `FutureWarning` para cosas deprecated en 3.0 (que NO usaremos). nbconvert las captura y el HTML exportado las muestra — ruido en el entregable académico.
**Why it happens:** `df.fillna(method='ffill')`, `df.append(...)`, `pd.Series(dtype='int').sum()` en algunas operaciones legacy emiten warnings.
**How to avoid:** En celda [2] (imports): `import warnings; warnings.filterwarnings("ignore", category=FutureWarning, module="pandas")`. Alternativa más limpia: usar sólo la API actual (no `.append`, usar `pd.concat`).
**Warning signs:** HTML con `FutureWarning:` visible.

### Pitfall 4: `df.corr()` incluye columna no-numérica y falla o genera NaN

**What goes wrong:** Pasado `df.corr()` sobre DataFrame con `Label`, `Source IP` → pandas 2.x ahora falla con `ValueError` (antes devolvía NaN silencioso).
**Why it happens:** pandas 2.x cambió default a `numeric_only=True` para métodos de reducción, pero `corr` lanza si hay ambigüedad.
**How to avoid:** Siempre `df.select_dtypes(include='number').corr()` o `df.corr(numeric_only=True)` explícito.
**Warning signs:** `TypeError: could not convert string to float`.

### Pitfall 5: CSV de LYCOS tiene BOM (Byte Order Mark) al inicio

**What goes wrong:** La primera columna aparece como `\ufeffFlow ID` en lugar de `Flow ID`, rompiendo `drop_leakage_features` (busca `Flow ID` exacto).
**Why it happens:** Algunos exportadores Windows (Excel, CICFlowMeter original en Windows) agregan BOM UTF-8.
**How to avoid:** `pd.read_csv(path, encoding="utf-8-sig")` elimina el BOM automáticamente. O `df.columns = df.columns.str.strip().str.replace('\ufeff', '', regex=False)`.
**Warning signs:** `KeyError: 'Flow ID'` al dropear, pero `'Flow ID' in df.columns.tolist()` parece True visualmente.

### Pitfall 6: Fixture sintético produce correlaciones degeneradas

**What goes wrong:** Fixture con features independientes lognormales → matrix de correlación con valores uniformes en ~0, heatmap demo es aburrido.
**Why it happens:** `np.random.default_rng` sin correlación inducida entre features.
**How to avoid:** Correlar 2-3 features deliberadamente en `synth_cicids` — ej. `Total Fwd Packets` y `Total Length of Fwd Packets` comparten el mismo `rng.lognormal` scaled. Así el heatmap muestra una celda destacada → visualmente didáctico.
**Warning signs:** Heatmap casi uniforme; feedback visual pobre en el HTML.

### Pitfall 7: Variante Inf pura vs Inf+NaN dan conteo distinto

**What goes wrong:** `df.isna().sum()` NO cuenta `np.inf` (Inf no es NaN). Notebook reporta "0 NaN" pero hay Inf ocultos.
**Why it happens:** `np.inf` es un float válido, no missing.
**How to avoid:** Siempre hacer `df_clean = df.replace([np.inf, -np.inf], np.nan)` ANTES de `isna().sum()`. El notebook debe tener una celda markdown explicando este patrón (es un hallazgo pedagógico per se).
**Warning signs:** Notebook reporta 0 missing pero Phase 3 fallará en MinMaxScaler.

## Code Examples

### `load_or_synth` — decisión real-vs-fixture

```python
# Source: inferencia del equipo Phase 1 pattern (scripts/verify_capture.py lazy loading)
from pathlib import Path
from typing import Literal, Tuple
import pandas as pd

def load_or_synth(
    data_dir: Path,
    n_rows: int = 5000,
    seed: int = 42,
) -> Tuple[pd.DataFrame, Literal["real", "synth"]]:
    """Carga el dataset real si existe, o genera fixture sintético.

    Retorna (DataFrame, modo) donde modo ∈ {'real', 'synth'}.
    """
    if data_dir.exists():
        csvs = sorted(data_dir.glob("*.csv"))
        if csvs:
            return _load_real(csvs), "real"
    return _synth_cicids(n_rows=n_rows, seed=seed), "synth"


def _load_real(csvs: list[Path]) -> pd.DataFrame:
    dfs = []
    for path in csvs:
        try:
            df = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
        except UnicodeDecodeError:
            df = pd.read_csv(path, encoding="latin-1", low_memory=False)
        dfs.append(df)
    out = pd.concat(dfs, ignore_index=True)
    out.columns = out.columns.str.strip()  # defensive: elimina whitespace en headers
    return out
```

### `normalize_labels` — BENIGN vs Benign

```python
# Source: idiomático pandas 2.2.3
def normalize_labels(labels: pd.Series) -> pd.Series:
    """Normaliza etiquetas: trim, upper-case, unifica BENIGN variants."""
    return labels.str.strip().str.upper()
```

### `inspect_issues` — detección en una llamada

```python
# Source: composición idiomática pandas
from dataclasses import dataclass
import numpy as np
import pandas as pd

@dataclass(frozen=True)
class IssuesReport:
    n_rows: int
    n_duplicates: int
    n_infs_by_col: dict[str, int]
    n_nans_by_col: dict[str, int]
    label_distribution: dict[str, float]

def inspect_issues(df: pd.DataFrame, label_col: str = "Label") -> IssuesReport:
    """Informe cuantitativo de los bugs conocidos de CICIDS2017."""
    df_clean = df.replace([np.inf, -np.inf], np.nan)
    numeric = df.select_dtypes(include="number")
    return IssuesReport(
        n_rows=len(df),
        n_duplicates=int(df.duplicated().sum()),
        n_infs_by_col={
            col: int(np.isinf(df[col]).sum())
            for col in numeric.columns
            if np.isinf(df[col]).any()
        },
        n_nans_by_col={
            col: int(df_clean[col].isna().sum())
            for col in df_clean.columns
            if df_clean[col].isna().any()
        },
        label_distribution=(
            (df[label_col].value_counts(normalize=True) * 100).round(2).to_dict()
        ),
    )
```

### Integración WLAN (lazy scapy)

```python
# Source: patrón Phase 1 scripts/verify_capture.py
from pathlib import Path

def count_pcap_frames(pcap_path: Path) -> int | None:
    """Cuenta frames en un .pcap si el archivo existe. None si no existe o scapy falta."""
    if not pcap_path.exists():
        return None
    try:
        from scapy.all import rdpcap  # lazy import — no falla en dev host sin scapy
    except ImportError:
        return None
    return len(rdpcap(str(pcap_path)))

# En el notebook:
deauth = count_pcap_frames(Path("data/raw/captures/deauth_80211.pcap"))
benign_wlan = count_pcap_frames(Path("data/raw/captures/benign_wlan.pcap"))
if deauth is not None:
    print(f"deauth_80211.pcap: {deauth} frames")
else:
    print("deauth_80211.pcap no presente — ver docs/capture_procedure.md (DATA-02)")
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `pd.Pipeline.fillna(method='ffill')` | `.ffill()` directo | pandas 2.1 | FutureWarning si se usa viejo |
| `df.append(other)` | `pd.concat([df, other])` | pandas 2.0 | DeprecationWarning |
| `df.corr()` sin `numeric_only` | `df.corr(numeric_only=True)` o `df.select_dtypes('number').corr()` | pandas 2.0 | Ahora lanza ValueError con columnas mixtas |
| Keras `model.save('foo.h5')` | `model.save('foo.keras')` | Keras 3 (2024) | No aplica a esta fase; Phase 4 |
| `pickle.load` para sklearn | `joblib.load` | sklearn ≥1.0 recomienda joblib | No aplica a esta fase |

**Deprecated/outdated (no usar en el notebook):**
- `%matplotlib notebook` → usar default `inline` o simplemente omitir
- `sns.set()` → `sns.set_theme(...)`
- `pd.options.mode.chained_assignment = 'raise'` → usar `.copy()` explícito

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | LYCOS distribuye ~8 CSVs (uno por archivo PCAP, equivalente a CIC) | §1 | BAJO — `glob("*.csv")` tolera cualquier número; verificación empírica en lab UD |
| A2 | La lista exacta de 21 features miscalculados no está en la web pública; sólo categorías | §2 | BAJO — el notebook cita categorías + Engelen GitHub; evaluador académico acepta cita por categoría |
| A3 | Cuenta final de 21 es agregación de los ~34 nombres listados en categorías | §2 | BAJO — el notebook documenta que "Engelen reporta 21" con cita, no enumera 34 |
| A4 | LYCOS features count = 82 (vs 80+ original) | §1 | BAJO — citado en ACM paper, no crítico para el plan |
| A5 | Distribución CIC estándar: BENIGN ~83%, DoS Hulk ~8%, PortScan ~5.6% | §4 | BAJO — valores con tolerancia ±2%; LYCOS puede haber re-etiquetado |
| A6 | LYCOS usa `.` como separador decimal (no `,`) | §8 | MEDIO — si falla carga en lab, probar `decimal=","`; documentar en pitfall |
| A7 | Sample size 500k del CONTEXT D-17 Phase 1 es suficientemente representativo | §6 | BAJO — estándar en literatura IDS; notebook es parametrizable |
| A8 | Tests requieren venv 3.11 activo (pandas importable) a partir de Phase 2 | §9 | BAJO — es la situación esperada; Phase 1 fue la última sin deps-heavy tests |

**Si el table está vacío:** All claims were verified or cited — no user confirmation needed.

**No está vacío.** 8 assumptions. Riesgos mitigados por diseño (glob tolerante, valores con tolerancia, fallback de encoding).

## Open Questions

1. **¿El evaluador académico exige la lista verbatim de los 21 features de Engelen, o acepta citación + categorías?**
   - What we know: paper IEEE del estudiante (§V) cita Engelen pero no enumera los 21 individualmente
   - What's unclear: si el docente Octavio Salcedo espera la enumeración literal
   - Recommendation: El notebook cita el paper Engelen por nombre + DOI + URL GitHub, enumera categorías + nombres representativos por categoría (~15 features nombrados explícitamente), y agrega una nota: "La lista completa de 21 features está en Engelen et al. 2021 Table II, accesible en [GitHub](https://github.com/GintsEngelen/CICFlowMeter) — el scope de este EDA es demostrar su impacto empírico." Si el evaluador pide más, es escalación post-entrega.

2. **¿Subsample de 500 k (D-17) aplica al EDA o sólo al training de Phase 4?**
   - What we know: D-17 fue escrito pensando en iteración durante training
   - What's unclear: si para EDA se carga el dataset completo (~2.8M rows) o el subsample
   - Recommendation: El notebook usa `SAMPLE_SIZE=500_000` tanto para EDA como para training (coherencia + HTML size manejable). Documentar en celda que los hallazgos distribucionales son reproducibles sobre el full dataset (misma seed de sample).

## Environment Availability

| Dependency | Required By | Available (dev host) | Version | Fallback |
|------------|------------|----------------------|---------|----------|
| pandas 2.2.3 | helpers + notebook | ✗ (dev host es 3.14, sin venv activo) | — | Ejecutar tests en venv 3.11 del usuario |
| numpy 2.2.x | helpers + fixture | ✗ (dev host sin venv) | — | Idem |
| jupyter/nbconvert | ejecutar notebook | ✗ (dev host sin venv) | — | Idem; `NBTEST=1` gate para tests notebook |
| scapy 2.7.0 | conteo frames WLAN (opcional) | ✗ (dev host sin venv) | — | Lazy import; helper retorna `None` si falta |
| LYCOS dataset (1.5 GB) | notebook modo "real" | ✗ (no descargado) | — | **Fixture sintético** (diseñado en §5) |
| Capturas WLAN (`deauth_80211.pcap`, `benign_wlan.pcap`) | integración WLAN | ✗ (DATA-02 deferred) | — | Notebook imprime placeholder referenciando `docs/capture_procedure.md` |
| matplotlib, seaborn | plots | ✗ (dev host sin venv) | — | Idem pandas — requieren venv |

**Missing dependencies with no fallback:** Ninguno bloqueante. Todo tiene fallback diseñado.

**Missing dependencies with fallback:**
- Dataset LYCOS → fixture sintético (§5)
- Capturas WLAN → placeholder markdown
- Stack Python ML → tests requieren venv 3.11 del usuario (no bloquea plan; bloquea validación)

**Implicación:** Claude **puede generar todos los archivos** (helpers, tests, notebook, fixture generator) sin tener pandas instalado. La **verificación en verde** de los tests y ejecución del notebook requiere el venv 3.11 del usuario (correr antes de merge).

## Security Domain

> `security_enforcement` no está explícito en `config.json` (ausente → default enabled). Scope mínimo aquí: EDA es read-only sobre datasets locales + 1 notebook.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes (light) | `pd.read_csv` con `low_memory=False`; validación de encoding; validación de schema en `_load_real` (columnas esperadas) — defensa contra CSV malformado |
| V6 Cryptography | no | Ya cubierto por `scripts/download_data.py` (SHA256 hash check) — fuera de scope de esta fase |

### Known Threat Patterns for pandas EDA + Jupyter

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| CSV con bytes malformados causa crash del notebook | Denial of Service | `try/except UnicodeDecodeError` con fallback latin-1 |
| CSV con filas con número diferente de columnas | Tampering (silent) | `pd.read_csv(low_memory=False)` + validar `df.columns` contra schema esperado |
| Jupyter notebook ejecuta código arbitrario si evaluador abre uno malicioso | Elevation of Privilege | Fuera de scope (control operacional — evaluador sólo abre nuestros notebooks) |
| Fixture generador produce PII ficticia | Information Disclosure | IPs en el fixture son RFC 1918 (192.168.x.x); no PII real |

**Nivel de riesgo para esta fase: BAJO.** Los controles aplicables son triviales y ya descritos en `_load_real`.

## Plan Decomposition Hint

Recomendación: **3 plans**, con la opción de condensarse a 2 si el planner ve sobre-ingeniería.

### Opción A (recomendada) — 3 plans, fine-grained

| Plan | Scope | Wave | Depends on |
|------|-------|------|-----------|
| **02-01** | Helpers `src/ids/eda/loader.py` + `src/ids/eda/inspect.py` + `src/ids/eda/__init__.py` + 20 tests unitarios | 1 | Phase 1 |
| **02-02** | Notebook `notebooks/01_eda.ipynb` (26 celdas) + test condicional `tests/test_eda_notebook.py` (NBTEST=1 gate) + export HTML a `docs/notebooks/01_eda.html` | 2 | 02-01 |
| **02-03** | Integración WLAN (celdas 23-24 del notebook) + celda resumen final (25-26) + README snippet "cómo re-ejecutar el EDA" | 2 | 02-01; *independiente de 02-02 en código* pero mergea celdas en el mismo notebook → secuencial en la práctica |

**Tradeoff:** 02-03 tiene baja complejidad pero toca el mismo archivo `01_eda.ipynb` que 02-02 → en la práctica no es paralelizable en wave 2; si el planner prefiere claridad operativa, puede fusionar 02-02 + 02-03.

### Opción B — 2 plans, coarse-grained

| Plan | Scope | Wave | Depends on |
|------|-------|------|-----------|
| **02-01** | Helpers (`src/ids/eda/*.py`) + 20 tests unitarios | 1 | Phase 1 |
| **02-02** | Notebook completo 26 celdas (carga, EDA, known issues, dropped features, WLAN, resumen) + test condicional nbconvert + export HTML | 2 | 02-01 |

**Tradeoff:** Un solo plan grande (~3-4 tareas) vs dos planes medianos. Reduce overhead de context-switching para Claude; aumenta scope de un commit de implementación.

### Recomendación operativa

**Optar por Opción B (2 plans).** Razones:
1. El notebook es un solo artefacto atómico — partirlo entre 2 plans introduce merge conflicts artificiales
2. Phase 1 completó 5 plans; ritmo ~3 min/plan sugiere que el ratio "plan overhead / trabajo real" favorece planes menos numerosos
3. Los tests del helper son el único gate crítico; una vez verdes, el notebook es trabajo lineal

## Sources

### Primary (HIGH confidence)

- **Engelen, G., Rimmer, V., Joosen, W.** "Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study." IEEE S&P Workshops (WTMC 2021). https://ieeexplore.ieee.org/document/9474286
- **Engelen WTMC 2021 extended documentation** — https://intrusion-detection.distrinet-research.be/WTMC2021/tools_datasets.html
- **Engelen fixed CICFlowMeter** — https://github.com/GintsEngelen/CICFlowMeter
- **Lanvin, M. et al.** "From CIC-IDS2017 to LYCOS-IDS2017: A corrected dataset for better performance." ACM WI-IAT 2021. https://dl.acm.org/doi/fullHtml/10.1145/3486622.3493973
- **LYCOS-IDS2017 landing** — https://lycos-ids.univ-lemans.fr/
- **LYCOS-IDS2017 GitHub mirror** — https://github.com/17204612710214/lycos-ids2017
- **CICIDS2017 official** — https://www.unb.ca/cic/datasets/ids-2017.html
- **CLAUDE.md** — stack lock (pandas 2.2.3, jupyterlab 4.5.6)
- **Phase 1 RESEARCH.md §4** — LYCOS URL verified
- **pyproject.toml** — `requires-python = ">=3.11,<3.12"`, `fail_under=95`
- **src/ids/config.py** — `DATA_CICIDS`, `DATA_CAPTURES`, `SEED=42`
- **scripts/download_data.py** — Phase 1 01-03 artifact

### Secondary (MEDIUM confidence)

- **CICIDS2017 class distribution** — WebSearch cross-referenced across [researchgate 329045441](https://www.researchgate.net/publication/329045441), [MDPI Sensors 2023](https://www.mdpi.com/1424-8220/23/20/8642) — percentages consistent across independent analyses
- **CICIDS2017 file listing** — WebSearch consolidated from UNB + [HuggingFace c01dsnap/CIC-IDS2017](https://huggingface.co/datasets/c01dsnap/CIC-IDS2017) + [rokibulroni/CIC-IDS-2017-Dataset](https://github.com/rokibulroni/CIC-IDS-2017-Dataset)

### Tertiary (LOW confidence)

- **LYCOS exact archive URL path** — `lycos-ids.univ-lemans.fr/dataset/lycos-ids2017.zip` no verified by Claude (no download attempted); marked [ASSUMED] in Phase 1 RESEARCH.md §4
- **Exact list of 21 miscalculated features** — not publicly enumerated in open web; Engelen paper Table II is behind IEEE paywall; repo GitHub contains fix code but not a tabular list; Claude infers categorical mapping

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — locked in Phase 1; no new deps; pandas 2.2.3 battle-tested
- Architecture (module layout): HIGH — mirrors Phase 1 `src/ids/risk/` pattern
- Pitfalls: HIGH — pandas 2.2 pitfalls are documented; CICIDS2017 gotchas cross-referenced
- LYCOS file structure: MEDIUM — inference from Lanvin 2022 paper; not empirically verified
- Engelen 21-features exact list: LOW — categories verified, literal enumeration not available in open sources

**Research date:** 2026-04-19
**Valid until:** 2026-05-19 (30 days — stack is stable; LYCOS availability is the only TTL-sensitive item; Engelen paper is historical literature)

---

*Phase 2 research complete. Planner can proceed to create 02-01-PLAN.md (helpers + tests) and 02-02-PLAN.md (notebook + optional integration).*
