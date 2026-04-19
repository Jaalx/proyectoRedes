---
phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan
plan: 02
subsystem: risk
tags: [tdd, pytest, parametrize, coverage, pure-function, risk-classification, spanish-docs]

# Dependency graph
requires:
  - phase: 01
    plan: 01
    provides: "Namespace `ids.risk` vacío + pyproject.toml con `[tool.coverage.report] fail_under = 95`"
provides:
  - "Función pura `ids.risk.scorer.score(label, confidence, attack_type) -> Optional[RiskLevel]` (D-06)"
  - "Constante `_BASE_BY_ATTACK` con 13 attack_types mapeados (D-08)"
  - "Umbrales `_DEMOTE_THRESHOLD=0.5`, `_PROMOTE_THRESHOLD=0.9` (D-09)"
  - "Default defensivo `_DEFAULT_UNKNOWN='bajo'` para attack_types fuera de catálogo (D-11)"
  - "Type alias `RiskLevel = Literal['bajo', 'medio', 'alto', 'crítico']` re-exportado vía `ids.risk`"
  - "Suite pytest de 33 tests (31 parametrizados + 2 auxiliares) con 100% coverage statement + branch"
  - "`docs/risk_matrix.md`: documento normativo en español con tabla de decisión de 29 casos"
affects:
  - "Phase 6 `ids.inference.classify_flows()` — consumirá `score()` para etiquetar cada `AlertRecord` persistido en SQLite"
  - "Phase 5 evaluación — cuando aparezcan nuevas categorías de ataque, actualizar `_BASE_BY_ATTACK` + `risk_matrix.md` + `test_risk.py` en el mismo commit (política establecida en §9 del doc)"
  - "Plan 01-03 y 01-04 (paralelos): no overlap de archivos; seguros de ejecutar en paralelo"

# Tech tracking
tech-stack:
  added:
    - "Ninguno nuevo — usa `typing.Literal`, `typing.Optional`, `__future__.annotations` (todo stdlib)"
    - "pytest-cov (>=5.0, ya en requirements-dev.txt) ahora activamente usado con `--cov-branch --cov-fail-under=95`"
  patterns:
    - "Función pura sin I/O, sin estado mutable, sin dependencia de tiempo/random — testeable al 100%"
    - "pytest-parametrize como patrón estándar para matriz de decisión: 31 tuplas en un único `@pytest.mark.parametrize`"
    - "Sincronización triple obligatoria: `scorer.py` (código) + `test_risk.py` (tests) + `risk_matrix.md` (docs) viajan en el mismo commit cuando cambia la política"
    - "Type alias con `Literal[...]` para restricción estática del espacio de salida"
    - "Default defensivo explícito (`_DEFAULT_UNKNOWN`) en vez de fallback silencioso a `None` o excepción"

key-files:
  created:
    - "src/ids/risk/scorer.py (87 líneas): función pura `score()` + constantes de política D-08/D-09/D-11"
    - "tests/test_risk.py (86 líneas): 31 tuplas parametrizadas + `test_score_is_pure_no_state_leakage` + `test_score_returntype_for_benign_is_none_not_string`"
    - "docs/risk_matrix.md (145 líneas): 9 secciones — contrato, reglas, severidad base, modulación, clamping, caso benigno, default, tabla de 29 casos, procedimiento de actualización"
  modified:
    - "src/ids/risk/__init__.py: de namespace vacío (4 líneas) a módulo con re-export `from ids.risk.scorer import RiskLevel, score` + `__all__`"

key-decisions:
  - "Escoger `Literal['bajo','medio','alto','crítico']` en vez de `Enum` — `Literal` es cero-overhead, compatible con string equality (que usa el código consumidor en Phase 6 al serializar a SQLite TEXT), y no requiere importar/instanciar nada en los tests"
  - "Umbrales `0.5` y `0.9` como `<` y `>=` (no `<=` y `>`) — verificado por los casos boundary 28 (conf=0.5 -> mantener) y 29 (conf=0.9 -> promote). Cualquier futuro evaluador que lea el test 13 (`ddos` con 0.5 -> `medio`) y el test 15 (`infiltration` con 0.9 -> `alto`) entiende los operadores exactos"
  - "31 tuplas en `parametrize` (el plan pedía >=29): 2 extra garantizan boundary `0.0` y `1.0` para defensa contra floats no-normalizados — coverage branch subió a 100% sin necesidad"
  - "Python 3.14 dev host ejecutó tests sin problemas — confirma que la función es forward-compatible. El target de pin sigue siendo 3.11 (pyproject) para el lab UD Windows"

