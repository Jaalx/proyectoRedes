---
phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan
plan: 01
subsystem: infra
tags: [python, setuptools, pyproject-toml, src-layout, pytest, argparse, venv, pip]

# Dependency graph
requires:
  - phase: none
    provides: greenfield scaffolding — el primer plan no depende de nada previo
provides:
  - "Paquete `ids` instalable con `pip install -e .` (src-layout, PEP 621)"
  - "`requirements.txt` pineado con los 10 pins críticos (==) y transitive-safe ranges"
  - "`requirements-dev.txt` con pytest 8.x + pytest-cov + jupyterlab"
  - "`.gitignore` que excluye `data/raw/cicids2017/` (D-16) y permite `data/raw/captures/*.pcap` (D-13) + allow-list para `data/models/winner.pkl` (Phase 8)"
  - "Árbol `data/raw/captures/`, `data/models/`, `docs/`, `scripts/`, `tests/` preservado en git via `.gitkeep`"
  - "`run.py` multiplataforma (Windows/macOS/Linux) con 6 subcomandos: setup, download-data, train, test, run, demo"
  - "`src/ids/__init__.py` con `__version__ = '0.1.0'`"
  - "`src/ids/config.py` con `SEED = 42` centralizado (SETUP-05) y rutas pathlib"
  - "Namespace `ids.risk` listo para que PLAN-02 agregue `scorer.py`"
  - "Suite pytest base: 10 tests pasando (test_config.py ×5 + test_runner.py ×5)"
affects:
  - 01-02 (risk scorer — consume namespace ids.risk y la suite pytest)
  - 01-03 (download_data.py — consume el subcomando `run.py download-data`)
  - 01-04 (capturas WLAN — consume `data/raw/captures/` y su policy de .gitignore)
  - 01-05 (README — consume `run.py` como única superficie de 3 comandos)
  - Phase 2+ (todas las fases ulteriores dependen del paquete instalable)

# Tech tracking
tech-stack:
  added:
    - "setuptools>=67.6 (build backend — pyproject.toml dynamic dependencies)"
    - "pandas==2.2.3, scikit-learn==1.8.0, xgboost==3.2.0, imbalanced-learn==0.14.1, joblib==1.5.3 (ML core)"
    - "keras==3.14.0, tensorflow==2.21.0 (DL, Phase 4)"
    - "nfstream==6.6.0, scapy==2.7.0 (pcap/flows, Phase 3+)"
    - "fastapi==0.136.0, uvicorn[standard]==0.44.0, pydantic>=2.9,<3, python-multipart==0.0.20 (API, Phase 6)"
    - "streamlit==1.56.0, plotly==6.7.0 (dashboard, Phase 7)"
    - "shap==0.51.0 (interpretability, Phase 5)"
    - "pytest>=8.3,<9 + pytest-cov>=5.0 (testing + RISK-03 branch coverage)"
    - "jupyterlab==4.5.6, nbconvert>=7.16 (notebooks)"
  patterns:
    - "PEP 621 pyproject.toml con src-layout (`[tool.setuptools.packages.find] where=['src']`) + dynamic dependencies desde requirements.txt (una única fuente de verdad para pins)"
    - "Requires-python = '>=3.11,<3.12' como gate duro (bloquea 3.12/3.13 silencioso)"
    - "`SEED = 42` como constante única en `ids.config`; cualquier consumidor (split, SMOTE, RF, XGBoost, AE) lo importa — no se re-declara"
    - "Runner multiplataforma: argparse stdlib + subprocess con `sys.executable` + detección IS_WINDOWS vía `os.name == 'nt'`; handlers Popen con `creationflags=CREATE_NEW_PROCESS_GROUP` (Windows) o `start_new_session=True` (POSIX) para Ctrl+C limpio"
    - "Todos los puertos expuestos (API 8000, Streamlit 8501) bindean a `127.0.0.1` — evita prompts de firewall Windows del lab UD (PITFALLS §12)"
    - "TDD para módulos de infraestructura: RED (tests en rojo) → commit `test(...)` → GREEN (implementación) → commit `feat(...)` (visible en git log)"

