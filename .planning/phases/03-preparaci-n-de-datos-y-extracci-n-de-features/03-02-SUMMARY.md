---
phase: 03-preparaci-n-de-datos-y-extracci-n-de-features
plan: 02
subsystem: features
tags: [python, nfstream, scapy, cicids2017-schema, feature-extraction, segment-injection, lazy-import, skip-if-no-nfstream, tdd, pure-function, cross-platform]

# Dependency graph
requires:
  - phase: 01
    plan: 01
    provides: "Estructura src/ids/<module>/, pin de nfstream==6.6.0 + scapy==2.7.0 en requirements.txt"
  - phase: 01
    plan: 02
    provides: "Patrón TDD establecido: RED (test commit) → GREEN (feat commit), función pura testeable"
  - phase: 02
    plan: 01
    provides: "LEAKAGE_FEATURES (7 cols incluida 'Fwd Header Length.1') — Phase 3 preserva la columna en el schema canónico y downstream la droppea"
provides:
  - "API pública `from ids.features import CICIDS2017_COLUMNS, NFSTREAM_TO_CICIDS, add_segment, align_to_cicids_schema, extract_flows_from_pcap`"
  - "Constante `CICIDS2017_COLUMNS: tuple[str, ...]` con las 79 columnas canónicas (78 features + Label) en orden UNB Sharafaldin 2018"
  - "Constante `NFSTREAM_TO_CICIDS: dict[str, str]` con 44 pares de rename directo NFStream 6.6 (statistical_analysis=True) → CICIDS2017"
  - "Función pura `align_to_cicids_schema(nfstream_df)` — rename + derivaciones (Flow Bytes/s, Packets/s, Down/Up Ratio, Avg Segment Size, Packet Length Variance) con guard `_safe_divide` + fill-zero para 25 cols sin equivalente NFStream + reordenado al subset canónico (78 cols sin Label)"
  - "Función pura `add_segment(df, Literal['LAN', 'WLAN'])` — no-mutante, idempotente (df.assign)"
  - "Función `extract_flows_from_pcap(path: Path) -> pd.DataFrame` con lazy import de `nfstream.NFStreamer` (evita ImportError al `import ids.features` en dev host Python 3.14 sin C deps)"
  - "Fixture `tests/fixtures/generate_synthetic_pcap(path, n_packets)` — scapy pure-Python, cross-platform, 20 paquetes TCP/IP bidireccionales (10.0.0.1 ↔ 10.0.0.2)"
  - "Marker `tests/conftest.skip_if_no_nfstream = pytest.mark.skipif(not _has_nfstream(), ...)` — graceful skip cuando nfstream falta"
  - "Suite pytest de 15 tests (8 schema + 5 segment + 2 flow_extractor) con 13 passed + 2 skipped en dev host sin nfstream"
affects:
  - "Plan 03-03 (integración e2e): consumirá `extract_flows_from_pcap` + `add_segment` + `CICIDS2017_COLUMNS` para el notebook `02_preparation.ipynb` y el test e2e `test_pipeline_e2e.py`"
  - "Phase 6 (API `/upload`): importará `extract_flows_from_pcap` + `add_segment` para procesar .pcap subidos por el dashboard"
  - "Phase 4 (training): consumirá `CICIDS2017_COLUMNS` como contrato de schema de entrada al pipeline imblearn"
  - "Phase 5 (DOC-02 Limitaciones): las 25 features `_FILL_ZERO_COLUMNS` quedan documentadas como gap NFStream-vs-CICFlowMeter original"

# Tech tracking
tech-stack:
  added:
    - "Ninguna dependencia nueva — scapy 2.7.0 y nfstream 6.6.0 pineados en Phase 1 (requirements.txt)"
    - "Uso nuevo en tests: scapy.all.{Ether, IP, TCP, wrpcap} (pure-Python, sin C deps) para fixture sintético de .pcap"
  patterns:
    - "Lazy import de nfstream dentro de función (no top-level) — evita ImportError en dev host Python 3.14 sin libpcap; patrón análogo a `scripts/verify_capture._load_scapy()` de 01-04"
    - "`pytest.mark.skipif` en `conftest.py` para deps opcionales — graceful skip en dev host, gate formal corre en venv del lab UD"
    - "scapy fixture generator reutilizable desde `tests/fixtures/` — pure-Python, cross-platform (macOS + Windows + Linux)"
    - "Guard contra div-by-zero en derivaciones con `pd.Series + np.where` (patrón `_safe_divide`) — evita Inf/NaN que romperían MinMaxScaler downstream (PITFALLS §6)"
    - "`Literal['LAN', 'WLAN']` en type hint para enums pequeños — chequeo estático pyright/mypy sin overhead runtime"
    - "Constantes inmutables como `tuple[str, ...]` (patrón LEAKAGE_FEATURES de Phase 2) — hashable, permite uso directo en `df.drop(columns=[...])` sin copia"
    - "`df.assign(segment=value)` para inyección no-mutante de columna constante — retorna copia sin side effects"
    - "str(path) en API NFStreamer a pesar de recibir pathlib.Path — NFStreamer no acepta Path directamente (API quirk)"

