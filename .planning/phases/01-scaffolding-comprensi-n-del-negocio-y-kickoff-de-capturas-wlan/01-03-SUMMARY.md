---
phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan
plan: 03
subsystem: data-acquisition
tags: [python, urllib, hashlib, zipfile, provenance, stdlib-only, tdd, dataset, lycos-ids2017]

# Dependency graph
requires:
  - phase: 01-01
    provides: "`ids.config.DATA_CICIDS` (pathlib) + `.gitignore` excluyendo `data/raw/cicids2017/` + `run.py download-data` subcomando ya delegando a `scripts/download_data.py`"
provides:
  - "`scripts/download_data.py` stdlib-only: descarga LYCOS-IDS2017, computa/valida SHA256, extrae ZIP y emite `_provenance.json`"
  - "`tests/test_download_data.py` con 5 tests pytest que validan `compute_sha256` + `verify_hash` sin tocar red (fixtures locales)"
  - "`scripts/__init__.py` marcador de paquete para que `importlib.util.spec_from_file_location` pueda cargar `download_data.py` desde tests"
  - "Política de hash D-16 codificada: primera ejecución imprime hash (modo WARN exit 0), sucesivas validan contra `EXPECTED_SHA256` (OK/FAIL)"
  - "JSON sidecar `data/raw/cicids2017/_provenance.json` para auditoría académica (URL + hash + fecha UTC + nombre dataset + path script)"
affects:
  - 01-05 (README documenta `python run.py download-data` + URL + hash + política de pineo)
  - Phase 2 EDA (consume los CSV descargados en `data/raw/cicids2017/`)
  - Phase 8 reproducibilidad (evaluador ejecuta el script en Windows lab UD con una sola línea)

# Tech tracking
tech-stack:
  added: []  # stdlib-only (D-04) — no new requirements.txt entries
  patterns:
    - "Stdlib-only para scripts de datos: `urllib.request.urlretrieve`, `hashlib.sha256`, `zipfile.ZipFile`, `json`, `pathlib.Path` (cross-platform Windows lab + macOS dev)"
    - "Hash en 3 estados `True | False | None` — `None` como sentinel de 'hash no pineado todavía' (primera ejecución) permite exit 0 con WARN sin fallar CI silenciosamente"
    - "Lectura en chunks de 1 MB para compute_sha256 (evita OOM sobre 1.5 GB de LYCOS-IDS2017)"
    - "Idempotencia de `download()` por `dest.exists()` guard — re-ejecutable sin redescargar"
    - "JSON de procedencia al lado del dataset (`_provenance.json`) — auditoría académica sin depender de git history"
    - "Tests cargan el script vía `importlib.util.spec_from_file_location` en lugar de `import` — desacopla la suite de la configuración PYTHONPATH del desarrollador (D-04 sin pip install -e .)"

key-files:
  created:
    - "scripts/download_data.py (173 líneas, stdlib-only, 4 funciones exportadas: compute_sha256, verify_hash, download, main + 2 internas: write_provenance, extract_zip)"
    - "scripts/__init__.py (marcador vacío para importabilidad desde tests)"
    - "tests/test_download_data.py (78 líneas, 5 casos parametrizados sin red)"
  modified: []

key-decisions:
  - "EXPECTED_SHA256 se entrega vacío por diseño (D-16 + RESEARCH §4 Hash Discovery): LYCOS no publica un checksum oficial. Primera ejecución real imprime el hash, desarrollador lo pinea y commitea manualmente. El script imprime `[WARN]` pero sale con 0 para no romper CI."
  - "URL canónica pineada: `https://lycos-ids.univ-lemans.fr/dataset/lycos-ids2017.zip`. Fallback UNB CICIDS2017 documentado en el docstring (requiere aceptar términos, no automatizable). Si LYCOS 404 en el lab, el script informa ambos caminos."
  - "Cross-platform real: rutas vía `pathlib.Path` resueltas desde `ids.config.DATA_CICIDS` — el script funciona idéntico en Windows lab UD (Python 3.11) y macOS dev host (Python 3.14)."
  - "Descarga real NO se ejecuta en el flujo GSD — 1.5 GB en cada run del executor es inaceptable. Los tests mockean con fixtures locales; la descarga auténtica es un one-off del desarrollador en el lab con red."

