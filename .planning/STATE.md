---
gsd_state_version: 1.0
milestone: v1.0
milestone_name: milestone
status: Phase 02 complete — ready for Phase 03 research + planning
stopped_at: "Completed 02-02-PLAN.md (notebooks/01_eda.ipynb 26-cell nbformat v4 + tests/test_eda_notebook.py gated NBTEST=1). Phase 2 completa: 2/2 plans. Regresión 87 passed + 1 skipped (el nuevo test_eda_notebook sin NBTEST). 4 requirements satisfechos: DATA-01, MODEL-EDA-01, MODEL-EDA-02, MODEL-EDA-03. Ejecución real del notebook diferida al venv lab UD (NBTEST=1 gate listo)."
last_updated: "2026-04-19T04:47:22Z"
progress:
  total_phases: 8
  completed_phases: 2
  total_plans: 7
  completed_plans: 7
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-18)

**Core value:** El administrador de red sube un archivo .pcap del laboratorio y en pocos segundos ve una lista de alertas clasificadas por tipo de ataque y nivel de riesgo, con métricas del modelo documentadas y reproducibles.
**Current focus:** Phase 03 — preparacion-de-datos (research + planning pending)

## Current Position

Phase: 02 (comprension-de-los-datos-eda) — COMPLETE (2/2 plans)
Next: Phase 03 (preparacion-de-datos) — requires `/gsd:research-phase` run para decidir CICFlowMeter vs NFStream

## Performance Metrics

**Velocity:**

- Total plans completed: 7 (01-04 is partial — automated portion only; DATA-02 physical capture deferred-to-user)
- Average duration: ~3.7 min
- Total execution time: ~0.45 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| 01 | 5/5 | ~18 min | ~3.6 min |
| 02 | 2/2 | ~9 min | ~4.5 min |

**Per-plan execution metrics:**

| Phase | Plan | Duration | Tasks | Files |
|-------|------|----------|-------|-------|
| 01 | 01 | ~6 min | 3 | 16 |
| 01 | 02 | ~3 min | 3 | 4 |
| 01 | 03 | ~3 min | 2 | 3 |
| 01 | 04 | ~3 min | 2 of 3 (Task 2 deferred to user) | 3 |
| 01 | 05 | ~3 min | 1 | 2 |
| 02 | 01 | ~5 min | 3 | 5 |
| 02 | 02 | ~4 min | 2 | 2 |

**Recent Trend:**

- Last 5 plans: 01-03 (3 min), 01-04 (3 min — partial), 01-05 (3 min), 02-01 (5 min), 02-02 (4 min)
- Trend: on-track (Phase 02 cerrada en 9 min agregados; notebook 26-cell + test condicional NBTEST=1; 0 regresiones en 87-test suite)

*Updated after each plan completion*

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

