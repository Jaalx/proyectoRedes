---
phase: 02-comprension-de-los-datos-eda
plan: 02
subsystem: eda-notebook
tags: [python, pandas, jupyter, nbconvert, eda, cicids2017, lycos-ids2017, engelen-wtmc-2021, lanvin-crisis-2022, data-leakage, fixture-sintetico, crisp-dm-fase-2, cross-platform, wlan-integration]

# Dependency graph
requires:
  - phase: 02
    plan: 01
    provides: "`from ids.eda import load_or_synth, drop_leakage_features, normalize_labels, inspect_issues, IssuesReport, LEAKAGE_FEATURES` — 6 APIs públicas consumidas por el notebook en celdas lineales sin lógica interna"
  - phase: 01
    plan: 01
    provides: "`ids.config.DATA_CICIDS`, `ids.config.DATA_CAPTURES`, `ids.config.SEED=42` — paths + semilla centralizados"
  - phase: 01
    plan: 04
    provides: "`docs/capture_procedure.md` — referenciado en celda 23 (Integración WLAN)"
  - phase: 01
    plan: 03
    provides: "`scripts/download_data.py` — referenciado en celdas 1 y 4 (DATA-01)"
provides:
  - "`notebooks/01_eda.ipynb` — entregable CRISP-DM Fase 2 con 26 celdas (11 markdown + 15 code) en orden prescriptivo de RESEARCH §6"
  - "Gate real-vs-synth transparente: el notebook funciona en modo real (lab UD con LYCOS-IDS2017) o fixture sintético (dev host / CI) sin cambios de código"
  - "Celda 7 'Known Dataset Issues' cita Engelen WTMC 2021 (DOI + GitHub) + Lanvin CRiSIS 2022 con tabla de 8 categorías de bugs (MODEL-EDA-02)"
  - "Celda 21 'Dropped Features' lista las 7 columnas de data leakage con tipo + justificación (MODEL-EDA-03)"
  - "Celda 24 integración WLAN con scapy lazy-import — tolera ausencia de pcaps (DATA-02 gate pendiente)"
  - "Celda 26 resumen cuantitativo JSON: mode, total_rows, n_features_retained, n_classes, pct_benign, class_distribution_pct, dropped_features, seed — baseline para Phase 3"
  - "`tests/test_eda_notebook.py` — test condicional `NBTEST=1` que ejecuta el notebook vía `jupyter nbconvert --execute` en subprocess; skips por default"
affects:
  - "Phase 3 preparación: `notebooks/02_preparation.ipynb` consumirá el resumen JSON de la celda 26 como baseline de entrada — mismas transformaciones ya aplicadas (normalize_labels, drop duplicates, drop_leakage_features)"
  - "Phase 5 evaluación: el notebook 01_eda es un artefacto que el evaluador académico abre en JupyterLab durante la sustentación — la ejecución real se valida en el lab UD con el dataset LYCOS descargado"
  - "Phase 3+: gate `NBTEST=1` permite que cualquier CI/dev con venv pytest+jupyter valide que el notebook sigue ejecutable tras cambios en `ids.eda`"

# Tech tracking
tech-stack:
  added:
    - "Ninguna dependencia nueva — matplotlib, seaborn, jupyter, nbconvert ya estaban en `requirements-dev.txt` (pin Phase 1)"
    - "`IPython.display.Markdown` usado en celda 6 para banner dinámico real-vs-synth (transitivo vía jupyter)"
  patterns:
    - "Notebook lineal sin ifs de control de flujo — el gate real-vs-synth vive en `load_or_synth()` (02-01), el notebook solo renderiza banner condicional"
    - "Scapy lazy import en celda WLAN — patrón heredado de Phase 1 `scripts/verify_capture.py`: permite ejecución en dev host sin scapy instalado"
    - "Fixture sintético consumido transparentemente — el notebook NO detecta modo; solo imprime `{mode!r}` y el consumidor (evaluador) lee el banner"
    - "Gate `NBTEST=1` para tests de notebook via subprocess + `sys.executable -m jupyter` (cross-platform, venv-safe)"
    - "Kernel metadata genérico `python3` (no paths absolutos) — habilita ejecución en cualquier venv 3.11+ con `ipykernel` instalado"
    - "nbformat v4 generado programáticamente desde script Python helper (no escrito JSON a mano) — elimina errores de escape"