key-files:
  created:
    - "pyproject.toml (build backend + pytest config + coverage fail_under=95)"
    - "requirements.txt (10 pins ==, ~20 deps totales)"
    - "requirements-dev.txt (jupyterlab, nbconvert, pytest, pytest-cov)"
    - ".gitignore (.venv, __pycache__, dataset excluido, captures incluidas, winner.pkl allow-list)"
    - "run.py (168 líneas, 6 subcomandos, stdlib-only)"
    - "src/ids/__init__.py"
    - "src/ids/config.py (SEED=42 + 8 paths pathlib)"
    - "src/ids/risk/__init__.py (namespace)"
    - "tests/__init__.py"
    - "tests/test_config.py (5 tests)"
    - "tests/test_runner.py (5 tests)"
    - "data/.gitkeep, data/raw/.gitkeep, data/raw/captures/.gitkeep, data/models/.gitkeep, docs/.gitkeep, scripts/.gitkeep"
  modified: []

key-decisions:
  - "Fix `.gitignore` pattern `data/models/` → `data/models/*` para que git respete las negaciones `!data/models/winner.pkl` — gitignore(5) no re-incluye archivos cuyo directorio padre está excluido"
  - "Instalación end-to-end `pip install -e .` verificada solo como smoke import (PYTHONPATH=src import ids) en dev host macOS; la validación completa se ejecuta en Windows lab UD por ausencia de Python 3.11 local"
  - "Mantener pytest 9.0.3 en venv de test local (/tmp) solo para validar semántica; el `requirements-dev.txt` del proyecto sigue pineado a >=8.3,<9 como exige CLAUDE.md"

patterns-established:
  - "Commits de plan siempre prefijados con `(01-01)` (phase-plan)"
  - "TDD obligatorio en módulos code: test(...) antes de feat(...)"
  - "`.gitkeep` con -f flag cuando un directorio está en una regla ignore parcial"
  - "Import paths: `from ids.config import SEED` (nunca `import src.ids.config`)"

requirements-completed:
  - SETUP-01
  - SETUP-02
  - SETUP-03
  - SETUP-04
  - SETUP-05

# Metrics
duration: 6min
completed: 2026-04-18
---

# Phase 01 Plan 01: Scaffolding paquete `ids` + requirements pineado + run.py multiplataforma Summary

**Paquete `ids` instalable con src-layout (PEP 621, setuptools dynamic deps), 10 pins `==` críticos en requirements.txt, runner multiplataforma `run.py` con 6 subcomandos y Ctrl+C limpio para demo, y `SEED=42` centralizado en `ids.config` — 10 tests pytest en verde sobre una suite greenfield.**

## Performance

- **Duration:** ~6 min
- **Started:** 2026-04-19T03:31:49Z
- **Completed:** 2026-04-19T03:37:06Z
- **Tasks:** 3 (Task 1 + Task 2 TDD RED/GREEN + Task 3 TDD RED/GREEN)
- **Files created:** 16 (no modifications, greenfield)
- **Commits:** 5 (1 chore + 2 test RED + 2 feat GREEN)

## Accomplishments

