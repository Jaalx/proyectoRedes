---
phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan
plan: 05
subsystem: docs
tags: [readme, doc-01, spanish, cross-platform, windows-lab-ud, troubleshooting, deferred-gate]

# Dependency graph
requires:
  - phase: 01-01
    provides: "pyproject.toml (requires-python `>=3.11,<3.12`) + requirements.txt (10 pins `==`) + run.py con 6 subcomandos"
  - phase: 01-02
    provides: "docs/risk_matrix.md (política normativa de riesgo) + función ids.risk.score()"
  - phase: 01-03
    provides: "scripts/download_data.py (URL LYCOS canónica + EXPECTED_SHA256 vacío por diseño)"
  - phase: 01-04
    provides: "docs/capture_procedure.md (procedimiento aircrack-ng + Kali Live + gates) + scripts/verify_capture.py (CLI scapy)"
provides:
  - "README.md (331 líneas, español) — punto de entrada del repositorio para evaluador en PC Windows lab UD"
  - "Sección lead Windows en PowerShell con 3 comandos (setup/activate/demo) + sección paralela macOS/Linux con equivalente POSIX"
  - "Sección 'Captura WLAN pendiente (lab UD)' prominente que documenta el gate DATA-02 deferrido al usuario con 7 pasos + NIC AWUS036ACM chipset MT7612U + escalación a docente"
  - "Troubleshooting Windows completo: SETUPTOOLS_ENABLE_FEATURES legacy-editable, netstat/taskkill, firewall loopback, reset venv, py -3.11 launcher, pip check + protobuf<5"
  - "Citación paper IEEE (20202020028) + referencias LYCOS/CICIDS2017 (Lanvin CRiSIS 2022, Engelen WTMC 2021, Sharafaldin ICISSP 2018)"
  - "Links internos a docs/risk_matrix.md, docs/capture_procedure.md, scripts/download_data.py, scripts/verify_capture.py"
  - "tests/test_readme.py — 14 tests estáticos (10 del plan + 4 agregados por cross-platform + DATA-02 gate)"
affects:
  - "Phase 8 (QA) — el dry-run de instalación en PC Windows limpio seguirá las instrucciones de este README (QA-02)"
  - "Sustentación — el evaluador lee este README primero; si falla, todo lo demás es irrelevante"

# Tech tracking
tech-stack:
  added: []  # documentación pura — cero deps nuevas
  patterns:
    - "Español por CLAUDE.md (idioma obligatorio del proyecto)"
    - "Windows-lead install (3 comandos PowerShell) — el lab UD es el target real del entregable académico"
    - "Sección paralela macOS/Linux con el equivalente POSIX (`source .venv/bin/activate`) — garantiza que el desarrollador pueda iterar en su dev host sin pelear con path divergente"
    - "Tests estáticos de README vía pytest — bloquean regresión silenciosa de secciones críticas (`grep`-style checks promovidos a assertions)"
    - "Deferred-gate documentation pattern: en vez de ocultar lo pendiente, hacer prominente el DATA-02 capture gate con 7-step guide + NIC recomendada + chipset correcto + escalación nominal al docente"

key-files:
  created:
    - "README.md (331 líneas, español) — DOC-01"
    - "tests/test_readme.py (14 tests, PASSED en 0.05s) — presencia de secciones críticas"
  modified: []

key-decisions:
  - "Lead con Windows PowerShell (no con sección neutral/Unix-first) — el evaluador académico usa el PC Windows del lab UD; optimizar para ese path lleva menor fricción al flujo de sustentación"
  - "Agregar 4 tests extra sobre los 10 del plan — el orchestrator pidió explícitamente tests de cross-platform (ambas activations del venv) y tests del gate DATA-02 (AWUS036ACM/MT7612U/Kali Live/verify_capture.py); cubrirlos con assertions estáticas previene regresión cuando alguien edite el README sin leer el plan"
  - "DATA-02 gate con heading visible (no nota al pie) — es el último item abierto de Phase 1; ocultarlo en una sección menor habría generado fricción en sustentación"
  - "Mantener el troubleshooting específico de Windows (setuptools legacy-editable, netstat, taskkill, py -3.11, protobuf<5) — el dev host macOS no necesita estos hacks pero sí los evaluadores; el README apunta al lab UD"
  - "No escribir un 'SHA256 esperado' hardcodeado para LYCOS — la política D-16 establece que el hash se pinea tras la primera descarga real; el README reproduce ese contrato textualmente para alinear con `scripts/download_data.py`"

patterns-established:
  - "README.md debe mantener `wc -l >= 100` y todos los grep-style checks — fail_fast en `tests/test_readme.py` si alguien borra una sección clave"
  - "Cualquier cambio a `run.py` subcomandos obliga sincronizar README.md (tabla §Comandos disponibles) + test_readme.py (check `for cmd in (...)`)"
  - "Cualquier cambio a `requirements.txt` en los pins citados (pandas 2.2.3, sklearn 1.8.0, tensorflow 2.21.0) obliga sincronizar README.md + test_readme.py (`required_pins` list)"