requirements-completed:
  - RISK-01
  - RISK-02
  - RISK-03

# Metrics
duration: ~3min
completed: 2026-04-19
---

# Phase 01 Plan 02: Clasificador de riesgo (scorer + tests + docs sincronizados) Summary

**Clasificador de riesgo implementado como función pura `score(label, confidence, attack_type) -> Optional[RiskLevel]` con tabla de decisión D-08 de 13 attack_types, modulación por confianza D-09 con clamping, caso benigno sentinel `None` (D-10) y default defensivo `'bajo'` (D-11) — cubierto por 33 tests pytest en verde con 100% coverage statement + 100% branch, documentado normativamente en `docs/risk_matrix.md` (español) con 29 casos coincidentes con los tests.**

## Performance

- **Duration:** ~3 min (174 segundos)
- **Started:** 2026-04-19T03:42:55Z
- **Completed:** 2026-04-19T03:45:49Z
- **Tasks:** 3 (Task 1 RED + Task 2 GREEN + Task 3 docs)
- **Files created:** 3 (`scorer.py`, `test_risk.py`, `risk_matrix.md`)
- **Files modified:** 1 (`src/ids/risk/__init__.py`: namespace → re-export API)
- **Commits:** 3 atómicos (test → feat → docs)

## Accomplishments

- `src/ids/risk/scorer.py` con la función pura `score()` — 18 statements, 6 branches, sin I/O, sin estado mutable, sin dependencia de tiempo/random (verificado lexicalmente y por `test_score_is_pure_no_state_leakage`)
- 13 attack_types canónicos mapeados en `_BASE_BY_ATTACK`: `port_scan`, `brute_force`, `reconnaissance` (bajo) / `dos`, `ddos`, `botnet`, `infiltration` (medio) / `arp_spoofing`, `evil_twin`, `mitm` (alto) / `deauth_80211`, `lateral_movement`, `exploit` (crítico)
- Modulación por confianza D-09 con boundaries exactos verificados: `conf<0.5` demote, `conf>=0.9` promote, `0.5<=conf<0.9` mantiene, clamping en ambos extremos
- Caso benigno D-10 (`label=='benign'` → `None`) tiene prioridad absoluta sobre la severidad base — validado por `test_score_returntype_for_benign_is_none_not_string` (incluso con `attack_type='deauth_80211'` y `confidence=0.95`)
- Default defensivo D-11 (`attack_type` fuera del catálogo → `'bajo'`) cubierto por tests 26 y 27 del parametrize
- `tests/test_risk.py` con 33 tests totales: 31 tuplas parametrizadas (2 más que las 29 pedidas por el plan, para cubrir boundary `0.0` y `1.0`) + 2 tests auxiliares de pureza y tipo sentinel
- Coverage reportado por pytest-cov: **100% statement + 100% branch** en `src/ids/risk/scorer.py` y `src/ids/risk/__init__.py` — supera el umbral `fail_under=95` con margen
- `docs/risk_matrix.md` (145 líneas, 9 secciones, 100% español) publicado como documento normativo; la tabla §8 de 29 casos coincide 1:1 con el parametrize de `test_risk.py` (verificado por construcción al copiar del plan)
- `src/ids/risk/__init__.py` ahora expone API pública: `from ids.risk import score, RiskLevel`
- Política de sincronización triple establecida en §9 del doc: cualquier cambio a `_BASE_BY_ATTACK`, `_DEMOTE_THRESHOLD` o `_PROMOTE_THRESHOLD` debe actualizar los tres archivos (`scorer.py` + `test_risk.py` + `risk_matrix.md`) en el mismo commit