- Roadmap: CRISP-DM 6 fases mapeadas a 8 fases de ejecución (coarse granularity) — Phase 6+7 separadas por gate de UI, no merged
- Roadmap: `imblearn.Pipeline` mandatorio desde Phase 3; split 80/20 antes de cualquier resampling (bloquea SMOTE leakage por construcción)
- Roadmap: Capturas WLAN adelantadas a Phase 1 — mayor riesgo de calendario (acceso al lab UD + modo monitor)
- Roadmap: DOC-02 "Limitaciones" con las 7 brechas paper-vs-código es gate obligatorio de Phase 5
- 01-01: Licencia MIT (D-21 delegó a Claude) — SPDX-canónica; evita que herramientas de análisis confundan "Academic Use Only" que no tiene identifier estándar
- 01-01: `.gitignore` usa `data/models/*` (no `data/models/`) para permitir negación `!data/models/winner.pkl` — gitignore(5) no re-incluye archivos cuyo directorio padre está excluido
- 01-01: Validación end-to-end `pip install -e .` diferida al lab Windows UD (dev host macOS sin Python 3.11); smoke test alternativo `PYTHONPATH=src python -c "import ids"` sí se ejecutó y retornó `0.1.0`
- 01-01: Patrón TDD obligatorio para módulos code — RED commit (`test(...)`) antes de GREEN commit (`feat(...)`); Task 1 exento por ser solo archivos de configuración
- 01-03: Política de hash LYCOS-IDS2017 D-16 codificada en máquina de estados 3-valores (`True`/`False`/`None`) — `None` es sentinel "hash no pineado" en primera ejecución, permite exit 0 con `[WARN]` sin romper CI
- 01-03: EXPECTED_SHA256 se entrega vacío por diseño — LYCOS no publica checksum oficial (RESEARCH §4); la primera descarga real en el lab UD imprime el hash y el desarrollador lo pinea + commitea manualmente
- 01-03: Descarga real NO se ejecuta en el flujo GSD (1.5 GB por executor run inaceptable) — tests usan fixtures locales con `tmp_path`, la descarga auténtica es one-off del desarrollador fuera de GSD
- 01-03: Script de adquisición stdlib-only (D-04) — `urllib.request`, `hashlib`, `zipfile`, `json`, `pathlib` — 0 cambios en `requirements.txt`
- 01-03 deviation: race del índice git en ejecución paralela — `docs/capture_procedure.md` de 01-04 quedó mis-atribuido al commit GREEN de 01-03 (`ebe7f9b`). Contenido correcto y en history; solo atribución cosmética. Leave-as-is elegido sobre revert para no introducir más riesgo de race.
- 01-04: `scripts/verify_capture.py` usa scapy con **lazy import** (`_load_scapy()` dentro de funciones) — permite testeo unitario en dev host macOS sin scapy instalado; scapy real corre en Kali Live post-captura. Extiende el patrón 01-01 "end-to-end diferido al lab Windows UD".
- 01-04: CLI `verify_capture.py` agrega modo `any` (además de los `attack`/`benign` del plan) para que los tests unitarios puedan correr el CLI sin exigir un pcap fixture con frames deauth. Additivo, no altera contratos de los otros modos.
- 01-04: Task 2 (captura física WLAN en lab UD) deferrida explícitamente al usuario — `checkpoint:human-action` requiere hardware físico (NIC monitor mode + AP sin 802.11w MFP + acceso al lab). 7-step user guide en `01-04-SUMMARY.md` "Deferred to User".
- 01-02: `Literal["bajo","medio","alto","crítico"]` elegido sobre `Enum` — cero overhead, string equality directa, serializa nativo a SQLite TEXT en Phase 6
- 01-02: 31 tuplas en parametrize (vs 29 mínimas del plan) — 2 boundary extra (conf=0.0 y conf=1.0) para garantizar clamping; coverage branch 100% (fail_under=95 superado con margen)
- 01-02: Política de sincronización triple obligatoria — cambios a `_BASE_BY_ATTACK`, `_DEMOTE_THRESHOLD`, `_PROMOTE_THRESHOLD` deben tocar `scorer.py` + `test_risk.py` + `risk_matrix.md` en el mismo commit (§9 del doc)
- 01-05: README.md lead con Windows PowerShell (3 comandos) + sección paralela macOS/Linux (`source .venv/bin/activate`) — optimizado para PC Windows del lab UD (target del evaluador), no neutral ni Unix-first
- 01-05: 14 tests estáticos en `tests/test_readme.py` (10 del plan + 4 agregados por orchestrator requirement: cross-platform venv activation, Windows+macOS+Linux, DATA-02 gate con AWUS036ACM/MT7612U/Kali Live, API+Dashboard URLs) — cualquier cambio al README que borre una sección crítica rompe la suite
- 01-05: README hace prominente el DATA-02 gate (sección con heading propio + blockquote + 7-step guide) — el gate no se oculta, se convierte en una checklist ejecutable para el usuario con escalación nominal a docente Octavio Salcedo si 802.11w MFP bloquea deauth
- 02-01: Gate binario real-vs-synth como contrato del loader (`load_or_synth(data_dir, n_rows, seed) -> (DataFrame, Literal["real","synth"])`) — el notebook consumidor es lineal sin ifs; el fixture sintético habilita `nbconvert --execute` en dev host macOS sin dataset LYCOS de 1.5 GB
- 02-01: Fixture sintético con conteos fijos de bugs (50 Inf + 30 NaN en `Flow Bytes/s`, 200 duplicados, 10% `BENIGN`→`Benign`) en vez de proporciones aleatorias — facilita tests deterministas sin tolerancias frágiles; refleja la realidad CICIDS2017 donde los bugs son conteos fijos por día/sesión
- 02-01: `IssuesReport` con `@dataclass(frozen=True)` y `Mapping[str, int]` en vez de `dict` — señala inmutabilidad en el type hint; consumidores (notebook 02-02, Phase 3) hacen lookups, no mutan
- 02-01: `LEAKAGE_FEATURES` pineada como `tuple[str, ...]` en `src/ids/eda/inspect.py` — cualquier cambio a esta lista debe sincronizar con tests + notebook 02-02 + sección "Dropped Features" en el mismo commit (política análoga a §9 de `docs/risk_matrix.md` de 01-02)
- 02-01: `encoding="utf-8-sig"` como primer intento en `_load_real` (en vez de `"utf-8"`) — consume BOM automáticamente sin activar el fallback a `latin-1` innecesariamente (Pitfall 5 de RESEARCH)
- 02-01: Tests ejecutados en Python 3.12 (venv `/tmp/ids-venv-eda` con pandas 2.2.3 + numpy 2.4.4 + pytest 8.4.2) en vez de 3.11 target — forward-compat garantizada por `from __future__ import annotations` + sintaxis 3.9+; el pin `requires-python = ">=3.11,<3.12"` sigue siendo el contrato para el lab UD Windows
- 02-02: Notebook generado desde script Python helper (`/tmp/build_eda_notebook.py`) en vez de escritura JSON nbformat a mano — reduce riesgo de errores de escape/unicode en celdas markdown con tablas de 8+ filas; el script es artefacto desechable, no committeado
- 02-02: Ejecución real del notebook diferida al venv lab UD / opt-in `NBTEST=1` — coherente con patrón Phase 1 (01-01: `pip install -e .` end-to-end diferido al lab Windows UD). Dev host macOS sin jupyter/nbconvert; validación estructural exhaustiva (nbformat v4, 26 celdas, 22 greps de contratos) es gate aceptado
- 02-02: 11 celdas markdown + 15 celdas code (vs ~13/~13 sugerido) — acceptance_criteria del plan permite 11 markdown si celdas 6 (banner dinámico) y 13 (normalize + diff print) se mantienen como code; ambas requieren lógica de renderizado condicional
- 02-02: Gate `NBTEST=1` con `sys.executable -m jupyter` (no `jupyter` a secas) — robusto cross-platform y frente a venvs no activados (Windows PATH + Linux without jupyter-in-PATH); el subprocess usa `tmp_path` de pytest (no `/tmp` hardcoded — Windows compat)
- 02-02: Heatmap de correlaciones limitado a top 15 features por varianza (celda 20) — dataset real CICIDS2017 tiene ~80 features numéricas; un heatmap 80×80 es ilegible en pantalla de sustentación. Selección por varianza es heurística estándar y autoexplicativa