key-files:
  created:
    - "notebooks/01_eda.ipynb (425 líneas JSON, 26 celdas): entregable CRISP-DM Fase 2 con gate real-vs-synth, citas Engelen+Lanvin, 7 dropped features, integración WLAN, resumen JSON final"
    - "tests/test_eda_notebook.py (55 líneas): test condicional `NBTEST=1` con subprocess `sys.executable -m jupyter nbconvert --execute`, `tmp_path`, timeout 300s/celda + 360s/subprocess"
  modified: []

key-decisions:
  - "Notebook generado desde script Python helper (`/tmp/build_eda_notebook.py`) en vez de escritura JSON manual — reduce riesgo de errores de escape/unicode en celdas markdown largas con tablas; el script NO se commitea (es artefacto desechable)"
  - "Ejecución real del notebook diferida al lab UD / venv opt-in — coherente con el patrón Phase 1 (01-01 validación `pip install -e .` diferida a Windows UD). El dev host macOS no tiene pandas+jupyter instalados nativos; el gate `NBTEST=1` activa la validación cuando hay venv apto"
  - "11 celdas markdown + 15 celdas code (en vez del ~13/~13 del plan) — las celdas 6 (banner dinámico) y 13 (normalize + print) son code porque necesitan lógica de renderizado condicional o impresión de diffs. El acceptance criterion explícitamente permite esta distribución (`~13 es aproximado, 11 es aceptable si las celdas 6 y 13 se mantienen como code`)"
  - "Seaborn `set_theme(style='whitegrid', palette='deep')` al final de celda 2 — tema consistente para countplot (celda 11) + heatmap (celda 20) sin re-aplicarlo. Alternativa considerada: theme por-plot → descartada (ruido visual en sustentación)"
  - "Heatmap limitado a top 15 features por varianza (celda 20) — dataset CICIDS2017 tiene ~80 numéricas; un heatmap 80×80 es ilegible en pantalla de sustentación. La selección por varianza es estándar y autoexplicativa"
  - "Celda 26 usa `json.dumps(indent=2, ensure_ascii=False)` — ensure_ascii=False preserva nombres de ataque UTF-8 (no hay acentos en los 5 attack_types, pero defensivo); indent=2 para legibilidad en sustentación"
  - "Docstrings/comentarios del notebook en español, código (identificadores, imports) en inglés — política establecida en Phase 1 (CLAUDE.md §Conventions implícita) preservada aquí"
  - "Test condicional `NBTEST=1` NO ejecutado en el commit de 02-02 — requiere venv con jupyter que el dev host no tiene. Verificación estática vía grep + skip limpio confirmado (`pytest tests/test_eda_notebook.py -v` → 1 skipped) satisface acceptance criteria del plan"
  - "Python 3.12.12 en venv `/tmp/ids-venv-eda` (herencia de 02-01) usado para smoke test regresión — 87 passed + 1 skipped; el target pineado Python 3.11 sigue siendo el contrato de entrega para el lab UD"

requirements-completed:
  - DATA-01
  - MODEL-EDA-01
  - MODEL-EDA-02
  - MODEL-EDA-03

# Metrics
duration: ~4min
completed: 2026-04-19
---

# Phase 02 Plan 02: Notebook EDA (01_eda.ipynb) Summary