requirements-completed:
  - DOC-01

# Metrics
duration: ~3min
completed: 2026-04-19
---

# Phase 01 Plan 05: README.md (DOC-01) + tests estáticos de presencia Summary

**README.md de 331 líneas en español publicado como punto de entrada del repositorio para el evaluador del lab UD: sección lead Windows (3 comandos PowerShell setup/activate/demo) + sección paralela macOS/Linux con equivalente POSIX (`source .venv/bin/activate`); 6 subcomandos de `run.py` documentados; 10 pins críticos extraídos de `requirements.txt`; sección prominente "Captura WLAN pendiente" con 7-step gate DATA-02 (NIC Alfa AWUS036ACM chipset MT7612U + Kali Live USB + escalación al docente Octavio Salcedo); troubleshooting Windows completo (legacy-editable / firewall loopback / reset venv / py -3.11 / pip check); citación paper IEEE + referencias LYCOS-IDS2017; todo validado por 14 tests estáticos en `tests/test_readme.py` (10 del plan + 4 por requerimiento del orquestador). Satisface DOC-01 — Phase 1 cierra.**

## Performance

- **Duration:** ~3 min (210 s)
- **Started:** 2026-04-19T03:53:54Z
- **Completed:** 2026-04-19T03:57:24Z
- **Tasks:** 1 (Task 1: README + test_readme.py)
- **Files created:** 2
- **Files modified:** 0
- **Commits:** 1 atómico (task commit) + 1 metadata commit al cierre

## Accomplishments

- **DOC-01 cerrado**: README.md de 331 líneas en español (>= 100 mínimo), punto de entrada autosuficiente para clonar → instalar → correr demo.
- **Sección lead Windows** (PowerShell) con 3 comandos exactos: `python run.py setup` + `.venv\Scripts\activate` + `python run.py demo`. Cumple literalmente "3 comandos máximo" de DOC-01.
- **Sección paralela macOS/Linux** con `source .venv/bin/activate` — documenta explícitamente la activación POSIX (orchestrator requirement).
- **Los 6 subcomandos de `run.py`** documentados en tabla (setup / download-data / train / test / run / demo) alineado con D-03 (no Makefile, un runner único multiplataforma).
- **10 pins críticos** extraídos textualmente de `requirements.txt` (pandas 2.2.3, sklearn 1.8.0, xgboost 3.2.0, imblearn 0.14.1, keras 3.14.0, tensorflow 2.21.0, fastapi 0.136.0, streamlit 1.56.0, nfstream 6.6.0, joblib 1.5.3) + nota explícita "NO 3.x" para pandas (breaking changes del pandas 3.0).
- **Captura WLAN pendiente (DATA-02 gate)** como sección con heading propio y blockquote — 7 pasos numerados, NIC recomendada Alfa AWUS036ACM con chipset **MT7612U** (no rtl8812au, corregido en 01-04), Kali Live USB (D-19), comando de validación con `scripts/verify_capture.py`, política de commit `.pcap` (permitido por `.gitignore` tras D-13), escalación nominal al docente Octavio José Salcedo Parra si 802.11w MFP activo bloquea deauth.
- **Troubleshooting Windows** con 7 subsecciones: legacy-editable fallback, puertos 8000/8501 ocupados, firewall loopback, reset `.venv`, Python equivocado (`py -3.11`), verificación del paquete instalado (`import ids`, `pip check`, protobuf<5).
- **Citación del paper IEEE** (20202020028 + Javier Álvarez + docente Octavio José Salcedo Parra + Universidad Distrital) y referencias académicas de dataset (Sharafaldin ICISSP 2018, Engelen WTMC 2021, Lanvin CRiSIS 2022).
- **tests/test_readme.py**: 14 tests estáticos — los 10 del plan + 4 extra por orchestrator requirement:
  1. `test_readme_documents_both_windows_and_unix_venv_activation` — cubre `.venv\Scripts\activate` y `source .venv/bin/activate`.
  2. `test_readme_mentions_windows_and_macos_linux_sections` — case-insensitive check Windows + macOS + Linux.
  3. `test_readme_documents_data02_pending_gate` — valida `deauth_80211.pcap` + `benign_wlan.pcap` + "Alfa AWUS036ACM" + "MT7612U" + "Kali Live" + `verify_capture.py`.
  4. `test_readme_includes_dashboard_and_api_urls` — `127.0.0.1:8000` + `127.0.0.1:8501`.
- **Full suite**: 65/65 tests PASSED (48 prior + 14 test_readme + 3 test_verify_capture previos), 0 regresiones, runtime 0.44s.