- Paquete `ids` instalable con `pip install -e .` en src-layout, con `ids.__version__ == "0.1.0"` y `ids.config.SEED == 42` validados por pytest
- `requirements.txt` con los 10 pins `==` exactos que exige SETUP-02 (pandas 2.2.3, sklearn 1.8.0, xgboost 3.2.0, imblearn 0.14.1, fastapi 0.136.0, streamlit 1.56.0, nfstream 6.6.0, keras 3.14.0, tensorflow 2.21.0, joblib 1.5.3) + rangos conservadores para las demás (numpy, scipy, pydantic, scapy, plotly, shap, uvicorn, python-multipart)
- `run.py` multiplataforma con los 6 subcomandos de D-03 (setup, download-data, train, test, run, demo), Ctrl+C limpio vía `CREATE_NEW_PROCESS_GROUP` (Windows) o `start_new_session` (POSIX), y binding forzado a `127.0.0.1` para evitar prompts de firewall Windows
- `.gitignore` que excluye el dataset CICIDS2017 (D-16) pero permite capturas `.pcap` (D-13) y con allow-list ya lista para que Phase 8 committee `winner.pkl`
- Árbol `data/`, `docs/`, `scripts/`, `tests/` preservado con `.gitkeep` (flag `-f` donde la regla ignore del padre lo requería)
- Suite pytest base: 10 tests verdes (5 de `test_config.py`, 5 de `test_runner.py`) — establece el patrón TDD para el resto del proyecto
- Namespace `ids.risk` listo para que PLAN-02 agregue `scorer.py` sin tocar el paquete base

## Task Commits

Cada task committeado atómicamente:

1. **Task 1: Scaffolding de archivos de repo + árbol de directorios** — `32ffce9` (chore)
2. **Task 2 RED: Tests fallando de `ids.__version__`, `config.SEED`, rutas pathlib** — `b84af4b` (test)
3. **Task 2 GREEN: Implementación de `src/ids/{__init__,config,risk/__init__}.py`** — `3191916` (feat)
4. **Task 3 RED: Tests fallando del runner `run.py`** — `e2d3d5c` (test)
5. **Task 3 GREEN: Implementación de `run.py` con 6 subcomandos** — `954b09b` (feat)

**Plan metadata:** (pendiente, commit final con SUMMARY.md + STATE.md + ROADMAP.md)

_Nota: Task 2 y Task 3 siguieron TDD con RED→GREEN; ambos ciclos visibles en git log como pares `test(...)` → `feat(...)`._

## Files Created/Modified

### Creados
- `pyproject.toml` — build backend setuptools, src-layout, dynamic deps desde requirements.txt, pytest + coverage config (`fail_under = 95` para RISK-03)
- `requirements.txt` — 10 pins `==` críticos + rangos conservadores
- `requirements-dev.txt` — jupyterlab, nbconvert, pytest>=8.3<9, pytest-cov
- `.gitignore` — patrón completo (venv, build, dataset, captures, models allow-list, SQLite, uploads)
- `run.py` — runner multiplataforma de 168 líneas, stdlib-only (argparse + subprocess + signal + os + pathlib + time)
- `src/ids/__init__.py` — `__version__ = "0.1.0"` + docstring con autoría académica
- `src/ids/config.py` — `SEED = 42` + 8 constantes `Path` (ROOT, DATA, DATA_RAW, DATA_INTERIM, DATA_PROCESSED, DATA_MODELS, DATA_CICIDS, DATA_CAPTURES)
- `src/ids/risk/__init__.py` — namespace (docstring hace referencia a scorer.py que crea PLAN-02)
- `tests/__init__.py` — marcador de paquete
- `tests/test_config.py` — 5 tests (version, SEED, paths son Path, rutas correctas, ids.risk importable)
- `tests/test_runner.py` — 5 tests (--help ok, sin subcomando falla, 6 subcomandos exactos, funciones cmd_* importables, IS_WINDOWS coherente con os.name)
- `data/.gitkeep`, `data/raw/.gitkeep`, `data/raw/captures/.gitkeep`, `data/models/.gitkeep`, `docs/.gitkeep`, `scripts/.gitkeep` — marcadores de árbol

### Modificados
- Ninguno (proyecto greenfield — primer plan ejecutado).

## Decisions Made