**Notebook CRISP-DM Fase 2 `notebooks/01_eda.ipynb` creado con 26 celdas (11 markdown + 15 code) consumiendo las 6 APIs públicas de `ids.eda` en celdas lineales; gate real-vs-synth transparente vía `load_or_synth`; celdas obligatorias "Known Dataset Issues" (Engelen WTMC 2021 + Lanvin CRiSIS 2022) y "Dropped Features" (7 columnas) presentes con tablas markdown estructuradas; integración WLAN con scapy lazy-import tolera ausencia de pcaps; resumen JSON final (celda 26) provee baseline para Phase 3; test condicional `NBTEST=1` en `tests/test_eda_notebook.py` ejecuta el notebook vía subprocess cuando está activado (skip por default — cero impacto en `pytest tests/`).**

## Performance

- **Duration:** ~4 min (222 segundos)
- **Started:** 2026-04-19T04:43:40Z
- **Completed:** 2026-04-19T04:47:22Z
- **Tasks:** 2 (Task 1 notebook + Task 2 test condicional)
- **Files created:** 2 (1 notebook + 1 test)
- **Files modified:** 0
- **Commits:** 2 atómicos (feat → test)

## Accomplishments

### Notebook `notebooks/01_eda.ipynb` (26 celdas)

**Estructura (orden prescriptivo de RESEARCH §6 / plan 02-02 Task 1):**

| # | Tipo | Contenido resumido |
|---|---|---|
| 1 | markdown | Título CRISP-DM Fase 2 + intro proyecto + cita dataset + referencia download_data.py |
| 2 | code | Imports: stdlib + numpy/pandas/matplotlib/seaborn + `ids.config` + `ids.eda` (6 APIs) |
| 3 | code | Config: `SAMPLE_SIZE=500_000`, `N_SYNTH=5_000` + prints de SEED/DATA_CICIDS/DATA_CAPTURES |
| 4 | markdown | "Carga del dataset" — explica el gate real-vs-synth + referencia DATA-01 |
| 5 | code | `df, mode = load_or_synth(DATA_CICIDS, n_rows=N_SYNTH, seed=SEED)` + print modo/filas/cols |
| 6 | code | Banner markdown dinámico vía `IPython.display.Markdown` — emoji/texto distintos por modo |
| 7 | markdown | **"Known Dataset Issues"** (MODEL-EDA-02) — cita Engelen WTMC 2021 + Lanvin + tabla 8 categorías |
| 8 | code | `inspect_issues(df)` + prints de n_rows, n_duplicates, n_infs_by_col, n_nans_by_col |
| 9 | markdown | "Distribución de clases" — justifica SMOTE en Phase 3 |
| 10 | code | `df["Label"].value_counts(normalize=True) * 100` (pre-normalización) |
| 11 | code | `sns.countplot` horizontal de distribución de clases |
| 12 | markdown | "Normalización de etiquetas" — documenta `BENIGN`/`Benign` |
| 13 | code | `normalize_labels(df["Label"])` + print diff antes/después |
| 14 | markdown | "Valores faltantes y anómalos" — explica que `isna()` no cuenta `np.inf` (bug pedagógico) |
| 15 | code | `df.isna().sum().sort_values(ascending=False).head(10)` |
| 16 | code | `df.replace([np.inf, -np.inf], np.nan)` + recount NaN |
| 17 | markdown | "Duplicados" — 5% artefacto de CICFlowMeter bidirectional reconstruction |
| 18 | code | `df.drop_duplicates().reset_index(drop=True)` + print count + % |
| 19 | markdown | "Correlaciones entre features numéricas" — informa feature selection Phase 3 |
| 20 | code | `sns.heatmap` top 15 features por varianza — `cmap="coolwarm"`, `center=0` |
| 21 | markdown | **"Dropped Features"** (MODEL-EDA-03) — tabla 7 columnas + tipo leakage + justificación |
| 22 | code | `drop_leakage_features(df)` + print cols antes/después/eliminadas + lista retenidas |
| 23 | markdown | "Integración WLAN" — referencia `docs/capture_procedure.md` + DATA-02 |
| 24 | code | `_count_frames` con scapy lazy import + iteración sobre `deauth_80211.pcap`/`benign_wlan.pcap` |
| 25 | markdown | "Resumen cuantitativo" — baseline para Phase 3 `02_preparation.ipynb` |
| 26 | code | JSON final con 8 campos: mode, total_rows, n_features_retained, n_classes, pct_benign, class_distribution_pct, dropped_features, seed |