patterns-established:
  - "Commits de plan siempre prefijados con `(01-03)` (phase-plan)"
  - "TDD obligatorio: RED commit (`test(...)`) antes de GREEN commit (`feat(...)`) — consistente con patrón establecido por 01-01"
  - "Script de adquisición de datasets = stdlib-only por política D-04 (minimiza deps)"

requirements-completed:
  - DATA-03

# Metrics
duration: ~3 min
completed: 2026-04-18
---

# Phase 01 Plan 03: Download script LYCOS-IDS2017 con SHA256 y provenance JSON Summary

**Script `scripts/download_data.py` stdlib-only que descarga LYCOS-IDS2017 desde la URL canónica de la U. du Mans, valida SHA256 según política D-16 (primera ejecución registra el hash computado, sucesivas validan contra `EXPECTED_SHA256` pineado), extrae el ZIP a `data/raw/cicids2017/` y escribe un JSON sidecar de procedencia para auditoría académica — acompañado por una suite pytest de 5 tests sin red que fija el contrato de `compute_sha256` y `verify_hash`.**

## Performance

- **Duration:** ~3 min
- **Started:** 2026-04-19T03:43:16Z
- **Completed:** 2026-04-19T03:45:57Z
- **Tasks:** 2 (Task 1 TDD RED + Task 2 TDD GREEN)
- **Files created:** 3 (scripts/download_data.py, scripts/__init__.py, tests/test_download_data.py)
- **Commits:** 2 atómicos (1 test RED + 1 feat GREEN)

## Accomplishments

- **DATA-03 satisfecho** en su cara de reproducibilidad del dataset: el procedimiento de adquisición de LYCOS-IDS2017 está codificado como script ejecutable, reentrante e idempotente.
- **Stdlib-only verificado** — 0 cambios en `requirements.txt`. Todas las importaciones son de la stdlib de Python 3.11 (`hashlib`, `json`, `urllib.request`, `zipfile`, `pathlib`, `datetime`, `sys`).
- **5/5 tests en verde** sin tocar red: determinismo de `compute_sha256` sobre bytes conocidos, rama match/mismatch/unpinned de `verify_hash`, y smoke test que expone `URL` + `EXPECTED_SHA256` como constantes públicas.
- **Wiring end-to-end cerrado**: `python run.py download-data` (del PLAN-01) ya no dispara el guard "script no existe" — el subprocess delega correctamente a `scripts/download_data.py`.
- **Política de hash D-16 codificada en máquina de estados de 3 valores** (`True`/`False`/`None`) que hace explícita la primera ejecución sin requerir rama especial en el runner.
- **Provenance JSON** (`data/raw/cicids2017/_provenance.json`) con URL + SHA256 + `downloaded_at_utc` + `dataset_name` + `script_path` — auditoría académica independiente de git history.

## Task Commits

Cada task committeado atómicamente:

1. **Task 1 RED: Tests fallando de download_data (compute_sha256, verify_hash)** — `c285782` (test)
2. **Task 2 GREEN: Implementación stdlib-only de download_data.py con política D-16** — `ebe7f9b` (feat)

_TDD cycle visible en git log como par `test(01-03): ... RED` → `feat(01-03): ... GREEN`._

**Plan metadata commit:** pendiente (SUMMARY.md + STATE.md + ROADMAP.md + REQUIREMENTS.md — se hace al finalizar este paso).

## Files Created/Modified

### Creados

- `scripts/download_data.py` (173 líneas) — 4 funciones públicas (`compute_sha256`, `verify_hash`, `download`, `main`) + 2 helpers (`write_provenance`, `extract_zip`), constantes `URL`, `EXPECTED_SHA256`, `DATASET_NAME`, `ARCHIVE_NAME`, `PROVENANCE_NAME`. Stdlib-only, cross-platform pathlib. Referencia académica Lanvin CRiSIS 2022 en el docstring.
- `scripts/__init__.py` (0 bytes) — marcador de paquete. Permite que `importlib.util.spec_from_file_location` cargue `download_data.py` desde la suite de tests sin depender de PYTHONPATH.
- `tests/test_download_data.py` (78 líneas) — 5 casos pytest sin red: `test_module_exposes_expected_functions_and_constants`, `test_compute_sha256_on_known_content`, `test_verify_hash_match`, `test_verify_hash_mismatch`, `test_verify_hash_unpinned_returns_none`.