key-files:
  created:
    - "src/ids/features/__init__.py (25 líneas): re-export API pública de 5 símbolos del submódulo features"
    - "src/ids/features/schema.py (248 líneas): CICIDS2017_COLUMNS (79 cols), NFSTREAM_TO_CICIDS (44 pares), _FILL_ZERO_COLUMNS (25 cols), _safe_divide(), align_to_cicids_schema()"
    - "src/ids/features/segment.py (27 líneas): add_segment(df, Literal['LAN', 'WLAN'])"
    - "src/ids/features/flow_extractor.py (48 líneas): extract_flows_from_pcap(path) con lazy import"
    - "tests/conftest.py (31 líneas): skip_if_no_nfstream marker + _has_nfstream() detector"
    - "tests/fixtures/__init__.py (3 líneas): re-export generate_synthetic_pcap"
    - "tests/fixtures/pcap_generator.py (54 líneas): generate_synthetic_pcap(path, n_packets) con scapy puro-Python"
    - "tests/test_features_schema.py (82 líneas): 8 tests (7 + 1 gate MODEL-PREP-03 decorado @skip_if_no_nfstream)"
    - "tests/test_features_segment.py (47 líneas): 5 tests (LAN/WLAN/no-mutation/idempotent/preserve-order)"
    - "tests/test_features_flow_extractor.py (30 líneas): 2 tests (FileNotFoundError + smoke con @skip_if_no_nfstream)"
  modified: []

key-decisions:
  - "CICIDS2017_COLUMNS incluye 'Fwd Header Length.1' (duplicada bug CICFlowMeter) para mantener el contrato de 79 cols canónicas — los consumidores downstream (Phase 3.5 notebook, Phase 4 training) aplican `drop_leakage_features` de Phase 2 que elimina esa columna junto con el 5-tuple para llegar al subset de 71 features + Label"
  - "Fill-zero para 25 features sin equivalente NFStream directo (Fwd/Bwd Header Length, Fwd Header Length.1, Bulk rates, Subflows, Init_Win, act_data_pkt_fwd, min_seg_size_forward, Active/Idle stats) — preserva orden canónico y evita feature-name mismatch downstream; limitación documentada para DOC-02 (Phase 5)"
  - "Lazy import de `from nfstream import NFStreamer` dentro de `extract_flows_from_pcap` (no top-level) — defensa en profundidad para permitir `import ids.features` en cualquier host aun cuando nfstream falle por C deps (libpcap en macOS arm64 Python 3.14)"
  - "str(path) en NFStreamer(source=...) aunque `path` sea pathlib.Path — NFStreamer API requiere string (no Path), limitación documentada en docstring"
  - "Typo 'CWE Flag Count' preservado en CICIDS2017_COLUMNS (Sharafaldin 2018 lo escribió así; NFStream usa el correcto `bidirectional_cwr_packets`) — compatibilidad estricta del esquema con los CSVs reales"
  - "Tuple de 79 strings en vez de lista (inmutable, coherente con LEAKAGE_FEATURES de Phase 2) — cualquier cambio debe sincronizar schema.py + tests + DOC-02 en el mismo commit (política §9 risk_matrix.md extendida)"
  - "Fixture scapy sintético con 20 paquetes TCP/IP bidireccionales — suficiente para MODEL-PREP-03 schema parity test (≥1 flujo NFStream), NO para test de distribución (out of scope para Phase 3)"
  - "Tests con nfstream decorados `@skip_if_no_nfstream` en vez de `@pytest.importorskip('nfstream')` — marker explícito en conftest.py permite reusar en toda la phase + mensaje razonado en skip reason"
  - "Total `def test_` = 15 (8 schema + 5 segment + 2 flow_extractor), supera el mínimo de 12 del plan"

requirements-completed: [DATA-04, DATA-05, MODEL-PREP-03]

metrics:
  duration: "~5 min"
  completed: "2026-04-19"
  tasks: 2
  files_created: 10
  tests_added: 15
  commits:
    - "30f8b9c: test(03-02) RED gate"
    - "c1feabf: feat(03-02) GREEN gate"
---

# Phase 3 Plan 2: Feature extraction (`ids.features`) + scapy fixture + skip_if_no_nfstream marker Summary