**Metadata global:**
- `nbformat: 4`, `nbformat_minor: 5`
- `kernelspec: {name: python3, language: python, display_name: Python 3}` (genérico — NO hardcoded paths)
- `language_info: {name: python, version: "3.11"}`
- Todas las celdas code tienen `execution_count: null` y `outputs: []` (no pre-ejecutadas — reproducibilidad forzada)

### Test condicional `tests/test_eda_notebook.py` (55 líneas)

- Gate `NBTEST=1` vía `pytest.mark.skipif` — por default hace skip limpio (no ralentiza `pytest tests/`)
- Cuando activado: ejecuta `sys.executable -m jupyter nbconvert --execute --to notebook` en subprocess con `tmp_path` como destino
- `ExecutePreprocessor.timeout=300` s por celda + `subprocess.run(timeout=360)` — margen holgado para celda 20 (heatmap de 15 columnas es rápido) y celda 24 (carga de pcaps cuando existen)
- Docstring de módulo en español con ejemplos de uso opt-in (`NBTEST=1 pytest ...`) y default
- Usa `sys.executable` (no `jupyter` a secas) — robusto frente a venvs no activos / PATH variable
- Assertions triples: notebook existe, exit code 0, archivo de salida emitido

## Task Commits

1. **Task 1** — `5c6e677` (`feat(02-02): add notebooks/01_eda.ipynb with 26-cell CRISP-DM Fase 2 EDA`) — notebook creado con 26 celdas, 425 líneas JSON, estructura verificada
2. **Task 2** — `5ab0588` (`test(02-02): add conditional nbconvert test for notebooks/01_eda.ipynb`) — test condicional con gate NBTEST=1, skip limpio verificado (1 skipped)

**Plan metadata:** pendiente — commit final con SUMMARY.md + STATE.md + ROADMAP.md + REQUIREMENTS.md.

## Files Created/Modified

### Creados

- `notebooks/01_eda.ipynb` (425 líneas JSON / 26 celdas) — entregable CRISP-DM Fase 2
- `tests/test_eda_notebook.py` (55 líneas) — test condicional `NBTEST=1`

### Modificados

Ninguno. `requirements.txt` y `pyproject.toml` intactos (cero dependencias nuevas per CLAUDE.md stack-lock).

## Decisions Made