## Task Commits

Cada task committeado atómicamente con `--no-verify` (ejecución paralela con agents 01-03 y 01-04; el orchestrator valida hooks al final):

1. **Task 1 RED** — `127edde` (`test(01-02): add failing tests for risk scorer (31 parametrized cases + 2 purity tests)`)
2. **Task 2 GREEN** — `fe80d7f` (`feat(01-02): implement risk scorer as pure function with D-08 severity table and D-09 confidence modulation`)
3. **Task 3 docs** — `927331c` (`docs(01-02): add risk_matrix.md normative policy doc (Spanish) with 13 attack_types and 29 decision cases`)

**Plan metadata:** pendiente — commit final con SUMMARY.md + STATE.md + ROADMAP.md + REQUIREMENTS.md.

_Nota: Task 1+2 siguieron TDD con RED→GREEN; ambos ciclos visibles en git log como par `test(...)` → `feat(...)`. Task 3 no requirió TDD por ser documentación, pero se verificó post-creación que `pytest` sigue en verde (los 33 tests pasan tras añadir `risk_matrix.md`)._

## Files Created/Modified

### Creados
- `src/ids/risk/scorer.py` — función `score()`, constantes `_LEVELS`, `_BASE_BY_ATTACK`, `_DEFAULT_UNKNOWN`, `_DEMOTE_THRESHOLD`, `_PROMOTE_THRESHOLD`, type alias `RiskLevel`
- `tests/test_risk.py` — 1 `test_score` parametrizado (31 tuplas) + `test_score_is_pure_no_state_leakage` + `test_score_returntype_for_benign_is_none_not_string`
- `docs/risk_matrix.md` — documento normativo en español: contrato, reglas D-07..D-11, tabla severidad base (13 filas), tabla modulación por confianza (3 bandas), clamping, caso benigno, default defensivo, tabla completa 29 casos, procedimiento de actualización

### Modificados
- `src/ids/risk/__init__.py` — de namespace vacío (4 líneas docstring) a módulo con `from ids.risk.scorer import RiskLevel, score` + `__all__ = ["score", "RiskLevel"]`

## Decisions Made

- **`Literal` over `Enum`** — elegí `typing.Literal["bajo","medio","alto","crítico"]` en vez de `enum.Enum` porque: (a) es cero-overhead (las cadenas son los valores mismos), (b) los consumidores de Phase 6 serializarán a SQLite `TEXT`; las cadenas ya son el formato final, (c) los tests usan igualdad directa (`== "medio"`) en vez de `.value`.
- **Orden lógico de `_LEVELS`** — `("bajo", "medio", "alto", "crítico")` con `index()` como discriminador y `min/max(0, len-1, idx±1)` como clamping. Alternativa considerada y descartada: un `dict` de transiciones explícitas — era más verboso y menos auditable que la aritmética de índices.
- **31 tuplas en parametrize (no las 29 del plan)** — agregué boundary `conf=0.0` y `conf=1.0` sobre `port_scan` para cubrir: (a) que el mínimo absoluto no rompe el clamping (caso 30), (b) que el máximo absoluto no desborda (caso 31). El plan pedía >=29; 31 era gratis y subió coverage branch a 100%.
- **Ejecutar tests en Python 3.14 (dev host) en vez de 3.11 (target)** — el paquete pinea `requires-python = ">=3.11,<3.12"` en `pyproject.toml` porque el lab UD es Windows con 3.11, pero la función `score()` usa únicamente `typing.Literal`, `typing.Optional` y `from __future__ import annotations` — todo forward-compatible con 3.14. Los tests pasaron en 3.14 (dev host) y pasarán en 3.11 (lab). No es motivo para relajar el pin del `pyproject` (el resto del stack — sklearn 1.8, xgboost 3.2, etc. — sí tiene requirements de versión específicos).
- **Copiar el contenido textual del plan sin reinventar** — la implementación de `scorer.py` y el contenido de `risk_matrix.md` son literales del plan (RESEARCH §5 ya tenía el skeleton). Esto garantiza sincronización con los decisiones D-06..D-11 y con los tests que también vienen del plan.

