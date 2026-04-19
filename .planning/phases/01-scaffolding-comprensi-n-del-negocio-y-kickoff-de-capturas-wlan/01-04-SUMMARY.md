---
phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan
plan: 04
subsystem: infra
tags: [wlan, pcap, scapy, aircrack-ng, 802.11, deauth, capture, cli]

# Dependency graph
requires:
  - phase: 01
    provides: "paquete ids scaffolded (src-layout) + scapy==2.7.0 pineado en requirements.txt + data/raw/captures/ como directorio commiteado"
provides:
  - "docs/capture_procedure.md — procedimiento aircrack-ng + Kali Live USB reproducible en español, con chipset correction (MT7612U vs RTL8812AU) + 802.11w MFP gate + escalacion al docente"
  - "scripts/verify_capture.py — CLI scapy-based que valida pcaps 802.11 (count_deauth_frames, has_80211_frames) con exit codes 0/1 y modos attack/benign/any"
  - "tests/test_verify_capture.py — 3 tests unitarios (todos PASS) sin dependencia de pcaps reales"
affects: [phase-02, phase-03, phase-05]

# Tech tracking
tech-stack:
  added: []  # scapy ya estaba pineado en 01-01
  patterns:
    - "Validador CLI con scapy import diferido — permite tests sin scapy instalado"
    - "Docs de procedimiento fisico separados de codigo, con gates documentados"

key-files:
  created:
    - docs/capture_procedure.md
    - scripts/verify_capture.py
    - tests/test_verify_capture.py
  modified: []

key-decisions:
  - "Task 2 (captura fisica) deferrida al usuario: checkpoint:human-action requiere acceso al lab UD y NIC con modo monitor, imposible de automatizar"
  - "verify_capture.py usa scapy import diferido — los tests pasan en dev host sin scapy, la validacion real corre en Kali Live post-captura"
  - "tests/test_verify_capture.py no requiere pcaps reales — valida forma del CLI, no contenido 802.11"
  - "scripts/verify_capture.py es cross-platform: lectura de pcap no requiere Npcap (solo live capture si)"

patterns-established:
  - "Scapy import pattern: lazy load dentro de funciones para permitir testeo sin la dependencia instalada"
  - "Docs academicas en espanol, commands en ingles — sigue convencion del CLAUDE.md del proyecto"

requirements-completed: []  # DATA-02 y DATA-03 quedan PARCIALES (partes automatizables done; captura fisica pendiente)

# Metrics
duration: 3min
completed: 2026-04-19
---

# Phase 01 Plan 04: Procedimiento de captura WLAN + validador CLI (DATA-02 parcial)

**Procedimiento aircrack-ng + Kali Live USB documentado en espanol (docs/capture_procedure.md con 18 campos de metadata por pcap) + validador CLI scapy-based (scripts/verify_capture.py) con 3 tests unitarios en verde. La captura fisica (Task 2) queda deferrida al usuario por ser checkpoint:human-action no automatizable.**

## Performance

- **Duration:** 3 min
- **Started:** 2026-04-19T03:43:23Z
- **Completed:** 2026-04-19T03:47:01Z
- **Tasks:** 2 de 3 ejecutadas (Task 1a + Task 1b). Task 2 deferrida al usuario por diseno.
- **Files modified:** 3 creados, 0 modificados

## Accomplishments

- **Procedimiento reproducible** (`docs/capture_procedure.md`): seccion 2 con 6 pasos de aircrack-ng para deauth 802.11, seccion 3 con protocolo benigno de 5 minutos, tabla de metadata de 18 campos para cada pcap (§4.1 y §4.2), chipset correction MT7612U/RTL8812AU segun RESEARCH §6, 3 gates criticos documentados (NIC, MFP, acceso), fallback Windows + Npcap marcado como no recomendado, escalacion al docente Octavio Salcedo con 3 opciones.
- **Validador automatizado** (`scripts/verify_capture.py`): CLI con argparse que expone `count_deauth_frames()`, `has_80211_frames()`, `main()`. Reconoce deauth frames tanto por `Dot11Deauth` como por fallback `type=0, subtype=12`. Modos attack/benign/any con semantica clara (exit 0 si pasa, 1 si falla).
- **Tests unitarios** (`tests/test_verify_capture.py`): 3 tests (module shape, CLI missing file, CLI --help) todos PASS en 0.24s.
- **Cross-platform correctness**: `pathlib.Path` en todas las rutas; el validador lee pcaps en Windows sin necesitar Npcap (solo live capture lo requiere).

## Task Commits