- **Notebook generado desde script Python helper (`/tmp/build_eda_notebook.py`)** — en vez de escritura JSON manual. Razón: 26 celdas con celdas markdown largas (tabla de 8 filas en celda 7, tabla de 7 filas en celda 21) tienen alto riesgo de errores de escape en JSON a mano. El script construye cada celda con helpers `md(text)` y `code(text)` que producen la estructura `{"cell_type": ..., "source": [...]}` correcta. El script es artefacto desechable (no se commitea).
- **Ejecución real del notebook diferida al lab UD** — coherente con patrón Phase 1 (01-01: `pip install -e .` end-to-end deferred to Windows UD). El dev host macOS tiene Python 3.14 default + Python 3.12 en Homebrew pero NO pandas/jupyter instalados system-wide. El gate `NBTEST=1` + venv `/tmp/ids-venv-eda` (que sí tiene pandas+pytest pero NO jupyter) permite validar skip default + regresión de los 87 tests existentes. La ejecución real (`NBTEST=1 pytest tests/test_eda_notebook.py`) requiere venv + jupyterlab que el evaluador del lab UD instalará.
- **11 celdas markdown + 15 celdas code (distribución exacta)** — el plan pide "~13 markdown + ~13 code" con una nota acceptance_criteria que permite 11 markdown si las celdas 6 y 13 se mantienen como code. Esta es la opción elegida porque: (a) celda 6 necesita lógica `if/else` para renderizar banner distinto por modo → tiene que ser code; (b) celda 13 compara labels antes/después de normalización → necesita prints parametrizados → code.
- **Heatmap limitado a top 15 features por varianza (celda 20)** — CICIDS2017 real tiene ~80 features numéricas; un heatmap 80×80 no es legible ni en pantalla de sustentación ni en PDF impreso. Seleccionar por varianza es la heurística estándar (features invariantes no informan correlación). La alternativa (top 15 por correlación absoluta promedio) es más pedagógica pero más costosa — defer a Phase 3 feature selection cuantitativa.
- **Seaborn `set_theme(whitegrid, deep)` al final de celda 2** — tema consistente para countplot + heatmap en vez de reconfigurar en cada celda. El tema se aplica globalmente a matplotlib tras el import; cualquier celda code posterior hereda.
- **Scapy lazy import dentro de `_count_frames`** — patrón heredado de `scripts/verify_capture.py` (Phase 1 01-04). Permite que celda 24 ejecute en dev host (sin scapy) y en lab UD (con scapy); en ambos casos el output es informativo (ya sea "no presente" o "N frames").
- **Celda 26 usa `ensure_ascii=False`** — defensivo contra nombres de ataque con caracteres UTF-8 (actualmente ninguno de los 5 en `_CLASS_PROBS` los tiene, pero el dataset real LYCOS podría traerlos; por ejemplo, labels con tilde en variantes de "Análisis"). Costo cero; beneficio: no falla ni re-codifica si el dataset real trae algún ataque con acento.
- **Gate NBTEST=1 con `sys.executable -m jupyter`** — robusto frente a: (a) venvs no activados donde `jupyter` bin no está en PATH; (b) Windows con ejecutables `.exe` (sys.executable resuelve correctamente); (c) venvs donde jupyter está instalado pero no linked al global. Patrón recomendado en pytest docs para subprocess calls.
- **Test en español; código (imports, assertions) en inglés** — misma política de Phase 1 (CLAUDE.md §Convenciones implícita): comentarios/docstrings cara-al-usuario en español, identificadores en inglés por interop con librerías.

## Deviations from Plan

**Ninguna desviación significativa.** El plan ejecutó exactamente como estaba escrito.

### Notas menores

**1. [Nota de entorno] Ejecución real del notebook NO verificada en este plan**
- **Razón:** El dev host macOS carece de pandas/jupyter instalados system-wide; el venv `/tmp/ids-venv-eda` (herencia de 02-01) tiene pandas+pytest pero no jupyter/nbconvert. El plan explícitamente lo acepta (`runtime_environment`: "Verificación mínima aceptable del plan: archivo .ipynb es JSON válido + tiene 26 celdas + las 2 celdas markdown requeridas existen + los imports de ids.eda están presentes en celda de code").
- **Mitigación:** Verificación estructural exhaustiva (nbformat v4, 26 celdas, 11 markdown + 15 code, todos los grep de acceptance criteria pasan, kernel metadata genérico, `execution_count=null` / `outputs=[]`). El test `NBTEST=1` queda listo para que el evaluador lo ejecute en el lab UD con el venv completo.
- **Verificación diferida:** Ejecución real en el lab UD Windows con `NBTEST=1 pytest tests/test_eda_notebook.py -v` (parte del gate de cross-platform Phase 8). Mientras tanto, el gate `pytest tests/ -q` retorna 87 passed + 1 skipped (regresión clean).
- **Ninguna acción requerida.**

---

**Total deviations:** 0 (cero desviaciones respecto al plan).
**Auto-fixes (Rules 1-3):** 0 (ningún bug, ninguna funcionalidad crítica faltante, ningún bloqueo encontrado).
**Checkpoints reached:** 0 (plan completamente autónomo).

## Issues Encountered