### Pending Todos

[From .planning/todos/pending/ — ideas captured during sessions]

None yet.

### Blockers/Concerns

Gates críticos vigilados:

- Phase 1: Viabilidad de capturas WLAN (acceso al lab UD + NIC modo monitor) — escalación al docente si falla
- Phase 3: Estructura `imblearn.Pipeline` verificada por test ANTES de Phase 4 (evita re-training de 1-2 días)
- Phase 5: DOC-02 "Limitaciones" redactada antes de cerrar la fase

Research flags pendientes:

- Phase 2→3: Decisión CICFlowMeter vs NFStream (21 bugs CICIDS2017) — correr `/gsd:research-phase`
- Phase 3→4: Metodología threshold Autoencoder (benign-only, val/test tripartito)
- Phase 4→5: Evaluación por segmento LAN/WLAN (sin receta estándar)

## Deferred Items

Items acknowledged and carried forward from previous milestone close:

| Category | Item | Status | Deferred At |
|----------|------|--------|-------------|
| Physical capture (DATA-02) | Capturar `data/raw/captures/deauth_80211.pcap` + `benign_wlan.pcap` en lab UD siguiendo `docs/capture_procedure.md` §2 y §3. Requiere NIC modo monitor (Alfa AWUS036ACM recomendada, chipset MT7612U), Kali Live USB, AP sin 802.11w MFP. Validar post-captura con `python scripts/verify_capture.py`. 7-step user guide en `01-04-SUMMARY.md`. | Pending user action (lab UD gate) | 01-04 (2026-04-19) |

## Session Continuity

Last session: 2026-04-19T04:47:22Z
Stopped at: Completed 02-02-PLAN.md (notebooks/01_eda.ipynb 26-cell nbformat v4 JSON + tests/test_eda_notebook.py gated NBTEST=1). **Phase 2 completa: 2/2 plans.** Regresión 87 passed + 1 skipped sin errores; 4 requirements satisfechos (DATA-01 + MODEL-EDA-01 + MODEL-EDA-02 + MODEL-EDA-03); 2 commits atómicos (feat `5c6e677` + test `5ab0588`). Ejecución real del notebook diferida al venv del lab UD vía `NBTEST=1 pytest tests/test_eda_notebook.py -v`.
Resume file: Phase 03 (preparacion-de-datos) pendiente de `/gsd:research-phase` para decidir CICFlowMeter vs NFStream (research flag `Phase 2→3` documentado desde 02-CONTEXT). Notebook 02_preparation.ipynb arrancará consumiendo `load_or_synth` + `drop_leakage_features` + `normalize_labels` directamente desde `ids.eda` (sin re-implementación).