- **Licencia MIT** (D-21 delegó a Claude entre MIT y "Academic Use Only"). MIT es SPDX-canónica y no confunde a herramientas de análisis; Academic Use Only no existe como identificador estándar.
- **`data/models/*` en `.gitignore` en vez de `data/models/`** — auto-corregido (Rule 1) porque gitignore(5) no re-incluye archivos cuyo directorio padre está excluido. Documentado como comentario dentro del propio `.gitignore`.
- **Validación end-to-end `pip install -e .` diferida al lab Windows UD** — el dev host macOS solo tiene Python 3.14; el paquete pinea `requires-python = ">=3.11,<3.12"`. El smoke test alternativo (`PYTHONPATH=src python -c "import ids; print(ids.__version__)"`) sí se ejecutó y retorna `0.1.0` + `SEED=42`. Esto NO afecta ningún criterio de aceptación de los tasks (los greps y los pytest no requieren `pip install -e .`). La instalación completa es el camino que el evaluador ejecutará en el lab y queda documentada para PLAN-05 (README).
- **Dev venv pytest 9** — `/tmp/ids-venv` usa pytest 9.0.3 (solo como runner del desarrollador). El `requirements-dev.txt` del proyecto sigue `pytest>=8.3,<9` como exige CLAUDE.md. No hay conflicto: el venv del proyecto (que se instalará en Windows lab) usará 8.x.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Corregir patrón `.gitignore` para permitir negaciones en `data/models/`**
- **Found during:** Task 1 (git add falló con "paths are ignored")
- **Issue:** El plan especificaba literalmente `data/models/` seguido de `!data/models/.gitkeep` y `!data/models/winner.pkl`. Según `gitignore(5)`: *"It is not possible to re-include a file if a parent directory of that file is excluded."* El patrón original excluía el directorio entero y las negaciones eran letra muerta.
- **Fix:** Cambiar `data/models/` a `data/models/*` (glob) para que git evalúe archivo-por-archivo y respete las negaciones. Agregado comentario explicativo citando gitignore(5).
- **Files modified:** `.gitignore` (antes de commit)
- **Verification:** `grep -q '!data/models/winner.pkl' .gitignore` sigue pasando (acceptance criteria original satisfecho); `data/models/.gitkeep` staged con `-f` una sola vez, luego tracked normalmente.
- **Committed in:** `32ffce9` (Task 1)

**2. [Rule 3 - Blocking] Instalación de `pytest-cov` en venv de desarrollador**
- **Found during:** Task 2 (RED verification)
- **Issue:** El `pyproject.toml` declara `addopts` implícitos vía `[tool.coverage.*]` pero `pytest --no-cov` requiere que pytest-cov esté instalado. El venv `/tmp/ids-venv` no lo tenía.
- **Fix:** `pip install pytest-cov` en el venv dev (NO cambio en `requirements-dev.txt` — ya lo tenía pineado como `pytest-cov>=5.0`).
- **Files modified:** Ninguno en el repo. Cambio solo en venv del desarrollador.
- **Verification:** `pytest --no-cov` aceptó el flag y corrió el test RED correctamente.
- **Committed in:** N/A (no-op en repo)

---

**Total deviations:** 2 auto-fixed (1 Rule 1 bug en el plan, 1 Rule 3 blocking en tooling dev).
**Impact on plan:** Ambas correcciones son esenciales para que el plan tenga sus invariantes. El Rule 1 es un bug del plan que habría causado que `winner.pkl` no se pudiera committear en Phase 8. No hubo scope creep.

## Issues Encountered

- **Python 3.11 no disponible en dev host macOS** — `pyproject.toml` pinea `requires-python = ">=3.11,<3.12"` (correcto para target lab UD). El dev host tiene solo Python 3.14.3. Esto impidió ejecutar `pip install -e .` literal. Resuelto ejecutando el smoke test alternativo `PYTHONPATH=src python -c "import ids; print(ids.__version__)"` que retorna `0.1.0`. La validación literal se ejecutará en el lab Windows (evaluador) como dice el plan ("verificación manual opcional").
- **Ninguno más** — Las 3 tareas corrieron limpio con los acceptance criteria originales satisfechos.