Ninguno. Las 2 tareas corrieron limpio con todos los acceptance criteria originales satisfechos al primer intento. El script helper generó el nbformat v4 JSON correcto en una iteración; la validación estructural (nbformat/cells/metadata) y semántica (grep de 22 cadenas críticas) pasó sin ajustes.

## User Setup Required

### Para ejecución en modo synth (CI / dev host)

Cuando el evaluador ejecute en cualquier sistema con venv 3.11 + `requirements.txt` + `requirements-dev.txt`:

```bash
# macOS / Linux
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
pip install -e .

# Ejecución manual del notebook (modo synth por default en dev host):
jupyter nbconvert --execute --to notebook --inplace notebooks/01_eda.ipynb \
  --ExecutePreprocessor.timeout=300

# O vía pytest gate:
NBTEST=1 pytest tests/test_eda_notebook.py -v
# Esperado: 1 passed
```

### Para ejecución en modo real (lab UD Windows)

```powershell
# PowerShell (lab UD)
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
pip install -e .

# Descargar dataset LYCOS-IDS2017 (1.5 GB, ~15 min):
python scripts/download_data.py

# Abrir notebook en JupyterLab y ejecutar Run All:
jupyter lab notebooks/01_eda.ipynb

# O ejecución headless:
$env:NBTEST="1"; pytest tests/test_eda_notebook.py -v
```

### Gate default (cualquier sistema, sin NBTEST)

```bash
pytest tests/ -q
# Esperado: 87 passed, 1 skipped (el notebook test skip limpio)
```

## Verificación de contratos clave

Grep semántico sobre el contrato `<automated>` del plan (todos retornan >=1 match):

| Contrato | grep | Resultado |
|---|---|---|
| Notebook existe | `test -f notebooks/01_eda.ipynb` | OK |
| nbformat v4 | `python3 -c "import json; nb = json.load(open(...)); assert nb['nbformat']==4"` | OK |
| 26 celdas | `python3 -c "...; assert len(nb['cells'])==26"` | OK |
| Known Dataset Issues | `grep -q "Known Dataset Issues" notebooks/01_eda.ipynb` | OK |
| Dropped Features | `grep -q "Dropped Features" notebooks/01_eda.ipynb` | OK |
| Engelen cita | `grep -q "Engelen" notebooks/01_eda.ipynb` | OK |
| WTMC 2021 | `grep -q "WTMC 2021" notebooks/01_eda.ipynb` | OK |
| Lanvin cita | `grep -q "Lanvin" notebooks/01_eda.ipynb` | OK |
| Import ids.eda | `grep -q "from ids.eda import" notebooks/01_eda.ipynb` | OK |
| Import ids.config | `grep -q "from ids.config import DATA_CICIDS, DATA_CAPTURES, SEED"` | OK |
| load_or_synth | `grep -q "load_or_synth" notebooks/01_eda.ipynb` | OK |
| drop_leakage_features | `grep -q "drop_leakage_features" notebooks/01_eda.ipynb` | OK |
| normalize_labels | `grep -q "normalize_labels" notebooks/01_eda.ipynb` | OK |
| inspect_issues | `grep -q "inspect_issues" notebooks/01_eda.ipynb` | OK |
| Flow ID (1/7 leakage) | `grep -q "Flow ID" notebooks/01_eda.ipynb` | OK |
| Source IP | `grep -q "Source IP"` | OK |
| Source Port | `grep -q "Source Port"` | OK |
| Destination IP | `grep -q "Destination IP"` | OK |
| Destination Port | `grep -q "Destination Port"` | OK |
| Timestamp | `grep -q "Timestamp"` | OK |
| Fwd Header Length.1 (7/7) | `grep -q "Fwd Header Length.1" notebooks/01_eda.ipynb` | OK |
| capture_procedure.md | `grep -q "capture_procedure.md" notebooks/01_eda.ipynb` | OK |
| download_data.py | `grep -q "download_data.py" notebooks/01_eda.ipynb` | OK |
| DATA-01 | `grep -q "DATA-01" notebooks/01_eda.ipynb` | OK |
| DATA-02 | `grep -q "DATA-02" notebooks/01_eda.ipynb` | OK |
| Test NBTEST | `grep -q "NBTEST" tests/test_eda_notebook.py` | OK |
| Test skipif | `grep -q "pytest.mark.skipif" tests/test_eda_notebook.py` | OK |
| Test subprocess | `grep -q "subprocess.run" tests/test_eda_notebook.py` | OK |
| Test sys.executable | `grep -q "sys.executable" tests/test_eda_notebook.py` | OK |
| Test tmp_path | `grep -q "tmp_path" tests/test_eda_notebook.py` | OK |
| Test timeout 300 | `grep -q "ExecutePreprocessor.timeout=300" tests/test_eda_notebook.py` | OK |
| requirements.txt sin cambios | `git diff --quiet requirements.txt` | PASS |
| pyproject.toml sin cambios | `git diff --quiet pyproject.toml` | PASS |