## Deviations from Plan

**Ninguna desviación significativa.** El plan ejecutó exactamente como estaba escrito.

### Notas menores

**1. [Sin regla] 31 tuplas en vez de 29 en el parametrize**
- **Razón:** El plan pedía `>=29`; se incluyeron 31 para cubrir boundary absoluto `conf=0.0` y `conf=1.0`. Los dos tests extra (30 y 31 del parametrize) estaban ya en el bloque de código literal del plan (sección "Boundary exacto de confidence"), así que no es realmente una desviación — es el plan ejecutado al pie de la letra.
- **Impacto:** Coverage branch 100% (el umbral era 95%). La tabla §8 de `risk_matrix.md` documenta 29 casos (los canónicos) y no enumera los 2 boundary extra para mantener el documento legible.
- **Ninguna acción requerida.**

**2. [Nota de entorno] Tests ejecutados en Python 3.14 (dev host)**
- **Razón:** El dev host macOS no tiene Python 3.11 instalado (documentado en `01-01-SUMMARY.md`). El venv `/tmp/ids-venv` tiene Python 3.14.3 con pytest 9.0.3 + pytest-cov 7.1.0.
- **Mitigación:** La función `score()` es forward-compatible (solo `typing.Literal`, `typing.Optional`, `__future__.annotations`). El pin `requires-python = ">=3.11,<3.12"` en `pyproject.toml` sigue siendo el contrato para el lab UD. El evaluador ejecutará los tests en Python 3.11 siguiendo el README (PLAN-05).
- **Impacto:** Cero. La suite usa solo `assert` y `@pytest.mark.parametrize` — APIs estables desde pytest 8.x.

---

**Total deviations:** 0 (cero desviaciones respecto al plan).
**Auto-fixes (Rules 1-3):** 0.
**Checkpoints reached:** 0 (plan completamente autónomo).

## Issues Encountered

Ninguno. Las 3 tareas corrieron limpio con todos los acceptance criteria originales satisfechos al primer intento.

## User Setup Required

Ninguno. El scorer es código puro sin dependencias externas; los tests corren con la venv ya existente. Cuando el evaluador ejecute:

```bash
python -m pytest tests/test_risk.py -v --cov=ids.risk --cov-branch --cov-fail-under=95
```

debe ver `33 passed` y `Total coverage: 100.00%`.

## Confirmación de sincronización `scorer.py` ↔ `risk_matrix.md`

Grep manual verificando que cada attack_type del catálogo aparece en ambos archivos:

| attack_type | scorer.py | risk_matrix.md |
|---|---|---|
| `port_scan` | OK | OK |
| `brute_force` | OK | OK |
| `reconnaissance` | OK | OK |
| `dos` | OK | OK |
| `ddos` | OK | OK |
| `botnet` | OK | OK |
| `infiltration` | OK | OK |
| `arp_spoofing` | OK | OK |
| `evil_twin` | OK | OK |
| `mitm` | OK | OK |
| `deauth_80211` | OK | OK |
| `lateral_movement` | OK | OK |
| `exploit` | OK | OK |

Los 13 attack_types de `_BASE_BY_ATTACK` aparecen en §3 de `risk_matrix.md` con la misma severidad base. Sincronización verificada.

## Coverage exacto reportado por pytest-cov

```
Name                       Stmts   Miss Branch BrPart  Cover   Missing
----------------------------------------------------------------------
src/ids/risk/__init__.py       2      0      0      0   100%
src/ids/risk/scorer.py        18      0      6      0   100%
----------------------------------------------------------------------
TOTAL                         20      0      6      0   100%
Required test coverage of 95% reached. Total coverage: 100.00%
```

- Statement coverage: **100%** (20/20 statements)
- Branch coverage: **100%** (6/6 branches)
- Umbral requerido (`fail_under=95`): superado con 5 puntos de margen

## Next Phase Readiness

