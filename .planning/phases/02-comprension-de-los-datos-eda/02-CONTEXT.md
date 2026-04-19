# Phase 2: Comprensión de los Datos (EDA) - Context

**Gathered:** 2026-04-19
**Status:** Ready for planning
**Mode:** Auto-generated (discuss skipped via workflow.skip_discuss — autonomous chain continuing Phase 2-8)

<domain>
## Phase Boundary

Esta fase entrega el notebook CRISP-DM Fase 2 de EDA sobre CICIDS2017 (variante LYCOS-IDS2017). Desinfecta el dataset ANTES de que sus bugs contaminen la modelización: documenta los 21 features miscalculados (Engelen WTMC 2021), Inf/NaN en `Flow Bytes/s`, duplicados (~5%), normalización de etiquetas (`BENIGN` vs `Benign`), y la lista exhaustiva de features a descartar por data leakage. Integra las 2 capturas WLAN como contexto exploratorio.

**No entrega:** pipeline de preparación (Phase 3), entrenamiento (Phase 4), API o dashboard.

</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion

Todas las decisiones de implementación son discreción de Claude (discuss omitido por directiva de autonomía del usuario + `workflow.skip_discuss=true`). Guía:

**Locked por proyecto (PROJECT.md / CLAUDE.md / Phase 1):**
- D-15 (Phase 1): Dataset es **LYCOS-IDS2017** (no CICIDS2017 original), descargado con `scripts/download_data.py` ya funcional
- D-17 (Phase 1): Subsample estratificado (~500k filas) para iteración; `SAMPLE_SIZE` parametrizado en el notebook
- Python 3.11, pandas 2.2.3 (NO 3.x), seaborn/matplotlib, pathlib.Path para rutas
- Idioma español en celdas markdown (evaluador académico colombiano)
- JupyterLab 4.5.6 ya está en requirements-dev.txt
- Seeds=42 desde `ids.config.SEED`

**Gate crítico — ejecución sin dataset presente:**
El dataset LYCOS-IDS2017 (~1.5 GB) se descarga en el lab UD (operator gate de Phase 1). En el dev host de Claude (macOS) es probable que el dataset no esté presente. El notebook DEBE tener un fallback:

1. Si `data/raw/cicids2017/*.csv` existe → ejecutar EDA completo sobre el dataset real
2. Si NO existe → ejecutar sobre un **fixture sintético** stratified (~5k filas, mismas columnas, mismos tipos) que se genera on-the-fly en la primera celda
3. Una celda markdown prominente indica qué modo está activo y reitera los hallazgos esperados sobre el dataset real
4. `jupyter nbconvert --execute` debe funcionar en ambos modos → permite validación en CI-like y preserva reproducibilidad en el lab

**Decisiones concretas (Claude):**
- Notebook: `notebooks/01_eda.ipynb`
- Módulo de soporte (helpers reusables): `src/ids/eda/loader.py` (carga CSV LYCOS o fixture sintético), `src/ids/eda/inspect.py` (funciones de inspección: nulos, Inf/NaN, duplicados, distribución de clases)
- Tests unitarios sobre los helpers: `tests/test_eda_loader.py`, `tests/test_eda_inspect.py` (NO sobre el notebook, que se valida con `nbconvert --execute`)
- Features a dropear (data leakage, 7 columnas): `Flow ID`, `Source IP`, `Source Port`, `Destination IP`, `Destination Port`, `Timestamp`, `Fwd Header Length.1` — función pura `drop_leakage_features(df) → df` en `src/ids/eda/inspect.py`
- Celdas markdown obligatorias: "Known Dataset Issues" (cita Engelen 2021 + 21 features), "Dropped Features" (7 columnas + justificación), "Resumen cuantitativo" al final
- Cross-platform: el notebook usa `pathlib.Path` y `ids.config.DATA_CICIDS` (ya pineado en Phase 1)

### Paper compliance