### Modificados

- Ninguno. El scaffolding de 01-01 ya había preparado `run.py` con el subcomando `download-data` y `ids.config.DATA_CICIDS`; este plan solo agrega el script que `run.py` ya invocaba.

## Decisions Made

- **`EXPECTED_SHA256 = ""` por diseño.** LYCOS-IDS2017 no publica un checksum oficial (RESEARCH §4 "Hash Discovery"). Hardcodear un valor computado en el dev host contamina el repo con evidencia de un entorno que no es el target (lab UD Windows). La primera ejecución real en el lab imprimirá el hash y el desarrollador lo pinea + commitea manualmente. El script sale con 0 en el modo WARN para no romper CI.
- **URL canónica pineada en una sola constante (`URL`).** Si LYCOS restructura su web y la URL retorna 404, el lugar de edición es único y el script imprime el fallback UNB (CICIDS2017 oficial, requiere aceptar términos) en el mensaje de error — el evaluador no queda atascado.
- **Descarga real diferida al lab UD.** Descargar 1.5 GB durante `/gsd:execute-phase` es inaceptable. Los tests mockean con fixtures locales (`tmp_path`). La descarga auténtica ocurre cuando el desarrollador ejecuta `python run.py download-data` una sola vez con red — fuera del flujo GSD.
- **Tests cargan el módulo vía `importlib.util.spec_from_file_location`** en lugar de `from scripts.download_data import ...` — desacopla el contrato del test de la configuración PYTHONPATH del venv del desarrollador y evita el riesgo de que `pip install -e .` no incluya `scripts/` (que no es un paquete Python instalable, es un directorio de utilidades).
- **`ZipSlip` documentado como riesgo residual, no mitigado en esta plan.** `zipfile.ZipFile.extractall` puede ser vulnerable si el ZIP es malicioso. La fuente (LYCOS, universidad pública) se asume confiable. Hardening futuro: validar cada miembro con `zipfile.Path` antes de extraer. Documentado en `<threat_model>` del propio plan.

## Deviations from Plan

### Auto-fixed / Observadas

**1. [Rule 3 - Race condition entre ejecutores paralelos] `docs/capture_procedure.md` del ejecutor 01-04 quedó incluido en el commit GREEN de 01-03**
- **Found during:** Task 2 commit
- **Issue:** Entre mi `git add scripts/download_data.py` y mi `git commit`, el ejecutor paralelo 01-04 stageó `docs/capture_procedure.md` en el índice compartido (`.git/index` es único por repo, no por executor). Al ejecutar `git commit --no-verify -m "..."`, git incluyó todo lo staged — incluyendo el archivo del ejecutor 01-04 — bajo mi mensaje `feat(01-03): implement download_data.py ...`.
- **Impact:** Cero pérdida de contenido. El archivo `docs/capture_procedure.md` tiene 205 líneas correctas (procedimiento aircrack-ng + Kali Live documentado por 01-04) y está en git con la versión esperada. Solo está mis-atribuido al commit `ebe7f9b` (mi GREEN) en lugar de al feat commit propio de 01-04.
- **Fix elegido:** **Leave-as-is.** Revertir el commit con `git reset --soft HEAD~1` habría introducido más riesgo de race con 01-04 (si ellos ya estaban construyendo su siguiente commit sobre mi HEAD). La atribución incorrecta es cosmética; el contenido y la historia son correctas. Esta deviación se documenta aquí en el SUMMARY de 01-03 y debe cross-linkearse al SUMMARY de 01-04 cuando ése exista.
- **Files affected:** `docs/capture_procedure.md` (mis-atribuido al commit `ebe7f9b`)
- **Root cause:** El protocolo de ejecución paralela asume que `git add <file>` + `git commit` es atómico por-archivo, pero el índice de git es compartido entre procesos. Una alternativa preventiva (no implementada aquí) habría sido usar `git commit <file>` con el modo explícito de path-spec, pero eso aún deja races en staging del index. La verdadera solución sería ejecutar en git worktrees separados por agente.

---

**Total deviations:** 1 observada (race de índice git con ejecutor paralelo). Ninguna Rule 1/2 dentro del scope de 01-03. Plan ejecutado exacto a las especificaciones.