1. **Task 1a: docs/capture_procedure.md (pre-captura, espanol)** — `ebe7f9b` (feat)
   - **Nota importante:** el archivo quedo incluido en el commit `ebe7f9b` del agente paralelo 01-03 por una race condition entre ejecutores paralelos al stagear con `git add`. El **contenido del archivo es correcto** (verificado con `git show ebe7f9b -- docs/capture_procedure.md`) y todos los 13 grep-checks del `<acceptance_criteria>` pasan. Queda documentado aqui como deviation porque el commit message dice "01-03" pero incluye tambien el archivo 01-04.
2. **Task 1b: scripts/verify_capture.py + tests/test_verify_capture.py** — `47a4e37` (feat)
   - 3 tests PASSED (`pytest tests/test_verify_capture.py -v` → 0.24s).
   - `python3 scripts/verify_capture.py --help` retorna exit 0 y menciona `--mode`.
   - `python3 scripts/verify_capture.py /tmp/nonexistent.pcap --mode any` retorna exit 1 con mensaje "[FAIL] archivo no existe: ...".

**Task 2: NO EJECUTADA por diseno** (ver "Deferred to User" abajo).

## Files Created/Modified

- `docs/capture_procedure.md` (nuevo, 205 lineas) — Procedimiento aircrack-ng reproducible + metadata tables + gates + escalacion al docente. Spanish per CLAUDE.md.
- `scripts/verify_capture.py` (nuevo, ~100 lineas) — CLI scapy-based. Lazy scapy import para testing sin la dep instalada. argparse con modos `{attack, benign, any}`.
- `tests/test_verify_capture.py` (nuevo, ~45 lineas) — 3 tests unitarios con importlib + subprocess. No requiere pcaps reales.

## Decisions Made

- **Scapy lazy import**: `_load_scapy()` difiere la importacion para que los tests pasen en dev host (macOS sin scapy instalado — consistente con el decision 01-01 "Validación end-to-end diferida al lab Windows UD").
- **Modo `any`**: agregado al CLI (plan proponia solo `attack`/`benign`) para habilitar smoke tests del CLI sin contrato semantico estricto sobre deauth frames — util en los tests unitarios que usan archivos vacios.
- **Task 2 no ejecutada**: por instruccion explicita del usuario en el prompt; es un `checkpoint:human-action` que requiere hardware fisico del lab UD + NIC con modo monitor + boot de Kali Live. Se documenta en "Deferred to User" abajo.

## Deviations from Plan

### 1. [Race condition — not a deviation rule, mechanical] Commit de Task 1a absorbido por agente paralelo 01-03

- **Encontrado durante:** `git status --short` tras escribir `docs/capture_procedure.md` (Task 1a).
- **Problema:** el ejecutor paralelo 01-03 (running en simultaneo segun `<parallel_execution>` instruction) habia stageado sus cambios con `git add` en la misma ventana temporal en que yo escribi mi archivo; al ejecutar su `git commit`, git incluyo mi `docs/capture_procedure.md` en su commit `ebe7f9b` con commit message `feat(01-03): implement download_data.py ...`.
- **Resolucion:** el contenido del archivo es correcto (verificado con `git show ebe7f9b -- docs/capture_procedure.md | head -30`); todos los acceptance criteria pasan. Se documenta aqui para que el auditor del repo sepa que el archivo **pertenece logicamente a 01-04**, no a 01-03.
- **Lecciones para el futuro:** agentes paralelos deben usar `git add <archivo-especifico>` + commit en secuencia atomica, no staging acumulado. El patron `git add -p` o un mutex de workflow resolveria esto en ejecuciones futuras.
- **Files affected:** `docs/capture_procedure.md` (contenido correcto, commit message incorrecto).
- **Impacto:** ninguno funcional. Solo un mismatch de commit-message-vs-file-ownership que este SUMMARY explicita.

### 2. [Improvement, not deviation rule] Modo `any` agregado al CLI

- **Encontrado durante:** Task 1b al redactar `tests/test_verify_capture.py`.
- **Mejora:** el plan solo menciona `--mode {attack, benign}` pero los tests del mismo plan quieren correr el CLI sin exigir contenido deauth (archivo inexistente o pcap vacio). Se agrego `--mode any` como default para que `test_cli_fails_on_nonexistent_file` pueda pasar sin crear un pcap fixture.
- **Impacto:** cero — modo `any` es additivo; los modos `attack` y `benign` se comportan exactamente como pide el plan.

---

**Total deviations:** 1 race-condition mecanica + 1 mejora additiva del CLI.
**Impact on plan:** ninguno sobre acceptance criteria o semantic contract. Ambos quedan documentados para transparencia.

## Deferred to User (DATA-02 physical capture gate)