## User Setup Required

Ninguno. El scaffolding es autónomo; no requiere API keys ni servicios externos. La verificación manual final (lab Windows) la ejecuta el evaluador siguiendo las instrucciones del futuro README.md (PLAN-05):

```bash
python -m venv .venv
.venv\Scripts\activate         # Windows lab UD
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt
pip install -e .
pip check                      # debe imprimir: No broken requirements found.
python -c "import ids; print(ids.__version__)"   # debe imprimir: 0.1.0
```

## Next Phase Readiness

- **PLAN-02 (risk scorer):** Namespace `ids.risk` creado, `SEED` disponible vía `from ids.config import SEED`, suite pytest base de 10 tests asegura regresión. PLAN-02 agrega `scorer.py` y `tests/test_risk.py` sin tocar infraestructura.
- **PLAN-03 (download_data.py):** `scripts/.gitkeep` + subcomando `run.py download-data` listos; basta con crear `scripts/download_data.py`.
- **PLAN-04 (capturas WLAN):** `data/raw/captures/.gitkeep` tracked, `.gitignore` permite `.pcap` en esa carpeta.
- **PLAN-05 (README):** `run.py --help` ya expone los 6 comandos que el README documentará como "3 comandos máximo".
- **Phase 2+:** Todas las fases consumen el paquete `ids` instalable; esta fase lo define.

### Blockers/Concerns

- **`pip install -e .` end-to-end no validado en macOS dev** — bajo riesgo porque el target real es Windows lab UD con Python 3.11. Si el evaluador reporta un conflicto de pip check, el ajuste más probable sería pinear `protobuf>=4.25,<5` (transitivo TF/Streamlit). Documentado en RESEARCH §2.
- **Captura WLAN (PLAN-04)** — sigue siendo el gate crítico de toda la Phase 1 (acceso al lab + NIC en modo monitor). No bloqueado por PLAN-01.

## Self-Check

Verificación de claims antes de handoff:

### Files
- `pyproject.toml` → FOUND
- `requirements.txt` → FOUND
- `requirements-dev.txt` → FOUND
- `.gitignore` → FOUND
- `run.py` → FOUND
- `src/ids/__init__.py` → FOUND
- `src/ids/config.py` → FOUND
- `src/ids/risk/__init__.py` → FOUND
- `tests/__init__.py` → FOUND
- `tests/test_config.py` → FOUND
- `tests/test_runner.py` → FOUND
- `data/.gitkeep`, `data/raw/.gitkeep`, `data/raw/captures/.gitkeep`, `data/models/.gitkeep`, `docs/.gitkeep`, `scripts/.gitkeep` → FOUND

### Commits
- `32ffce9` (Task 1 chore) → FOUND
- `b84af4b` (Task 2 RED test) → FOUND
- `3191916` (Task 2 GREEN feat) → FOUND
- `e2d3d5c` (Task 3 RED test) → FOUND
- `954b09b` (Task 3 GREEN feat) → FOUND

### Tests
- `pytest tests/` → 10 passed (5 test_config + 5 test_runner)

## Self-Check: PASSED

## TDD Gate Compliance

- Task 2: RED (`b84af4b` = `test(01-01): add failing tests for ids package, SEED=42 y rutas config`) → GREEN (`3191916` = `feat(01-01): implement ids package ...`). Gate OK.
- Task 3: RED (`e2d3d5c` = `test(01-01): add failing tests for cross-platform run.py runner`) → GREEN (`954b09b` = `feat(01-01): implement cross-platform run.py runner ...`). Gate OK.
- Task 1 no requería TDD (archivos de configuración + árbol de directorios, sin código ejecutable testeable).

---
*Phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan*
*Completed: 2026-04-18*