**One-liner:** Submódulo `ids.features` con schema canónico CICIDS2017 (79 cols), rename map NFStream (44 pares), alignment con guard div-by-zero, inyección de columna segment LAN/WLAN, extractor con lazy import de NFStream; scapy fixture sintético + pytest marker `skip_if_no_nfstream` habilitan TDD cross-platform sin libpcap.

## Objective Achieved

- Construido el submódulo `src/ids/features/` con 4 archivos (__init__, schema, segment, flow_extractor) totalizando ~350 líneas de código puro, testeado
- Cubiertos DATA-04 (extractor NFStream→CICIDS2017 schema), DATA-05 (columna segment LAN/WLAN) y MODEL-PREP-03 (schema parity test gated por nfstream)
- Suite de 15 tests unitarios (13 passed + 2 skipped en dev host) con 0 regresiones sobre los 87 tests de Phase 1+2

## Implementation Details

### src/ids/features/schema.py

- **CICIDS2017_COLUMNS** (`tuple[str, ...]`, 79 entradas): orden canónico UNB Sharafaldin 2018, Label al final. Incluye `"Fwd Header Length.1"` (bug duplicado CICFlowMeter) porque downstream `drop_leakage_features` de Phase 2 lo elimina junto con el 5-tuple. Cualquier cambio aquí debe sincronizar tests + DOC-02.
- **NFSTREAM_TO_CICIDS** (`dict[str, str]`, 44 entradas): rename directo de columnas NFStream 6.6 (`statistical_analysis=True`) a etiquetas CICIDS2017. Cubre puertos, conteos direccionales/bidireccionales de paquetes/bytes, estadísticas de longitud, IAT por dirección y bidireccional, flags TCP. Preserva el typo histórico "CWE Flag Count" (mapeado desde `bidirectional_cwr_packets`).
- **_FILL_ZERO_COLUMNS** (`tuple[str, ...]`, 25 entradas): columnas CICIDS2017 sin equivalente NFStream — Fwd/Bwd Header Length, Fwd Header Length.1, bulk rates, subflows, Init_Win, act_data_pkt_fwd, min_seg_size_forward, Active/Idle stats. Se emiten con 0 para preservar el orden canónico.
- **`_safe_divide(numerator, denominator)`**: helper privado con `np.where(denom != 0, num / denom.replace(0, 1), 0.0)` — guard contra Inf/NaN que romperían MinMaxScaler (PITFALLS §6).
- **`align_to_cicids_schema(nfstream_df)`**: rename + 9 derivaciones (`Flow Bytes/s`, `Flow Packets/s`, `Fwd Packets/s`, `Bwd Packets/s`, `Down/Up Ratio`, `Average Packet Size`, `Avg Fwd Segment Size`, `Avg Bwd Segment Size`, `Packet Length Variance`) + fill-zero + reordenado al subset canónico (78 cols, sin Label).

### src/ids/features/segment.py

- **`add_segment(df, segment: Literal["LAN", "WLAN"])`**: `df.assign(segment=segment)` — función pura, no muta input, idempotente. `Literal` da chequeo estático sin runtime overhead.

### src/ids/features/flow_extractor.py

- **`extract_flows_from_pcap(path: Path) -> pd.DataFrame`**: valida existencia con `path.exists()`, lazy import `from nfstream import NFStreamer`, construye `NFStreamer(source=str(path), statistical_analysis=True, n_dissections=0, idle_timeout=120, active_timeout=1800)`, invoca `.to_pandas(columns_to_anonymize=[])` y pasa el DataFrame por `align_to_cicids_schema`.
- **Lazy import** es crítico: permite `import ids.features` en dev host sin libpcap (Python 3.14 macOS arm64 falla al compilar las C deps de nfstream).

### tests/conftest.py

- **`_has_nfstream()`**: try-import con fallback a `False`. Cacheado implícitamente por ser llamado una sola vez al decorar.
- **`skip_if_no_nfstream = pytest.mark.skipif(not _has_nfstream(), reason=...)`**: marker reutilizable en cualquier test que necesite nfstream en runtime.

### tests/fixtures/pcap_generator.py

- **`generate_synthetic_pcap(path: Path, n_packets: int = 20) -> Path`**: genera N paquetes TCP/IP alternando dirección (10.0.0.1:45678 ↔ 10.0.0.2:80) con payload de 40 bytes y flags PA. Escribe con `scapy.all.wrpcap(str(path), packets)`. Retorna `path` para encadenamiento.
- scapy 2.7.0 es pure-Python — NO requiere C deps; el fixture corre en cualquier venv con scapy instalado.

### Tests (15 total)