- Paper IEEE §V Metodología → CRISP-DM Fase 2; el notebook es literalmente la entrega de esa fase
- Paper Tabla III (features utilizadas) → el EDA debe enumerar las features candidatas antes de feature selection en Phase 3

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project-level (always relevant)
- `.planning/PROJECT.md` — Core Value, stack commitments, Out of Scope
- `.planning/REQUIREMENTS.md` — DATA-01, MODEL-EDA-01, MODEL-EDA-02, MODEL-EDA-03
- `.planning/ROADMAP.md` §Phase 2 — goal + success criteria
- `20202020028_EntregaNo3 (1).pdf` — Paper IEEE (contrato académico)
- `CLAUDE.md` — TL;DR prescriptive stack (pandas 2.2.3, jupyterlab 4.5.6)

### Phase 1 handoffs (must-read)
- `src/ids/config.py` — `DATA_CICIDS`, `DATA_CAPTURES`, `SEED=42` (usar estas rutas)
- `scripts/download_data.py` — cómo se descarga el dataset (para documentar en notebook)
- `docs/capture_procedure.md` — procedimiento de captura WLAN (para la sección de contextualización WLAN)
- `tests/` — patrón pytest existente (seguir mismo estilo)

### Research a confirmar en Phase 2 RESEARCH.md
- URL canónica LYCOS-IDS2017 + estructura del ZIP (¿CSVs individuales por día? ¿uno consolidado?)
- Papers citados: Engelen et al. WTMC 2021 (21 features miscalculados), Lanvin et al. CRiSIS 2022 (LYCOS propiamente)
- Distribución de clases esperada en CICIDS2017 (benign ~80%, resto por tipo)
- Features miscalculados concretos (lista de 21 nombres exactos)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets (from Phase 1)
- `src/ids/config.py` — paths y seed centralizados
- `src/ids/risk/scorer.py` — patrón de función pura testeable
- `tests/test_risk.py` — patrón pytest con parametrize
- Estructura `src/ids/<module>/` — seguir para `src/ids/eda/`

### Established Patterns (from Phase 1)
- Type hints en Python 3.11 (`Optional`, `Union`, `Literal`)
- Docstrings en español cuando son cara-al-usuario; identificadores en inglés
- Tests parametrizados con `pytest.mark.parametrize`
- Coverage ≥95% branch (ver `.coveragerc` / pyproject tool config)
- `--no-cov` opcional para CLI de pytest

### Integration Points
- `src/ids/eda/` será nuevo submódulo; `src/ids/eda/__init__.py` re-exporta helpers
- `notebooks/` es nuevo directorio top-level (no existe aún)
- El notebook no importa nada del pipeline de Phase 3 aún — solo helpers propios de EDA

</code_context>

<specifics>
## Specific Ideas

- **Fixture sintético** (crítico para ejecución autónoma sin dataset real): debe tener las mismas ~80 columnas que CICIDS2017 (o subset fijo de las importantes), ~5000 filas, clases estratificadas para simular proporción benign/attack, y **debe incluir deliberadamente los bugs** (Inf, NaN, duplicados) para que el notebook demuestre su deteccion.
- **Markdown "Known Dataset Issues"** con la lista verbatim de 21 features de Engelen WTMC 2021 — NO parafrasear, citar los nombres exactos.
- **Markdown "Dropped Features"** lista 7 columnas con bullet por cada una explicando por qué es data leakage (identificador, IP, puerto, timestamp).
- **Resumen cuantitativo** al final: tabla o dict que imprima filas totales, % benign, % por tipo de ataque, # features retenidas.
- **Integración WLAN**: celda que enumera las 2 capturas (`deauth_80211.pcap`, `benign_wlan.pcap`) como contexto; si existen físicamente, cargar con scapy y mostrar conteo de frames; si no, imprimir placeholder con referencia a `docs/capture_procedure.md`.

</specifics>

<deferred>
## Deferred Ideas

- **Feature selection cuantitativa** (RFE, mutual info, etc.) → Phase 3 (preparación)
- **SHAP feature importance exploratoria** → Phase 5 (evaluación)
- **Extracción de features desde .pcap** → Phase 3 (MODEL-PREP / DATA-04)
- **Notebook de comparación CICIDS2017 original vs. LYCOS** → opcional, Phase 5 DOC-02 si hay tiempo

</deferred>

---

*Phase: 02-comprension-de-los-datos-eda*
*Context gathered: 2026-04-19 — autonomous chain (skip_discuss)*