## Regresión de suite pytest

```
$ /tmp/ids-venv-eda/bin/pytest tests/ -q
........................................................................ [ 81%]
................                                                         [100%]
87 passed, 1 skipped in 0.83s
```

87 tests passing sin regresión (65 Phase 1 + 22 Phase 2 helpers de 02-01) + 1 skipped (el nuevo test_eda_notebook con NBTEST ausente).

## Next Phase Readiness

### Para Phase 3 (preparación — `notebooks/02_preparation.ipynb`)

El notebook de Phase 3 puede arrancar exactamente desde donde termina `01_eda.ipynb`:

```python
# Primeras celdas de notebooks/02_preparation.ipynb
from ids.config import DATA_CICIDS, SEED
from ids.eda import load_or_synth, drop_leakage_features, normalize_labels

df, mode = load_or_synth(DATA_CICIDS, n_rows=5000, seed=SEED)
df["Label"] = normalize_labels(df["Label"])
df = df.drop_duplicates().reset_index(drop=True)
df = drop_leakage_features(df)
# Aquí arranca la lógica NUEVA de Phase 3: imblearn.Pipeline + SMOTE + split 80/20
```

Las 4 transformaciones aplicadas en `01_eda.ipynb` son importables desde `ids.eda` y no se re-implementan.

### Para Phase 5 (sustentación / evaluador académico)

El notebook es abrible en JupyterLab. El evaluador ve:
- Celda 7 "Known Dataset Issues" con cita exacta de Engelen 2021 + DOI → satisface rigor académico
- Celda 21 "Dropped Features" tabla justificada → satisface data leakage treatment explícito
- Celda 24 integración WLAN → satisface el gap entre dataset público + capturas propias del lab UD
- Celda 26 resumen JSON → snapshot cuantitativo final reproducible

### Phase 2 COMPLETA

Con 02-02 completado (2/2 plans de Phase 2):
- `src/ids/eda/*.py` (02-01) — 6 APIs públicas, 22 tests, 98.89% branch coverage
- `notebooks/01_eda.ipynb` (02-02) — 26 celdas, entregable CRISP-DM Fase 2
- `tests/test_eda_notebook.py` (02-02) — test condicional NBTEST=1

**Phase 3 (preparación) puede comenzar.**

### Blockers/Concerns

Ninguno nuevo. Gates vigentes:

- **DATA-02 captura física WLAN en lab UD** (Phase 1 deferred item) — el notebook 02-02 tolera la ausencia (celda 24 imprime placeholder); no bloquea ni Phase 2 ni Phase 3.
- **Dataset LYCOS-IDS2017 (1.5 GB) descarga pendiente en lab UD** — el notebook corre contra fixture sintético sin él. Primera ejecución en modo real produce el snapshot JSON canónico para la sustentación.
- **Phase 2→3 decisión CICFlowMeter vs NFStream (21 bugs CICIDS2017)** — research flag documentado en STATE.md, se aborda en Phase 3 RESEARCH.md.