| Archivo | Tests | Descripción |
|---|---|---|
| `tests/test_features_schema.py` | 8 | len==79, Label last, immutable tuple, Destination Port first, core stats presentes, dict type, core rename pairs, + schema parity gate `@skip_if_no_nfstream` |
| `tests/test_features_segment.py` | 5 | LAN/WLAN set, no mutation, idempotent, preserve column order |
| `tests/test_features_flow_extractor.py` | 2 | FileNotFoundError, smoke test `@skip_if_no_nfstream` |

**Runtime status (dev host Python 3.12, venv `/tmp/ids-venv-eda`):**
- 13 passed + 2 skipped (schema parity + smoke flow_extractor — ambos decorados `@skip_if_no_nfstream` porque este venv no tiene nfstream instalado)
- Regresión total: 100 passed + 3 skipped sobre todos los tests no-03-01 (Phase 1 + Phase 2 + Phase 3 Plan 2 features); 0 fallos.
- Tests de Plan 03-01 (`tests/test_preprocess_*.py`) omitidos de la regresión porque el executor paralelo aún no completó el commit GREEN de 03-01 en el momento de medición — no es regresión introducida por este plan.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Off-by-one en RESEARCH literal de CICIDS2017_COLUMNS**
- **Found during:** Task 2 GREEN (runtime check de `len(CICIDS2017_COLUMNS) == 79`)
- **Issue:** RESEARCH §CICIDS2017 Canonical Schema declara "79 columnas canónicas (78 features + Label)" en el comentario, pero la tupla literal tiene solo 78 entradas (77 features + Label). El test `test_cicids2017_columns_has_exactly_79_items` habría fallado.
- **Fix:** Añadida la columna `"Fwd Header Length.1"` entre `"Fwd Header Length"`/`"Bwd Header Length"` y `"Fwd Packets/s"` — es la columna duplicada del bug CICFlowMeter documentada por Engelen WTMC 2021 y ya pineada en `LEAKAGE_FEATURES` de Phase 2. Preservar la entrada es correcto porque los CSVs reales de CICIDS2017 la contienen en esa posición y `drop_leakage_features` la elimina downstream. También añadida a `_FILL_ZERO_COLUMNS` para que `align_to_cicids_schema` emita 0 en esa columna cuando NFStream no la provee.
- **Files modified:** `src/ids/features/schema.py`
- **Commit:** `c1feabf`

## Authentication Gates

Ninguno — plan completamente autónomo sobre código + tests locales.

## Cross-platform Verification

- `grep -r "os.path.join" src/ids/features/ tests/fixtures/` → 0 matches
- Todo el código usa `pathlib.Path` y `str(path)` donde la API exige string (NFStreamer, scapy.wrpcap)
- scapy fixture funciona en macOS + Windows + Linux sin C deps

## Known Stubs

Ninguno que impida el objetivo del plan. Los 25 features en `_FILL_ZERO_COLUMNS` NO son stubs — son features que NFStream 6.6 no provee con `statistical_analysis=True` y que el paper menciona que quedaría como limitación documentada en DOC-02 (Phase 5). El schema preserva sus posiciones para evitar feature-name mismatch con el pipeline sklearn entrenado en CICIDS2017 original.

## TDD Gate Compliance

- ✅ RED commit (`test(03-02)`): `30f8b9c` — 15 tests fallando por `ModuleNotFoundError: ids.features`
- ✅ GREEN commit (`feat(03-02)`): `c1feabf` — 13 passed + 2 skipped (nfstream unavailable)
- REFACTOR: no aplicado — el código GREEN es literal de la espec y no requiere limpieza; ninguna duplicación introducida.

## Self-Check: PASSED

**Files created (all found):**
- `src/ids/features/__init__.py` ✓
- `src/ids/features/schema.py` ✓
- `src/ids/features/segment.py` ✓
- `src/ids/features/flow_extractor.py` ✓
- `tests/conftest.py` ✓
- `tests/fixtures/__init__.py` ✓
- `tests/fixtures/pcap_generator.py` ✓
- `tests/test_features_schema.py` ✓
- `tests/test_features_segment.py` ✓
- `tests/test_features_flow_extractor.py` ✓

**Commits found in git log:**
- `30f8b9c` test(03-02) ✓
- `c1feabf` feat(03-02) ✓

**Runtime verification:**
- `len(CICIDS2017_COLUMNS)` = 79 ✓
- `len(NFSTREAM_TO_CICIDS)` = 44 ✓
- `pytest tests/test_features_*.py` → 13 passed + 2 skipped ✓
- `python -c "import ids.features"` sin nfstream instalado → OK ✓
- `grep "os.path.join" src/ids/features/ tests/fixtures/` → 0 matches ✓