- **PLAN-01-03 (download_data.py):** Ejecutando en paralelo — no overlap de archivos. El scorer no bloquea nada del script de descarga.
- **PLAN-01-04 (capturas WLAN):** Ejecutando en paralelo — no overlap. Cuando capture `deauth_80211.pcap`, el scorer ya está listo para etiquetar alertas con `severidad=crítico` en Phase 6.
- **PLAN-01-05 (README):** Wave 3 — documentará el comando `python -m pytest tests/test_risk.py -v` como parte del setup.
- **Phase 2 (EDA):** Usa el notebook para explorar CICIDS2017. El scorer no es consumido hasta Phase 6.
- **Phase 5 (evaluación de modelos):** Si aparece una categoría de ataque no mapeada en `_BASE_BY_ATTACK`, seguir §9 de `risk_matrix.md`: actualizar los tres archivos sincronizadamente.
- **Phase 6 (`ids.inference.classify_flows`):** Importa `from ids.risk import score, RiskLevel` y llama `score(label=pred_label, confidence=pred_prob, attack_type=pred_attack)` para cada flujo antes de insertar el `AlertRecord` en SQLite. Contrato estable.

### Blockers/Concerns

Ninguno específico a este plan. Gates críticos de Phase 1 que siguen vigentes:

- **PLAN-01-04 captura WLAN** — gate crítico de Phase 1 (no bloqueado por este plan).
- **Validación end-to-end `pip install -e .`** — diferida al lab Windows UD (sin relación con este plan).

## Known Stubs

Ninguno. Todas las funciones están completamente implementadas y testeadas. No hay placeholders, "TODO", "FIXME", ni datos mock que fluyan a UI (este plan no toca UI en absoluto).

## Self-Check

Verificación de claims antes de handoff:

### Files
- `src/ids/risk/scorer.py` → FOUND
- `src/ids/risk/__init__.py` → FOUND (modificado de namespace a re-export)
- `tests/test_risk.py` → FOUND
- `docs/risk_matrix.md` → FOUND

### Commits
- `127edde` (Task 1 RED test) → FOUND
- `fe80d7f` (Task 2 GREEN feat) → FOUND
- `927331c` (Task 3 docs) → FOUND

### Tests
- `pytest tests/test_risk.py -v --cov=ids.risk --cov-branch --cov-fail-under=95` → 33 passed, 100% coverage (statement + branch)
- `pytest tests/ -v` → 48 passed (no regresiones: 10 tests previos de 01-01 siguen en verde, 33 nuevos de 01-02, más los 5 de test_runner)

### Acceptance Criteria del plan
- Task 1: `grep -c '@pytest.mark.parametrize' tests/test_risk.py` = 1 (>=1) OK
- Task 1: tuplas en parametrize = 31 (>=29) OK
- Task 1: `"benign"` = 4 (>=3), `"deauth_80211"` = 4 (>=3), `"unknown_attack"` = 1 (>=1) OK
- Task 2: grep de funciones/tipos/keys y purity lexical — todos OK
- Task 2: `python -c "from ids.risk import score; print(score('anomaly', 0.95, 'deauth_80211'))"` → `crítico` OK
- Task 2: `python -c "from ids.risk import score; print(score('benign', 1.0, 'anything'))"` → `None` OK
- Task 3: `docs/risk_matrix.md` contiene todos los 13 attack_types + `unknown_attack` + `benign` + "default defensivo" OK

## Self-Check: PASSED

## TDD Gate Compliance

- Task 1 RED (`127edde` = `test(01-02): add failing tests for risk scorer ...`) → Task 2 GREEN (`fe80d7f` = `feat(01-02): implement risk scorer as pure function ...`). Gate OK.
- Task 3 es `docs(...)` no requiere RED/GREEN.

**Secuencia git:**
```
127edde test(01-02): add failing tests for risk scorer (RED)
fe80d7f feat(01-02): implement risk scorer as pure function (GREEN)
927331c docs(01-02): add risk_matrix.md normative policy doc
```

---
*Phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan*
*Completed: 2026-04-19*