## Issues Encountered

- **Ejecución paralela introdujo race condition en `.git/index`** — ver deviación arriba. No afectó contenido ni tests; solo atribución del commit `docs/capture_procedure.md` → `ebe7f9b` (mío) en lugar de al feat de 01-04. Se documenta acá y en el SUMMARY de 01-04 cuando se cree.
- **Ninguno más** — las 2 tareas corrieron limpio con todos los acceptance criteria originales satisfechos.

## User Setup Required

Ninguno para cerrar 01-03. Post-plan, el desarrollador debe ejecutar manualmente en el lab UD Windows (o en macOS con red suficiente) la descarga real una única vez:

```bash
python run.py download-data
# Primera ejecución imprimirá:
# [WARN] EXPECTED_SHA256 vacio - hash computado: <hex de 64 chars>
#        PIN este valor en scripts/download_data.py antes de commitear.
```

Luego:

1. Copiar el hash de la línea `[WARN]`.
2. Editar `scripts/download_data.py` línea ~49 (`EXPECTED_SHA256: str = ""`) y pegar el hash.
3. Actualizar `README.md` (creado en 01-05) con la misma URL + hash + fecha de descarga.
4. Commitear los dos archivos juntos con mensaje `chore(01-03): pin EXPECTED_SHA256 tras primera descarga real en lab UD`.

Este paso es manual por diseño (D-16 + RESEARCH §4).

## Next Phase Readiness

- **PLAN-04 (capturas WLAN)** — independiente del PLAN-03. Está corriendo en paralelo; sin dependencia hacia mi output.
- **PLAN-05 (README):** consume `scripts/download_data.py` como una de las 3 superficies de comandos documentadas (junto a `run.py setup` y `run.py demo`).
- **Phase 2 (EDA):** cuando el desarrollador ejecute la descarga real en el lab, `data/raw/cicids2017/` contendrá los CSVs LYCOS + `_provenance.json`. El notebook `01_eda.ipynb` de Phase 2 leerá ambos artefactos.

### Blockers/Concerns

- **Hash no pineado aún** — no bloquea el cierre de 01-03 ni de Phase 1. Se pinea en la primera descarga real (documentada en "User Setup Required"). El script sale con exit 0 en el modo WARN para no romper verificación CI del evaluador.
- **URL LYCOS podría 404** — mitigado por docstring con fallback UNB. Si ocurre, el desarrollador copia la URL fallback al script y re-pinea el hash.

## Self-Check

Verificación de claims antes de handoff:

### Files
- `scripts/download_data.py` → FOUND
- `scripts/__init__.py` → FOUND
- `tests/test_download_data.py` → FOUND
- `.planning/phases/01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan/01-03-SUMMARY.md` → FOUND (este archivo)

### Commits
- `c285782` (Task 1 RED test) → FOUND
- `ebe7f9b` (Task 2 GREEN feat) → FOUND

### Tests
- `pytest tests/test_download_data.py` → 5 passed

### Acceptance criteria
- `grep -q 'lycos-ids.univ-lemans.fr' scripts/download_data.py` → FOUND
- `grep -q 'EXPECTED_SHA256' scripts/download_data.py` → FOUND
- `grep -q 'from ids.config import DATA_CICIDS' scripts/download_data.py` → FOUND
- `! grep -qE '^import requests|^import tqdm' scripts/download_data.py` → CONFIRMED (0 matches)
- End-to-end wiring: `scripts/download_data.py` exists + `run.py` has `download-data` subcommand → CONFIRMED

## Self-Check: PASSED

## TDD Gate Compliance

- Task 1 RED: `c285782` = `test(01-03): add failing tests for download_data (compute_sha256, verify_hash)` — 5 tests fallan con `FileNotFoundError` sobre `scripts/download_data.py` (evidencia RED).
- Task 2 GREEN: `ebe7f9b` = `feat(01-03): implement download_data.py (LYCOS-IDS2017 fetch + SHA256 + provenance)` — los 5 tests pasan (evidencia GREEN).
- REFACTOR: no requerido (la implementación inicial es simple y directa; zero tech debt).

Gate sequence RED → GREEN verificada en git log.

---
*Phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan*
*Plan: 03 (parallel executor, wave 2)*
*Completed: 2026-04-18*