## Task Commits

1. **Task 1: README.md + tests/test_readme.py** — `7a88e37` (`docs(01-05): add README.md (DOC-01) with Windows-lead install + test_readme.py`)

**Plan metadata commit:** pendiente — se hace al cierre (SUMMARY.md + STATE.md + ROADMAP.md + REQUIREMENTS.md).

## Files Created/Modified

### Creados
- `README.md` (331 líneas) — DOC-01, español, Windows-lead
- `tests/test_readme.py` (~140 líneas) — 14 tests estáticos, todos PASSED

### Modificados
- Ninguno. Solo archivos nuevos.

## Decisions Made

- **Windows PowerShell como sección lead** — el evaluador académico usa el PC Windows del lab UD; optimizar el primer escaneo del README reduce fricción de sustentación. macOS/Linux aparece como sección paralela inmediatamente después.
- **Agregar 4 tests adicionales sobre los 10 del plan** — el orchestrator pidió explícitamente (a) tests que validen ambas activations del venv y (b) tests que validen la documentación del gate DATA-02 (AWUS036ACM/MT7612U/Kali Live/verify_capture.py). Cubrir ambos con `pytest` asegura que regresión silenciosa (alguien edite el README sin consultar CLAUDE.md o el plan) falle en la suite.
- **Chipset recomendado: MT7612U, NO rtl8812au** — la decisión original D-18 decía rtl8812au; 01-04 la corrigió a MT7612U por compatibilidad con aircrack-ng actual (RESEARCH §6 del 01-04-PLAN). El README reproduce el chipset corregido.
- **DATA-02 gate como sección propia con heading** — el orchestrator pidió "NO burial"; la sección aparece inmediatamente después de "Dataset" y antes de "Clasificación de riesgo", con blockquote prominente.
- **No hardcodear un SHA256 de LYCOS** — la política D-16 pinea el hash tras la primera descarga real en el lab; el README reproduce este contrato textualmente en §Dataset alineado con `scripts/download_data.py`.
- **Agregar comando `pip check` al troubleshooting** — si `pip install -e .` succeed pero hay transitive conflicts, el evaluador querrá un diagnóstico de una línea; se incluye con nota de "protobuf<5 es el sospechoso común" (TensorFlow + Streamlit comparten protobuf como transitivo).

## Deviations from Plan

### Auto-fixed / Observadas

**1. [Sin regla — adición prescrita por el orchestrator] 4 tests adicionales en `test_readme.py`**
- **Encontrado durante:** orchestrator prompt leído al inicio del plan.
- **Issue / Mejora:** el plan original especificaba exactamente 10 tests; el orchestrator pidió explícitamente tests de cross-platform (`.venv\Scripts\activate` + `source .venv/bin/activate`) y tests del gate DATA-02. Se agregaron 4 tests additivos que no contradicen el plan original.
- **Impacto:** 14 tests PASSED en lugar de 10. Los 10 originales son idénticos al plan (copiados textualmente). Los 4 nuevos son additivos y se documentan aquí.
- **Files affected:** `tests/test_readme.py`
- **Committed in:** `7a88e37`

**2. [Sin regla — precisión terminológica] Corrección del chipset MT7612U en README**
- **Encontrado durante:** redacción de la sección "Captura WLAN pendiente" — cross-check con `docs/capture_procedure.md` §1.1 (creado por 01-04).
- **Issue:** el plan original (01-05) textualmente decía "Alfa AWUS036ACM" sin chipset. El orchestrator pidió copiar la recomendación del 01-04-SUMMARY ("Alfa AWUS036ACM chipset MT7612U — NO rtl8812au"). El README adopta el chipset MT7612U — no introduce ambigüedad vs rtl8812au que fue reemplazado en 01-04 al re-evaluar RESEARCH §6.
- **Impacto:** el usuario no compra una NIC rtl8812au (incompatible con aircrack-ng actual) pensando que el README la recomendaba.
- **Files affected:** `README.md`
- **Committed in:** `7a88e37`

---

**Total deviations:** 0 respecto al plan 01-05 original; 2 correcciones additivas por requerimiento del orchestrator (ambas documentadas aquí sin impacto negativo).
**Auto-fixes (Rules 1-3):** 0.
**Checkpoints reached:** 0 (plan completamente autónomo).

## Issues Encountered

Ninguno. El plan corrió limpio con todos los acceptance criteria originales satisfechos al primer intento. Los 14 tests pasaron sin iteración (0 ciclos RED→GREEN; es documentación pura, no TDD).

## User Setup Required

**Ninguno para cerrar 01-05.** El README está en el repo y los tests pasan. Los ítems pendientes que el README menciona NO son responsabilidad de este plan:

1. **Primera descarga real de LYCOS-IDS2017** (post-PLAN-03) — el desarrollador ejecuta `python run.py download-data` en el lab UD, copia el hash de la línea `[WARN]`, lo pega en `scripts/download_data.py` y actualiza la línea "SHA256 esperado" del README §Dataset en el mismo commit `chore(01-03): pin EXPECTED_SHA256 tras primera descarga real en lab UD`.
2. **Captura WLAN física en lab UD** (post-PLAN-04) — sigue el 7-step guide de `docs/capture_procedure.md` §2 y §3. El README lo documenta prominentemente.

Ambos ítems están documentados en `STATE.md > Deferred Items` y siguen abiertos al cierre de Phase 1.

## Recordatorio para el usuario (reproduce del plan output)

Tras la primera descarga real de LYCOS-IDS2017:

1. Editar `scripts/download_data.py` línea ~49 (`EXPECTED_SHA256: str = ""`) y pegar el hash computado.
2. Actualizar la línea "SHA256 esperado" en `README.md > §Dataset` si se quiere hacer el valor visible en el README (opcional — el script ya lo tiene pineado y es la fuente de verdad).
3. Commitear ambos archivos juntos: `chore(01-03): pin EXPECTED_SHA256 tras primera descarga real en lab UD`.

## Next Phase Readiness

**Phase 1 cierra con DATA-02 pending-user-action** (captura física WLAN en lab UD). Todos los demás artefactos de Phase 1 completos:
- Phase 2 (EDA) puede arrancar con CICIDS2017/LYCOS solo. Capturas WLAN entran en Phase 5 (MODEL-EVAL-06) cuando el usuario las produzca.
- El README documenta el gate prominentemente — sustentación no queda sin referencia explícita a este pendiente.
- PROJECT.md Key Decisions sigue siendo la fuente de verdad; el README solo expone los comandos y el flujo, no la lógica de diseño.

### Blockers/Concerns

- **DATA-02 captura física** — único ítem abierto de Phase 1. No bloquea cierre de Phase 1 (automático); sí bloquea Phase 5 (MODEL-EVAL-06).

## Known Stubs

**Ninguno.** El README no es un stub; documenta real, existente y verificado contra los artefactos del repo. Las referencias forward (`docs/architecture.md` Phase 5, `docs/model_metrics.md` Phase 5, `docs/limitaciones.md` Phase 5) están marcadas como "pendiente" en la tabla §Documentación por fase — no son stubs renderizados en UI, son elementos declarativos de planificación.

## Self-Check

Verificación de claims antes de handoff:

### Files
- `README.md` → FOUND (331 líneas)
- `tests/test_readme.py` → FOUND (14 tests)

### Commits
- `7a88e37` (Task 1 docs feat) → FOUND

### Tests
- `pytest tests/test_readme.py -v` → **14 passed in 0.05s**
- `pytest tests/ -v` → **65 passed in 0.44s** (48 prior + 14 test_readme + 3 test_verify_capture). Zero regresiones.

### Acceptance criteria del plan
- `test -f README.md && test -f tests/test_readme.py` → OK
- 25/25 grep checks → OK (ProyectoRedes, 20202020028, Javier Álvarez, Octavio, Universidad Distrital, Instalación, los 6 `run.py` cmds, docs/risk_matrix.md, docs/capture_procedure.md, pandas==2.2.3, sklearn==1.8.0, tensorflow==2.21.0, 3.11, LYCOS, lycos-ids.univ-lemans.fr, Troubleshooting, SETUPTOOLS_ENABLE_FEATURES, 127.0.0.1:8000, 127.0.0.1:8501)
- `wc -l README.md` → 331 (>= 100) OK
- `pytest tests/test_readme.py` exit 0 con 10+ tests → **14 tests PASSED**, exit 0

### Cross-platform requirement (orchestrator)
- `.venv\Scripts\activate` → present en README + test
- `source .venv/bin/activate` → present en README + test
- Windows + macOS + Linux → todos mencionados + validado por test
- Python 3.11 pin documented + `py -3.11` fallback → OK

### Deferred item documentation (orchestrator)
- `deauth_80211.pcap` + `benign_wlan.pcap` → mencionados
- Alfa AWUS036ACM chipset MT7612U → OK
- Kali Live USB + aircrack-ng → OK
- `verify_capture.py` command → OK
- Escalación al docente Octavio Salcedo + 802.11w MFP → OK

## Self-Check: PASSED

## TDD Gate Compliance

Task 1 no requirió TDD por ser documentación pura + test estático (no hay algoritmo con behavior que testear; los tests validan presencia lexical de secciones). El commit es `docs(...)` por convención (el plan lo especifica así explícitamente en el message propuesto).

---
*Phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan*
*Plan: 05*
*Completed: 2026-04-19 — Phase 1 automated portion fully closed; DATA-02 physical capture remains deferred to user (lab UD gate)*