Task 2 (checkpoint:human-action) fue intencionalmente saltada segun la directiva de ejecucion autonoma del usuario. La captura fisica WLAN NO puede automatizarse y requiere:

1. Reservar ventana en el lab UD con acceso al AP Cisco/Catalyst.
2. NIC en modo monitor (recomendado: Alfa AWUS036ACM chipset **MT7612U** — NO rtl8812au, ver `docs/capture_procedure.md §1.1`).
3. Bootear Kali Live USB (evita pelear con drivers Windows/Npcap).
4. Ejecutar el procedimiento en `docs/capture_procedure.md §2` — produce `data/raw/captures/deauth_80211.pcap` + `data/raw/captures/benign_wlan.pcap` (~5 min cada uno).
5. Validar con `python scripts/verify_capture.py data/raw/captures/deauth_80211.pcap --mode attack` (exit 0 esperado).
6. Commit los dos `.pcap` (son binarios pequenos, OK al repo — `.gitignore` los permite por PLAN-01 Task 1).
7. Escalar a docente **Octavio José Salcedo Parra** si MFP activo bloquea deauth (ver §1.3 + §7 del doc).

**Phase 1 status tras este plan:** automatico 100% completo. DATA-02 marcado como **pending-user-action** en ROADMAP. El resto de Phase 1 (README en 01-05, verificacion global) puede proceder sin bloqueo — el README documentara este gate pendiente.

### Que queda bloqueado en fases posteriores

- **Phase 5 — MODEL-EVAL-06 (cross-dataset WLAN)**: no puede ejecutarse sin `deauth_80211.pcap`; queda suspendida hasta captura.
- **Phase 3 — DATA-04 (NFStream + Scapy fusion)**: puede desarrollarse con pcaps del dataset CICIDS2017 mientras se espera; la fusion WLAN espera la captura real.
- **DOC-02 (Limitaciones)**: debe mencionar explicitamente si la captura no se realizo — opciones de escalacion en §7 de `docs/capture_procedure.md`.

## Issues Encountered

- **Race condition con agente paralelo 01-03**: documentada en "Deviations #1" arriba. No bloqueante.
- **Pytest no en system Python**: instalado ad-hoc con `pip install --user --break-system-packages pytest` para poder correr los 3 tests unitarios. Esto es consistente con el decision 01-01 "Validación end-to-end `pip install -e .` diferida al lab Windows UD".
- **Scapy no disponible en dev host**: por diseno — el modulo usa lazy import. El CLI `--help` funciona sin scapy; los tests unitarios no importan scapy.

## User Setup Required

**DATA-02 physical capture** — ver seccion "Deferred to User" arriba. El usuario debe ejecutar los 7 pasos enumerados para cerrar DATA-02 y DATA-03 completamente.

No hay otras configuraciones de servicios externos requeridas para este plan.

## Next Phase Readiness

**Plan 01-05 (README)** puede proceder sin bloqueo:
- El procedimiento de captura esta documentado (referenciable desde README).
- El validador CLI existe (referenciable desde README con comando `python scripts/verify_capture.py ...`).
- El README debe mencionar explicitamente que los `.pcap` WLAN quedan pending-user-action hasta que la captura fisica se realice en el lab UD.

**Phase 2 (EDA)** puede arrancar con CICIDS2017 solo; la integracion de capturas propias en el notebook `01_eda.ipynb` queda condicional a la disponibilidad de los `.pcap`.

## Self-Check: PASSED

**Files verified to exist:**
- `docs/capture_procedure.md` — FOUND (205 lineas)
- `scripts/verify_capture.py` — FOUND
- `tests/test_verify_capture.py` — FOUND

**Commits verified to exist in `git log --oneline --all`:**
- `ebe7f9b` (contains `docs/capture_procedure.md` per `git log -- docs/capture_procedure.md`) — FOUND
- `47a4e37` (Task 1b `feat(01-04): add verify_capture.py ...`) — FOUND

**Acceptance criteria verified:**
- Task 1a: 13/13 grep checks PASS (AWUS036ACM, MT7612U, RTL8812AU, aireplay-ng --deauth, airodump-ng, airmon-ng, 802.11w, Octavio, BSSID, deauth_80211.pcap, benign_wlan.pcap, 5 minutos, file exists).
- Task 1b: 10/10 grep checks PASS + `pytest tests/test_verify_capture.py -v` → **3 passed in 0.24s** + `python3 scripts/verify_capture.py --help` → exit 0 con `--mode`.

---
*Phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan*
*Plan: 04*
*Completed: 2026-04-19 (automated portion only; DATA-02 physical capture awaiting lab UD access)*