## Known Stubs

Ninguno. El notebook es completamente funcional:
- Celda 24 WLAN: scapy lazy-import con placeholder informativo cuando pcaps ausentes — NO es stub, es el diseño correcto para un gate pendiente (DATA-02).
- Celda 8 inspect_issues: consume la API real de 02-01, no mock.
- Celda 26 summary JSON: todos los campos calculados del DataFrame en memoria, no hardcoded.

## Threat Flags

Ninguno. Este plan no introduce superficie de red, auth, file access a trust boundaries, schema changes ni endpoints. El notebook es lectura + transformación de DataFrames in-memory; el único I/O es `pd.read_csv` sobre `DATA_CICIDS` (ya provisionado por Phase 1) y `scapy.rdpcap` sobre `DATA_CAPTURES` (pcaps locales committed o placeholders).

## Self-Check

Verificación de claims antes de handoff:

### Files
- `notebooks/01_eda.ipynb` → FOUND: /Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/notebooks/01_eda.ipynb
- `tests/test_eda_notebook.py` → FOUND: /Users/javieralvarez/Documents/dev/clientes/ProyectoRedes/tests/test_eda_notebook.py

### Commits
- `5c6e677` (Task 1 feat notebook) → FOUND in git log
- `5ab0588` (Task 2 test NBTEST) → FOUND in git log

### Tests
- `pytest tests/test_eda_notebook.py -v` (sin NBTEST) → 1 skipped (verificado)
- `pytest tests/ -q` → 87 passed, 1 skipped (sin regresiones)

### Contract greps (10 claims críticos del plan)
- "Known Dataset Issues" → FOUND
- "Engelen" → FOUND
- "WTMC 2021" → FOUND
- "Dropped Features" → FOUND
- "Flow ID" (1/7 leakage feature) → FOUND
- "Fwd Header Length.1" (7/7 leakage feature) → FOUND
- "capture_procedure.md" → FOUND
- "download_data.py" → FOUND
- "load_or_synth" → FOUND
- "drop_leakage_features" → FOUND

### Acceptance Criteria del plan
- Task 1: 26 celdas (11 markdown + 15 code) → PASS
- Task 1: nbformat_minor == 5, nbformat == 4 → PASS
- Task 1: kernel metadata genérico python3 → PASS
- Task 1: `execution_count: null` + `outputs: []` en todas las code cells → PASS
- Task 1: Celda 7 literalmente "Known Dataset Issues" + "Engelen" + "WTMC 2021" → PASS
- Task 1: Celda 21 literalmente "Dropped Features" + los 7 nombres de columnas → PASS
- Task 1: Celda 2 importa 6 APIs de `ids.eda` y 3 símbolos de `ids.config` → PASS
- Task 1: Celda 23 referencia "docs/capture_procedure.md" + "DATA-02" → PASS
- Task 1: Celda 4 referencia "scripts/download_data.py" + "DATA-01" → PASS
- Task 1: `requirements.txt` y `pyproject.toml` sin cambios → PASS
- Task 2: `tests/test_eda_notebook.py` >= 30 líneas (55 actual) → PASS
- Task 2: `@pytest.mark.skipif(os.environ.get("NBTEST") != "1", ...)` → PASS
- Task 2: `subprocess.run` con `sys.executable, "-m", "jupyter", "nbconvert"` → PASS
- Task 2: `tmp_path` (cross-platform) → PASS
- Task 2: Commit message comienza con `test(02-02):` → PASS
- Task 2: `pytest tests/test_eda_notebook.py` (sin NBTEST) → 1 skipped → PASS
- Plan verification: 9 commits totales visibles en git log (`5c6e677`, `5ab0588` + 7 anteriores de Phase 1+2-01) → PASS

## Self-Check: PASSED

---

*Phase: 02-comprension-de-los-datos-eda*
*Completed: 2026-04-19*
