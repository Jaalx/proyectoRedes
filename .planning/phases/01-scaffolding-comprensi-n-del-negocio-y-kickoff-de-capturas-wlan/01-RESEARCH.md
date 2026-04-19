# Phase 1: Scaffolding, Comprensión del Negocio y Kickoff de Capturas WLAN — Research

**Researched:** 2026-04-18
**Domain:** Python packaging (src/ layout), cross-platform runner, reproducible pip environments, deterministic risk scoring, CICIDS2017/LYCOS dataset acquisition, 802.11 WLAN capture with aircrack-ng
**Confidence:** HIGH

---

## Summary

Phase 1 is an infrastructure phase: it delivers the `ids` installable package, the pinned dependency set, the risk-scorer pure function, the dataset download script, and the first WLAN capture artifacts. Nothing here trains a model or exposes an API — everything else depends on this foundation being correct.

The five research areas converge on **conservative, Windows-first choices**: a PEP 621 `pyproject.toml` with `setuptools` (not hatchling, not poetry) for maximum tutorial availability; a `run.py` that uses stdlib `argparse` + `subprocess` with platform-aware signal handling to replace `make` on Windows; LYCOS-IDS2017 fetched from the canonical Le Mans university host (`lycos-ids.univ-lemans.fr`) with SHA256 computed and pinned on first download; a risk scorer that is a single `score()` function with a frozen decision table backed by ~22 parameterized pytest cases; and the aircrack-ng procedure from Kali Live USB for deauth + benign WLAN captures.

**Primary recommendation:** Scope Phase 1 to land the **scaffolding + risk scorer + dataset download script + README** in the first week (deterministic, pure-code work), then **schedule the WLAN capture sub-phase in parallel during week 2** (non-deterministic, depends on lab access + NIC availability). Keep the capture as a gate that can escalate to the advisor without blocking the code deliverables.

**Critical correction to CONTEXT.md D-18:** The Alfa **AWUS036ACM** uses the **MT7612U (MediaTek)** chipset, not rtl8812au. rtl8812au is the chipset of the Alfa **AWUS036ACH**. Both work for monitor mode on Kali, but the drivers, commands, and driver status differ. See §6 for details.

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Empaquetado y entry points:**
- **D-01:** Nombre del paquete importable es **`ids`** (corto, claro, alineado con ARCHITECTURE.md). `from ids.inference import classify_flows`.
- **D-02:** Layout **src/** — `src/ids/` + `pyproject.toml` con `tool.setuptools.packages.find` o equivalente moderno. Instalación en modo editable con `pip install -e .`.
- **D-03:** **Solo `run.py`** como runner multiplataforma. NO se usa Makefile. Targets expuestos: `python run.py setup`, `download-data`, `train`, `run`, `test`, `demo`. Razón: lab es Windows (sin make nativo), desarrollador en macOS; un único script elimina sorpresas de plataforma.
- **D-04:** Entorno Python con **venv + pip** estándar (no uv, no poetry). `python -m venv .venv && pip install -r requirements.txt && pip install -e .`.
- **D-05:** `run.py demo` lanza **ambos procesos** (uvicorn en 127.0.0.1:8000 + Streamlit en 127.0.0.1:8501) vía `subprocess` con shutdown limpio en Ctrl+C.

**Tabla de clasificación de riesgo:**
- **D-06:** Función pura `score(label, confidence, attack_type) → {"bajo", "medio", "alto", "crítico"}` en `src/ids/risk/scorer.py`. Sin efectos secundarios, 100% testable.
- **D-07:** **Eje principal: tipo de ataque**. La confianza del modelo modula el nivel base, no lo determina.
- **D-08:** Severidad base por tipo:
  - `bajo`: port scan, brute force, reconocimiento
  - `medio`: DoS, DDoS, botnet, infiltration
  - `alto`: ARP spoofing, evil twin, MITM
  - `crítico`: deauth 802.11, movimiento lateral entre VLANs, exploits activos
- **D-09:** Modulación por confianza:
  - `confidence < 0.5` → bajar un nivel (p. ej. DoS+conf=0.4 → bajo)
  - `confidence ≥ 0.9` → subir un nivel (p. ej. DoS+conf=0.95 → alto)
  - `0.5 ≤ confidence < 0.9` → mantener nivel base
  - Clamping: no baja debajo de `bajo` ni sube sobre `crítico`
- **D-10:** **Benigno = sin alerta**. `score("benign", *, *)` retorna `None` (o sentinel "no-alert"); el flujo NO se inserta en la tabla `alerts`. Queda la decisión de loggear en `events` como auditoría para Phase 6 (persistencia).
- **D-11:** La tabla de decisión se documenta en `docs/risk_matrix.md` con ejemplos de cada rama. Tests (`tests/test_risk.py`) cubren: todos los tipos × los 3 rangos de confianza + caso benigno + tipo desconocido (defensa: retornar `bajo` para ataques no mapeados).

**Captura WLAN — alcance y labeling:**
- **D-12:** **Solo deauth 802.11 como ataque WLAN mínimo viable** para Phase 1. Evil twin y ARP spoofing quedan como **stretch / v2**.
- **D-13:** Labeling **por archivo**. Un `.pcap` = una clase. Archivos: `data/raw/captures/deauth_80211.pcap` (ataque), `data/raw/captures/benign_wlan.pcap` (tráfico normal de referencia).
- **D-14:** Procedimiento de captura documentado en `docs/capture_procedure.md` — herramienta usada, interfaz, modo monitor, duración, equipo Cisco/Catalyst, AP de referencia, cliente(s) víctima, comando exacto del ataque.

**Dataset base:**
- **D-15:** **LYCOS-IDS2017** (Lanvin et al. CRiSIS 2022) en lugar de CICIDS2017 oficial UNB. Razón: labels corregidos, 21 features miscalculados arreglados, duplicados eliminados.
- **D-16:** **Política git**: `data/raw/` en `.gitignore`. Script `scripts/download_data.py` (o comando `python run.py download-data`) descarga y valida hash. URL + hash documentados en `README.md` y en el propio script.
- **D-17:** **Subsample estratificado** ~500k–1M filas. Reporte final usa full dataset en una única corrida documentada.

### Claude's Discretion

- **D-18 (NIC WLAN):** Usuario NO sabe qué NIC tiene disponible. Claude recomienda USB **Alfa AWUS036ACM (chipset rtl8812au)** — **NOTA: este texto contiene un error de chipset en CONTEXT.md. Ver §6 de esta research. AWUS036ACM = MT7612U; rtl8812au = AWUS036ACH.** Ambos funcionan en Kali; la research confirma AWUS036ACM como la recomendación. Si el lab UD no provee uno, escalar al docente en Week 1.
- **D-19 (Herramienta captura):** Claude recomienda **Kali Live USB + aircrack-ng suite** — evita pelear con drivers en Windows. Flujo: bootear Kali desde USB → capturar con `airodump-ng` + `aireplay-ng` → guardar `.pcap` → copiar al equipo Windows.
- **D-20 (Versión Python exacta):** 3.11.x (3.11.9+ preferido).
- **D-21 (Autor / metadatos):** `20202020028` (Javier Álvarez) como autor; licencia MIT o "Academic Use Only" — Claude decide en planning.

### Deferred Ideas (OUT OF SCOPE)

- **Evil twin capture** — stretch dentro de Phase 1 si sobra tiempo tras deauth. Requiere hostapd.
- **ARP spoofing capture** — aplazado.
- **Git LFS para el dataset** — rechazado.
- **Dataset AWID para WLAN** — aplazado a v2 como backup.
- **Modulación de riesgo por contexto temporal** (hora del día, día laborable) — aplazado; el scorer es stateless por diseño.
- **CI/CD con GitHub Actions** — fuera de alcance.
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| **SETUP-01** | Repositorio se instala con `pip install -r requirements.txt` en Windows limpio del lab UD | §1 `pyproject.toml`, §2 `requirements.txt` pinned versions, §3 `run.py setup` wraps venv+install |
| **SETUP-02** | `requirements.txt` fija versiones exactas (`==`) para las 10 libs críticas; `pip check` sin conflictos | §2 full pinned manifest + transitive compat matrix verified against CLAUDE.md TL;DR + STACK.md |
| **SETUP-03** | `pyproject.toml` define el paquete `ids` (src-layout) instalable con `pip install -e .` | §1 exact `[project]`/`[build-system]`/`[tool.setuptools.packages.find]` template |
| **SETUP-04** | `run.py` multiplataforma expone `setup`, `download-data`, `train`, `run`, `test`, `demo` (equivalente a Makefile en macOS/Linux) | §3 argparse subparsers + subprocess.Popen pattern with signal handling |
| **SETUP-05** | Random seeds fijados (`42`) en split, SMOTE, RF, XGBoost, AE | §1 centralized `ids.config.SEED = 42`; propagated via `random_state=42` in every stochastic call in later phases |
| **DATA-02** | Capturas propias `.pcap` de al menos deauth 802.11 (D-12 limita a solo deauth como MVP) en `data/raw/captures/` | §6 aircrack-ng procedure + §8 .gitignore allows captures/ tracked |
| **DATA-03** | Documentación del procedimiento de captura (herramienta, interfaz, modo monitor, duración) | §6 `docs/capture_procedure.md` structure + metadata required |
| **RISK-01** | `src/ids/risk/scorer.py` es función pura sin efectos secundarios | §5 implementation pattern — stdlib-only, `@functools.lru_cache` optional, no I/O |
| **RISK-02** | Tabla de decisión documentada | §5 `docs/risk_matrix.md` decision-table template with full enumeration of (attack × confidence) cells |
| **RISK-03** | Tests unitarios cubren todas las ramas (branch coverage) | §5 parametrized pytest matrix: 22 cases minimum, ≥95% branch coverage via `pytest --cov=ids.risk --cov-branch` |
| **DOC-01** | `README.md` en español con 3 comandos máximo (install, train, run), validado en Windows lab | §9 README structure + `run.py` as the "3 commands" abstraction |
</phase_requirements>

---

## Project Constraints (from CLAUDE.md)

Directives extracted from `./CLAUDE.md` that the planner MUST verify compliance against:

1. **Stack pins are mandatory** — CLAUDE.md §TL;DR gives exact versions; deviating is forbidden. `pandas==2.2.3` (NOT 3.0.x), `scikit-learn==1.8.0`, `xgboost==3.2.0`, `imbalanced-learn==0.14.1`, `keras==3.14.0`, `tensorflow==2.21.0`, `fastapi==0.136.0`, `streamlit==1.56.0`, `nfstream==6.6.0`, `scapy==2.7.0`, `joblib==1.5.3`, `pytest>=8.3,<9` (NOT 9.x).
2. **Python 3.11.9+ only** — do NOT upgrade to 3.12/3.13. Pin via venv, not in requirements.txt (pip can't constrain the interpreter).
3. **No Conda / Poetry / uv** — venv + pip only (reinforced by D-04).
4. **No `.h5` for Keras** — save as `.keras` (Phase 4 constraint, but stack decision lives here).
5. **No SQLAlchemy** — stdlib `sqlite3` (Phase 6 constraint).
6. **No Flask, no PyShark, no CICFlowMeter-Java** — ecosystem bans.
7. **Idioma:** README.md + UI en español. `docs/` en español.
8. **No modificar** `20202020028_EntregaNo3 (1).pdf` en la raíz del repositorio.
9. **GSD workflow enforcement** — entry points are `/gsd:quick`, `/gsd:debug`, `/gsd:execute-phase`. Direct repo edits outside a GSD workflow are not permitted.
10. **Conventions and Architecture** — both sections in CLAUDE.md say "not yet established" → Phase 1 DEFINES these conventions (repo layout, runner pattern, test style, doc structure). Downstream phases inherit what Phase 1 sets.

---

## Architectural Responsibility Map

Phase 1 is a greenfield scaffolding phase. The "tiers" map to repository sub-systems rather than classic application tiers.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Package definition (`ids` importable via `pip install -e .`) | Packaging / build | — | Owned by `pyproject.toml`. Must be at repo root; all downstream imports depend on it. |
| Dependency pinning (`requirements.txt`) | Packaging / build | CI / reproducibility | Single file checked into git; both user install and future CI consume it. |
| Cross-platform runner (`run.py`) | Developer tooling / UX | Packaging (bootstraps venv+deps) | Single entry point for humans; abstracts over platform differences (Windows ≠ macOS). |
| Risk scorer (`src/ids/risk/scorer.py`) | Domain logic (pure library) | — | Pure function, no I/O, no external dependencies. Tested as a unit, reused by `ids.inference` in Phase 6. |
| Risk matrix docs (`docs/risk_matrix.md`) | Documentation / policy | Testable artifact | Markdown file; the test suite and the markdown must stay in sync (D-11). |
| Dataset download (`scripts/download_data.py`) | Data acquisition | Reproducibility (hash validation) | Separate script (not part of `ids` package). Callable from `run.py download-data`. |
| `.gitignore` | Repo hygiene | — | Gates what lands in git. Must cover venv, datasets, build artifacts, captures-except-pcap. |
| WLAN capture artifacts (`data/raw/captures/*.pcap`) | Data (committed) | Documentation (capture procedure) | Small binary files committed to repo (D-16 only gitignores `data/raw/cicids2017/`, NOT captures). |
| Capture procedure docs (`docs/capture_procedure.md`) | Documentation / runbook | Reproducibility | Human-followable steps for re-running the capture; metadata required by DATA-03. |
| README.md | Documentation / user onboarding | — | First-impression doc; evaluator reads this first on Windows lab PC. |

---

## Standard Stack

All versions below are derived from `.planning/research/STACK.md` (verified against PyPI on 2026-04-18) and `CLAUDE.md` §TL;DR. Phase 1 installs the full stack even though it only directly uses a subset — doing so catches transitive conflicts NOW rather than in Phase 2-7.

### Core (Phase 1 directly exercises)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.11.9+ (≤3.11.x) | Interpreter | Pinned per D-20 + CLAUDE.md; lab Windows wheel availability. [CITED: CLAUDE.md §TL;DR] |
| setuptools | ≥67.6 | Build backend for `pyproject.toml` | Only backend guaranteed to support `src/` layout auto-discovery via `[tool.setuptools.packages.find]` with zero-config. [CITED: setuptools 82.0.1 docs — `packaging.python.org/en/latest/guides/writing-pyproject-toml/`] |
| pip | latest from Python 3.11.9 | Installer | Standard. D-04 forbids poetry/uv. |
| pytest | 8.3.5 (pin `>=8.3,<9`) | Test runner | CLAUDE.md forbids 9.x. |

### Full stack (installed by Phase 1 but exercised later)
Identical to `.planning/research/STACK.md` — Phase 1 simply instantiates it. Versions reproduced here for the planner's convenience:

```
# Core runtime
numpy>=2.2,<2.5
pandas==2.2.3            # HARD PIN — NOT 3.0.x
scipy>=1.13

# ML
scikit-learn==1.8.0
xgboost==3.2.0
imbalanced-learn==0.14.1
joblib==1.5.3

# Deep learning
keras==3.14.0
tensorflow==2.21.0

# Network
nfstream==6.6.0
scapy==2.7.0

# Web API
fastapi==0.136.0
uvicorn[standard]==0.44.0
pydantic>=2.9,<3
python-multipart==0.0.20

# Dashboard
streamlit==1.56.0
plotly==6.7.0

# Interpretability (optional)
shap==0.51.0
```

**`requirements-dev.txt`:**
```
jupyterlab==4.5.6
nbconvert>=7.16
pytest>=8.3,<9
pytest-cov>=5.0          # for branch coverage on risk scorer (RISK-03)
```

[VERIFIED: .planning/research/STACK.md — versions cross-checked against PyPI 2026-04-18]

### Alternatives Considered
| Instead of | Could Use | Tradeoff | Decision |
|------------|-----------|----------|----------|
| setuptools | hatchling, poetry-core, flit | hatchling is modern but less tutorial coverage; poetry-core requires poetry ecosystem (forbidden by D-04); flit is minimalist but less flexible | Use setuptools — D-04 + maximal Windows/tutorial compatibility |
| requirements.txt | pyproject.toml `[project.dependencies]` only | Dependencies in pyproject.toml would remove duplication but D-04 + SETUP-02 explicitly require `requirements.txt` with `==` pins; pyproject.toml version specifiers are less strict by convention | Keep BOTH — see §1 for the pattern |
| argparse | click, typer | click/typer have better UX but add dependencies. D-04 / KISS says stdlib only for `run.py` | argparse (stdlib) |
| LYCOS-IDS2017 | Original CICIDS2017 from UNB | Original has 21 bugs (Engelen WTMC 2021); LYCOS fixes them | LYCOS per D-15 |
| Alfa AWUS036ACM | AWUS036ACH (rtl8812au) | ACH needs out-of-tree driver (`aircrack-ng/rtl8812au` DKMS); ACM has MT7612U in-kernel since 4.19 (plug-and-play on Kali) | ACM — see §6 chipset correction |

**Installation command sequence (for `run.py setup` reference):**
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS:   source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-dev.txt  # optional
pip install -e .                      # editable install of ids/
python -c "import ids; print(ids.__version__)"   # smoke test
pip check                              # fail on conflicts
```

**Version verification (pre-install):** Planner SHOULD run `pip index versions <pkg>` or `pip install --dry-run -r requirements.txt` once to confirm no version was silently yanked from PyPI between 2026-04-18 (research date) and Phase 1 execution. Stack versions are frozen for the duration of the project; bump only on genuine security advisory.

---

## 1. pyproject.toml for src/ Layout with Setuptools

### Exact Template

```toml
# pyproject.toml  (repo root)

[build-system]
requires = ["setuptools>=67.6", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "ids"
version = "0.1.0"
description = "Sistema inteligente de detección de amenazas en LAN/WLAN — entregable académico Redes de Comunicaciones III, Universidad Distrital"
readme = "README.md"
requires-python = ">=3.11,<3.12"          # pin to 3.11.x per D-20
license = { text = "MIT" }                # or "Academic Use Only" per D-21 planner's call
authors = [
    { name = "Javier Álvarez", email = "jalvarezl@udistrital.edu.co" },
]
keywords = ["ids", "intrusion-detection", "cicids2017", "ml", "academic"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Education",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.11",
    "Operating System :: Microsoft :: Windows",
    "Operating System :: POSIX",
    "Operating System :: MacOS",
    "Topic :: Security",
    "Topic :: Scientific/Engineering :: Artificial Intelligence",
]
# Runtime deps duplicated as minimum constraints; exact pins live in requirements.txt
# Rationale: pyproject.toml says "what this package needs to import"; requirements.txt
# says "what the reproducible bundle is". Decouples library authorship from reproducibility.
dynamic = ["dependencies"]

[tool.setuptools.dynamic]
dependencies = { file = ["requirements.txt"] }

[tool.setuptools.packages.find]
where = ["src"]
include = ["ids*"]
exclude = ["tests*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]   # redundant with src-layout editable install, defensive

[tool.coverage.run]
branch = true
source = ["ids"]

[tool.coverage.report]
show_missing = true
fail_under = 95         # enforces RISK-03 branch coverage target
```

[CITED: setuptools docs — https://setuptools.pypa.io/en/latest/userguide/package_discovery.html]
[CITED: PEP 621 — pyproject.toml project metadata, official packaging guide]
[CITED: PEP 660 — editable installs for pyproject.toml; `pip install -e .` requires setuptools ≥64, which is well below ≥67.6]

### Key Details Planner Must Honor

1. **`requires-python = ">=3.11,<3.12"`** — hard constraint; `pip install` will refuse on 3.12+ with a clear error rather than silently degrading. Cheap defense against D-20 drift.
2. **`dynamic = ["dependencies"]` + `[tool.setuptools.dynamic]`** — the `dependencies` field is read from `requirements.txt`. This is the ONLY way to avoid duplicating the full pin list in two files. Verified compatible with `pip install -e .` as of setuptools 67.6+. [CITED: setuptools userguide/pyproject_config.html]
3. **`[tool.setuptools.packages.find] where = ["src"]`** — required for src-layout auto-discovery. Without it, `pip install -e .` may succeed but `import ids` fails at runtime on some setuptools versions. [CITED: setuptools `#3346`, `#3767` issues — explicit `where` avoids known bugs]
4. **`pythonpath = ["src"]`** in `[tool.pytest.ini_options]` — defensive; covers the edge case where tests run before `pip install -e .`.
5. **`fail_under = 95`** in coverage config — makes RISK-03 auditable via `pytest --cov` exit code; CI-friendly even without CI.

### Windows-specific Gotchas

- **`pip install -e .` on Windows with only `pyproject.toml`** works if setuptools ≥64 AND the shipped `pip` understands PEP 660. Python 3.11.9 ships `pip ≥23.2` which handles this. [CITED: PEP 660; pip changelog]
- **`SETUPTOOLS_ENABLE_FEATURES="legacy-editable"` fallback** — if the modern PEP 660 path fails on a specific Windows lab PC, setting this env var before `pip install -e .` switches to the old `easy-install.pth` mechanism. Document in README troubleshooting. [CITED: pypa/setuptools issue #3767]
- **No `setup.py` or `setup.cfg` needed** — a pure pyproject.toml project is fully supported by pip ≥19.1+ and setuptools ≥64. Do NOT add a shim `setup.py` "for safety" — it introduces its own failure modes. [CITED: PEP 660 + pip #6375]

**Assumption flags:**
- `[ASSUMED]` Student's email — `jalvarezl@udistrital.edu.co` is a placeholder; replace with the student's actual email before committing. Planner to confirm.
- `[ASSUMED]` License choice — MIT recommended as the well-known default; "Academic Use Only" is a non-standard license (SPDX does not have a canonical identifier for it) and can confuse tooling. MIT is the safer default unless the student's advisor specifies otherwise.

---

## 2. requirements.txt — Exact Pins and Transitive Compat

### Full Manifest (`requirements.txt`)

```txt
# ===== Core runtime =====
numpy>=2.2,<2.5
pandas==2.2.3
scipy>=1.13

# ===== Machine learning =====
scikit-learn==1.8.0
xgboost==3.2.0
imbalanced-learn==0.14.1
joblib==1.5.3

# ===== Deep learning (autoencoder — Phase 4) =====
keras==3.14.0
tensorflow==2.21.0

# ===== Network / pcap (Phase 3+) =====
nfstream==6.6.0
scapy==2.7.0

# ===== Web API (Phase 6) =====
fastapi==0.136.0
uvicorn[standard]==0.44.0
pydantic>=2.9,<3
python-multipart==0.0.20

# ===== Dashboard (Phase 7) =====
streamlit==1.56.0
plotly==6.7.0

# ===== Interpretability (Phase 5 — optional value-add) =====
shap==0.51.0
```

**`requirements-dev.txt`:**

```txt
jupyterlab==4.5.6
nbconvert>=7.16
pytest>=8.3,<9
pytest-cov>=5.0
```

### Transitive Compatibility — Known-Safe as of 2026-04-18

[VERIFIED: `.planning/research/STACK.md` §"Version Compatibility" + PyPI live metadata]

| Pair | Status | Notes |
|------|--------|-------|
| pandas 2.2.3 ↔ numpy 2.2–2.4 | ✓ | pandas 2.2.3 officially supports numpy ≥1.22, ≤2.x |
| pandas 2.2.3 ↔ Python 3.11 | ✓ | Official support 3.9–3.12 |
| scikit-learn 1.8.0 ↔ numpy 2.x | ✓ | 1.8 requires numpy ≥1.24.1 |
| imbalanced-learn 0.14.1 ↔ sklearn 1.8.0 | ✓ | imblearn 0.14.1 requires sklearn ≥1.4.2, <2 |
| xgboost 3.2.0 ↔ Python 3.11 | ✓ | requires Python ≥3.10 |
| keras 3.14.0 ↔ tensorflow 2.21.0 | ✓ | Keras 3 officially supports TF ≥2.16.1 |
| tensorflow 2.21.0 ↔ Python 3.11 | ✓ | TF supports Python 3.10–3.13 |
| tensorflow 2.21.0 ↔ numpy 2.x | ✓ | Fixed around TF 2.16+ |
| fastapi 0.136.0 ↔ pydantic ≥2.9 | ✓ | FastAPI 0.100+ requires Pydantic 2.x |
| streamlit 1.56.0 ↔ pandas 2.x | ✓ | Streamlit does NOT yet officially test pandas 3.0 — another reason to pin `pandas==2.2.3` |
| nfstream 6.6.0 ↔ Python 3.11 | ✓ | Supports 3.9–3.14 |
| scapy 2.7.0 ↔ Python 3.11 | ✓ | Supports ≥3.7 |
| uvicorn[standard] 0.44.0 ↔ Windows | ✓ (degrades gracefully) | `uvloop` extra is skipped on Windows; no error, no performance cost at demo scale |

### `pip check` Expected Output

After a clean install, `pip check` should output: **`No broken requirements found.`**

If it reports a conflict, the most likely cause is:
- A transitive dep (e.g., `tensorflow`'s pin on `protobuf<5`) clashes with something pulled in by `streamlit` or `fastapi`. Mitigation: check `pip install --dry-run -r requirements.txt` output; if `protobuf` is the issue, pin `protobuf>=4.25,<5` explicitly.
- `numpy` resolution — if pandas 2.2.3 pulls numpy `<2.5` but TF 2.21 wants numpy `>=2.0`, both are compatible with numpy 2.2–2.4. Pinning `numpy>=2.2,<2.5` avoids the edge.

**Smoke test after install:**

```bash
python -c "
import numpy, pandas, sklearn, xgboost, imblearn, joblib, keras, tensorflow
import nfstream, scapy, fastapi, uvicorn, pydantic, streamlit, plotly
print('all imports OK')
print('numpy', numpy.__version__)
print('pandas', pandas.__version__)
print('sklearn', sklearn.__version__)
print('xgboost', xgboost.__version__)
print('keras', keras.__version__)
print('tensorflow', tensorflow.__version__)
"
```

This should be codified as `python run.py check` (optional subcommand) so re-verification is a one-liner for the evaluator on the lab PC.

### Windows-specific Install Notes for README

- **XGBoost 3.2.0 Windows wheel** — published to PyPI as `xgboost-3.2.0-py3-none-win_amd64.whl`; no need for MSVC Build Tools on Windows since XGBoost ships a pre-built wheel. If install fails, bug is likely elsewhere. [VERIFIED: pypi.org/pypi/xgboost/json]
- **TensorFlow 2.21.0 Windows wheel** — `tensorflow-2.21.0-cp311-cp311-win_amd64.whl` exists; install is ~500 MB disk, ~3 minutes wall time on typical lab PC hardware. Flag in README that first install is slow.
- **scapy on Windows** — for reading `.pcap` (Phase 3+) no extra dependencies. For live capture, Npcap is required; out of scope for this project per Pitfalls §4 of STACK.md.

**Assumption flags:**
- `[ASSUMED]` No yanked versions between 2026-04-18 and Phase 1 execution — verify with `pip install --dry-run` before committing requirements.txt.
- `[ASSUMED]` Student's Windows lab PC architecture is x86_64 — ARM64 Windows lab PCs would need different TF wheels; unlikely in a UD academic lab.

---

## 3. Cross-Platform `run.py` Runner Pattern

### Objective

Single-file Python script at repo root, no dependencies beyond stdlib, that exposes:
- `python run.py setup` — create venv (if missing), install deps, pip install -e .
- `python run.py download-data` — dispatch to `scripts/download_data.py`
- `python run.py train` — dispatch to `jupyter nbconvert --execute` on training notebooks (Phase 4)
- `python run.py test` — `pytest tests/ -v`
- `python run.py run` — launch FastAPI only (for backend dev)
- `python run.py demo` — launch BOTH uvicorn + streamlit with clean Ctrl+C shutdown (D-05)

### Recommended Implementation Pattern

```python
#!/usr/bin/env python
"""Cross-platform runner for the ids project.

Usage:
    python run.py setup
    python run.py download-data
    python run.py train
    python run.py test
    python run.py run
    python run.py demo
"""
from __future__ import annotations
import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
IS_WINDOWS = os.name == "nt"

# ---------- individual commands ----------

def cmd_setup(args):
    venv = ROOT / ".venv"
    if not venv.exists():
        subprocess.check_call([sys.executable, "-m", "venv", str(venv)])
    py = venv / ("Scripts" if IS_WINDOWS else "bin") / ("python.exe" if IS_WINDOWS else "python")
    subprocess.check_call([str(py), "-m", "pip", "install", "--upgrade", "pip"])
    subprocess.check_call([str(py), "-m", "pip", "install", "-r", "requirements.txt"])
    subprocess.check_call([str(py), "-m", "pip", "install", "-e", "."])
    print("Setup complete. Activate with:")
    print(r"  .venv\Scripts\activate" if IS_WINDOWS else "  source .venv/bin/activate")

def cmd_download_data(args):
    subprocess.check_call([sys.executable, "scripts/download_data.py"])

def cmd_train(args):
    # Phase 4 — runs the training notebooks.
    subprocess.check_call([
        sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook",
        "--execute", "--inplace", "notebooks/03_training.ipynb",
    ])

def cmd_test(args):
    subprocess.check_call([sys.executable, "-m", "pytest", "tests/", "-v"])

def cmd_run(args):
    # API only (no dashboard) — for backend dev.
    subprocess.check_call([
        sys.executable, "-m", "uvicorn", "ids.api.main:app",
        "--host", "127.0.0.1", "--port", "8000",
    ])

def cmd_demo(args):
    """Launch uvicorn + streamlit, shut both down cleanly on Ctrl+C."""
    # Cross-platform process-group handling for clean Ctrl+C.
    popen_kwargs = {}
    if IS_WINDOWS:
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    api = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "ids.api.main:app",
         "--host", "127.0.0.1", "--port", "8000"],
        **popen_kwargs,
    )
    time.sleep(2)  # let API bind before starting dashboard
    dash = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "dashboard/app.py",
         "--server.address=127.0.0.1", "--server.port=8501"],
        **popen_kwargs,
    )

    procs = [("streamlit", dash), ("uvicorn", api)]

    def _shutdown(signum, frame):
        print("\n[run.py] shutting down demo...")
        for name, p in procs:
            if p.poll() is None:
                try:
                    if IS_WINDOWS:
                        p.send_signal(signal.CTRL_BREAK_EVENT)
                    else:
                        p.terminate()
                except Exception as e:
                    print(f"[run.py] {name} signal failed: {e}")
        for name, p in procs:
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                print(f"[run.py] {name} did not exit, killing")
                p.kill()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    if not IS_WINDOWS:
        signal.signal(signal.SIGTERM, _shutdown)

    try:
        api.wait()   # block until API exits (e.g. user killed uvicorn)
    except KeyboardInterrupt:
        _shutdown(None, None)

# ---------- entrypoint ----------

def main(argv=None):
    parser = argparse.ArgumentParser(prog="run.py", description="ids project runner")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup",         help="Create venv and install dependencies")
    sub.add_parser("download-data", help="Download CICIDS2017 (LYCOS) and validate hash")
    sub.add_parser("train",         help="Execute training notebooks")
    sub.add_parser("test",          help="Run pytest")
    sub.add_parser("run",           help="Launch FastAPI only")
    sub.add_parser("demo",          help="Launch FastAPI + Streamlit")
    args = parser.parse_args(argv)
    {"setup": cmd_setup, "download-data": cmd_download_data, "train": cmd_train,
     "test": cmd_test, "run": cmd_run, "demo": cmd_demo}[args.command](args)

if __name__ == "__main__":
    main()
```

### Why This Shape

- **stdlib-only** — no click/typer per D-04 "venv + pip standard".
- **`creationflags=subprocess.CREATE_NEW_PROCESS_GROUP` on Windows** — required so that `signal.CTRL_BREAK_EVENT` can be sent to the child process group. Without it, Ctrl+C in the parent terminal propagates to children and you lose control of the shutdown order. [CITED: Python stdlib `subprocess` docs — `https://docs.python.org/3/library/subprocess.html#subprocess.CREATE_NEW_PROCESS_GROUP`]
- **`start_new_session=True` on POSIX** — creates a new session so SIGINT sent to the parent does not cascade; `p.terminate()` sends SIGTERM gracefully. [CITED: Python stdlib `subprocess.Popen` docs]
- **`signal.SIGINT` handler** — catches Ctrl+C in the parent Python process, then signals children explicitly. Simpler than trying to cascade signals via process group.
- **Timeout-then-kill fallback** — if uvicorn/streamlit ignore the graceful signal (rare but possible on Windows for streamlit), `p.wait(timeout=10)` then `p.kill()` guarantees the demo terminates. The evaluator will not end the sustentación with a zombie Python process eating port 8000.

### Known Edge Cases

1. **Streamlit on Windows ignoring CTRL_BREAK_EVENT** — rare but documented. Fallback to `p.kill()` after 10s timeout; accepted tradeoff. [CITED: Streamlit forum `discuss.streamlit.io/t/fastapi-and-streamlit-deploy-port-error/40980`]
2. **Port already in use** — if 8000 or 8501 is taken, uvicorn/streamlit exit immediately with error. `run.py demo` currently doesn't pre-check; planner can add a `socket.socket(...)` probe before spawning if needed.
3. **venv activation not persistent** — `run.py setup` creates the venv and installs, but the parent shell isn't "inside" the venv afterward. Print the activate command at the end (as shown) so the user can complete activation manually. This is by design; activating a venv from a child process does not affect the parent shell in any OS.
4. **`python run.py setup` from outside the venv** — uses `sys.executable` (the interpreter that launched `run.py`) to create the venv. This means the student must run `python run.py setup` with a Python 3.11 interpreter. Document this in README.

### Alternatives Rejected

| Alternative | Why Not |
|-------------|---------|
| Shell script (`run.sh` + `run.bat`) | Two files to maintain; Windows cmd ≠ PowerShell semantics; D-03 mandates ONE runner. |
| `tox` | Another dependency. D-04 says venv+pip only. |
| `just` / `task` | External binary; Windows lab PC may not have it. |
| Makefile via `make` from chocolatey | `make` isn't on lab Windows PCs by default (D-03 rationale). |

---

## 4. LYCOS-IDS2017 Download Source and Hash

### Canonical Source

**Primary:** https://lycos-ids.univ-lemans.fr/ — official Le Mans University project page.

**Source code:** https://github.com/17204612710214/lycos-ids2017 — GitHub mirror. Also `https://maupiti-git.univ-lemans.fr/lycos/lycos-ids2017.git` (institutional gitlab; may have availability issues outside France).

**Paper reference:** Lanvin et al., "Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes," CRiSIS 2022 — https://hal.science/hal-03775466/file/CRiSIS_2022_Maxime_Lanvin.pdf

[CITED: WebSearch 2026-04-18 — `lycos-ids.univ-lemans.fr`, `github.com/17204612710214/lycos-ids2017`, `hal.science/hal-03775466`]

### Hash Discovery

**Status:** [ASSUMED] — The official LYCOS-IDS2017 hosting page does **NOT** publish a canonical SHA256 checksum for the downloadable CSV archive as of 2026-04-18. This is common for academic datasets.

**Planner action required:** During Phase 1 execution, the developer must:
1. Download the archive from `https://lycos-ids.univ-lemans.fr/` — estimated size 1.5 GB compressed (derived from ~3M rows × 84 columns CSV data). [ASSUMED — exact size not on landing page]
2. Compute SHA256 locally: `python -c "import hashlib, sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" lycos-ids2017.zip`
3. Pin that hash in `scripts/download_data.py` and document in README.md alongside the URL + download date.
4. Commit the computed hash, not a placeholder, so subsequent downloads on the lab PC can be validated against it.

### Fallback: Original CICIDS2017 from UNB

If `lycos-ids.univ-lemans.fr` is down at Phase 1 execution time, the fallback is:
- **URL:** https://www.unb.ca/cic/datasets/ids-2017.html
- Requires filling out a usage agreement form; URL is provided after agreement.
- Accept the bug-ridden version (Engelen WTMC 2021 known-issues documented); note fallback in DOC-02 per D-15 "justifica elección".

### Download Script Skeleton (`scripts/download_data.py`)

```python
"""Download CICIDS2017 (LYCOS variant) and verify SHA256.

Usage: python scripts/download_data.py
Or:    python run.py download-data
"""
from __future__ import annotations
import hashlib
import sys
import urllib.request
from pathlib import Path

DEST = Path("data/raw/cicids2017")
URL = "https://lycos-ids.univ-lemans.fr/dataset/lycos-ids2017.zip"   # [ASSUMED: confirm exact path]
EXPECTED_SHA256 = ""   # PIN after first successful download

def main() -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    archive = DEST / "lycos-ids2017.zip"
    if not archive.exists():
        print(f"Downloading {URL} -> {archive} ...")
        urllib.request.urlretrieve(URL, archive)
    got = hashlib.sha256(archive.read_bytes()).hexdigest()
    if not EXPECTED_SHA256:
        print(f"[WARN] EXPECTED_SHA256 is empty — FIRST RUN. Computed: {got}")
        print("       Pin this value in scripts/download_data.py before committing.")
        return 0
    if got != EXPECTED_SHA256:
        print(f"[FAIL] SHA256 mismatch:\n  expected {EXPECTED_SHA256}\n  got      {got}")
        return 1
    print(f"[OK] SHA256 matches: {got}")
    # Unzip here if successful — left to planner to parameterize
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

### Git Policy

Per D-16:
- `data/raw/cicids2017/` → in `.gitignore`
- `data/raw/cicids2017/.gitkeep` → committed (preserves directory)
- `scripts/download_data.py` → committed with URL + hash (once pinned)

**Assumption flags:**
- `[ASSUMED]` LYCOS-IDS2017 exact archive URL path — the project page lists downloads but URLs must be verified during Phase 1 execution (pages evolve).
- `[ASSUMED]` Archive size ~1.5 GB compressed — no official figure; scraped from similar IDS dataset norms.
- `[ASSUMED]` No rate limiting on LYCOS downloads — if rate-limited, `urllib.request.urlretrieve` may fail silently or with HTTP 429; mitigation is a resumable downloader (`requests` with `stream=True`) but that's scope creep unless proven needed.

---

## 5. Risk Scorer — Decision Table, Implementation, Test Matrix

### Decision Table (from D-08 + D-09 + D-10)

Base severity by attack_type (D-08):

| Attack Type | Base Level |
|-------------|------------|
| `port_scan`, `brute_force`, `reconnaissance` | `bajo` |
| `dos`, `ddos`, `botnet`, `infiltration` | `medio` |
| `arp_spoofing`, `evil_twin`, `mitm` | `alto` |
| `deauth_80211`, `lateral_movement`, `exploit` | `crítico` |
| (unknown attack_type, label ≠ benign) | `bajo` (defensive default per D-11) |

Confidence modulation (D-09):

| Confidence range | Modulation |
|------------------|------------|
| `confidence < 0.5` | demote one level |
| `0.5 ≤ confidence < 0.9` | no change |
| `confidence ≥ 0.9` | promote one level |

Clamping (D-09): result ∈ {`bajo`, `medio`, `alto`, `crítico`} — cannot go below `bajo` or above `crítico`.

Benign handling (D-10): `label == "benign"` → return `None`.

### Full Decision Matrix (12 attack-type buckets × 3 confidence bands + 2 edge cases = 22 primary test cases)

| # | label | attack_type | confidence | Expected |
|---|-------|-------------|------------|----------|
| 1 | anomaly | port_scan | 0.4 | bajo (clamp — demote bajo = bajo) |
| 2 | anomaly | port_scan | 0.7 | bajo |
| 3 | anomaly | port_scan | 0.95 | medio (promote) |
| 4 | anomaly | brute_force | 0.4 | bajo (clamp) |
| 5 | anomaly | brute_force | 0.7 | bajo |
| 6 | anomaly | brute_force | 0.95 | medio |
| 7 | anomaly | dos | 0.4 | bajo (demote) |
| 8 | anomaly | dos | 0.7 | medio |
| 9 | anomaly | dos | 0.95 | alto (promote) |
| 10 | anomaly | ddos | 0.4 | bajo |
| 11 | anomaly | botnet | 0.7 | medio |
| 12 | anomaly | infiltration | 0.95 | alto |
| 13 | anomaly | arp_spoofing | 0.4 | medio (demote) |
| 14 | anomaly | evil_twin | 0.7 | alto |
| 15 | anomaly | mitm | 0.95 | crítico (promote) |
| 16 | anomaly | deauth_80211 | 0.4 | alto (demote) |
| 17 | anomaly | deauth_80211 | 0.7 | crítico |
| 18 | anomaly | deauth_80211 | 0.95 | crítico (clamp — promote crítico = crítico) |
| 19 | anomaly | lateral_movement | 0.95 | crítico (clamp) |
| 20 | anomaly | unknown_attack | 0.7 | bajo (defensive default) |
| 21 | benign | (any) | (any) | None |
| 22 | anomaly | port_scan | 0.5 | bajo (boundary — 0.5 is "middle band") |
| 23 | anomaly | port_scan | 0.9 | medio (boundary — 0.9 promotes) |
| 24 | anomaly | port_scan | 0.0 | bajo (clamp) |
| 25 | anomaly | port_scan | 1.0 | medio (promote) |

**Target:** ≥95% branch coverage via `pytest-cov` — achievable with the 25 cases above.

### Implementation Skeleton (`src/ids/risk/scorer.py`)

```python
"""Risk scorer — pure function mapping (label, confidence, attack_type) to severity.

D-06..D-11 in .planning/phases/01-.../01-CONTEXT.md
Decision table: docs/risk_matrix.md
"""
from __future__ import annotations
from typing import Literal, Optional

RiskLevel = Literal["bajo", "medio", "alto", "crítico"]

_LEVELS: tuple[RiskLevel, ...] = ("bajo", "medio", "alto", "crítico")

_BASE_BY_ATTACK: dict[str, RiskLevel] = {
    "port_scan": "bajo",
    "brute_force": "bajo",
    "reconnaissance": "bajo",
    "dos": "medio",
    "ddos": "medio",
    "botnet": "medio",
    "infiltration": "medio",
    "arp_spoofing": "alto",
    "evil_twin": "alto",
    "mitm": "alto",
    "deauth_80211": "crítico",
    "lateral_movement": "crítico",
    "exploit": "crítico",
}

_DEFAULT_UNKNOWN: RiskLevel = "bajo"  # defensive default per D-11

def score(
    label: str,
    confidence: float,
    attack_type: str,
) -> Optional[RiskLevel]:
    """Classify a flow into bajo/medio/alto/crítico, or None if benign.

    See docs/risk_matrix.md for the full decision table.
    """
    if label == "benign":
        return None
    base = _BASE_BY_ATTACK.get(attack_type, _DEFAULT_UNKNOWN)
    idx = _LEVELS.index(base)
    if confidence < 0.5:
        idx = max(0, idx - 1)
    elif confidence >= 0.9:
        idx = min(len(_LEVELS) - 1, idx + 1)
    # else 0.5 <= confidence < 0.9: unchanged
    return _LEVELS[idx]
```

### Test Skeleton (`tests/test_risk.py`)

```python
import pytest
from ids.risk.scorer import score

@pytest.mark.parametrize(
    "label,attack,conf,expected",
    [
        # Benign — always None
        ("benign", "anything",       0.5,  None),
        ("benign", "",               0.0,  None),
        ("benign", "port_scan",      0.95, None),
        # bajo-base attacks
        ("anomaly", "port_scan",     0.4,  "bajo"),   # demote+clamp
        ("anomaly", "port_scan",     0.7,  "bajo"),
        ("anomaly", "port_scan",     0.95, "medio"),  # promote
        ("anomaly", "brute_force",   0.4,  "bajo"),
        ("anomaly", "brute_force",   0.95, "medio"),
        ("anomaly", "reconnaissance",0.7,  "bajo"),
        # medio-base attacks
        ("anomaly", "dos",           0.4,  "bajo"),   # demote
        ("anomaly", "dos",           0.7,  "medio"),
        ("anomaly", "dos",           0.95, "alto"),   # promote
        ("anomaly", "ddos",          0.5,  "medio"),
        ("anomaly", "botnet",        0.89, "medio"),
        ("anomaly", "infiltration",  0.9,  "alto"),   # boundary promote
        # alto-base attacks
        ("anomaly", "arp_spoofing",  0.4,  "medio"),  # demote
        ("anomaly", "arp_spoofing",  0.7,  "alto"),
        ("anomaly", "evil_twin",     0.95, "crítico"),# promote
        ("anomaly", "mitm",          0.5,  "alto"),
        # crítico-base attacks
        ("anomaly", "deauth_80211",  0.4,  "alto"),   # demote
        ("anomaly", "deauth_80211",  0.7,  "crítico"),
        ("anomaly", "deauth_80211",  0.95, "crítico"),# promote+clamp
        ("anomaly", "lateral_movement", 0.95, "crítico"),
        ("anomaly", "exploit",       0.4,  "alto"),
        # Unknown attack_type — defensive default
        ("anomaly", "unknown_attack",0.7,  "bajo"),
        ("anomaly", "",              0.95, "medio"),  # unknown + promote
        # Boundary values
        ("anomaly", "port_scan",     0.5,  "bajo"),   # 0.5 == middle band
        ("anomaly", "port_scan",     0.9,  "medio"),  # 0.9 == promote threshold
        ("anomaly", "port_scan",     0.0,  "bajo"),   # 0.0 demote + clamp
        ("anomaly", "port_scan",     1.0,  "medio"),  # 1.0 promote
    ],
)
def test_score(label, attack, conf, expected):
    assert score(label, conf, attack) == expected
```

Run: `pytest tests/test_risk.py --cov=ids.risk --cov-branch --cov-fail-under=95`

### `docs/risk_matrix.md` — Documentation Template

Structure the document as:
1. **Introducción** — por qué un scorer es necesario, referencia al paper §VI-F.
2. **Tabla de severidad base** — reproduce `_BASE_BY_ATTACK` dict as a markdown table.
3. **Modulación por confianza** — the three-band rule with examples.
4. **Clamping** — explanation with a worked example (port_scan + 0.2 → bajo, not below).
5. **Caso benigno** — D-10 rationale.
6. **Tipo de ataque desconocido** — D-11 defensive default.
7. **Tabla completa de decisión** — the 25-row matrix above (copied verbatim from this research).
8. **Cómo re-entrenar la policy** — note that changing the matrix requires updating both `scorer.py` and `test_risk.py` in the same commit, plus this document.

[CITED: `.planning/research/PITFALLS.md` §15 — "risk-level classifier (bajo/medio/alto/crítico) is ad-hoc and undocumented" — this RESEARCH prevents that pitfall by specifying the matrix + tests + docs together]

---

## 6. Aircrack-ng Deauth 802.11 Capture Procedure

### Prerequisite: NIC Selection — Chipset Correction

**CONTEXT.md D-18 references "Alfa AWUS036ACM (chipset rtl8812au)". This is incorrect.**

[VERIFIED: WebSearch 2026-04-18 — morrownr/7612u, ALFA product docs, aircrack-ng/rtl8812au]

| Adapter | Actual Chipset | In-kernel since | Driver needed on Kali |
|---------|---------------|-----------------|----------------------|
| Alfa **AWUS036ACM** | **MediaTek MT7612U** (`mt76x2u`) | Linux 4.19 (Oct 2018) | No — plug and play |
| Alfa **AWUS036ACH** | **Realtek RTL8812AU** | Kernel 6.14 (Kali 2026.1) | Was DKMS (`aircrack-ng/rtl8812au`); now in-kernel |

Both support monitor mode on Kali 2026.x. Recommendation **stands**: AWUS036ACM is still the better choice for this project because:
1. Monitor mode + frame injection have been stable in-kernel since 2018 — less driver risk at capture time.
2. MT76 mainline support is actively maintained; rtl8812au was out-of-tree for years and the community driver fragmented across forks.
3. MT7612U driver does not conflict with the kernel's built-in WiFi — rtl8812au had a history of clashing with the `rtw88` auto-loaded driver.

**Action for planner:** correct CONTEXT.md D-18 in the PLAN's "refinements" section: AWUS036ACM → MT7612U, not rtl8812au. OR: if the lab UD already has an AWUS036ACH (rtl8812au), document that the student will use kernel 6.14+ (Kali 2026.1+) where the driver is also in-kernel.

### Capture Procedure (from Kali Live USB)

**Step 1 — Identify the NIC and put it in monitor mode:**

```bash
# List wireless interfaces
iw dev

# Kill processes that could interfere (NetworkManager)
sudo airmon-ng check kill

# Enable monitor mode on wlan0 (substitute actual interface name)
sudo airmon-ng start wlan0

# Verify: new interface wlan0mon should appear
iw dev
```

[CITED: aircrack-ng docs — `https://www.aircrack-ng.org/doku.php?id=airmon-ng`]

**Step 2 — Scan for the target AP and record BSSID + channel:**

```bash
# Broad scan — list all visible APs
sudo airodump-ng wlan0mon
# ...identify target AP by ESSID (e.g. "Lab-UD-Redes") — record its BSSID (XX:XX:XX:XX:XX:XX) and CH (channel)
# Ctrl+C to stop
```

**Step 3 — Lock onto the target channel and begin capture:**

```bash
# Fix channel, filter to target BSSID, write pcap.
# Channel 6 and BSSID 00:11:22:33:44:55 are placeholders.
sudo airodump-ng -c 6 --bssid 00:11:22:33:44:55 -w deauth_80211 wlan0mon
# Output: deauth_80211-01.cap (pcap format)
# Leave running; it also writes .csv, .kismet.csv, .kismet.netxml
```

[CITED: aircrack-ng docs — `https://www.aircrack-ng.org/doku.php?id=airodump-ng`]

**Step 4 — In a second terminal, inject deauth frames:**

```bash
# Send 10 deauth frames to broadcast (-c FF:FF:FF:FF:FF:FF = all clients)
sudo aireplay-ng --deauth 10 -a 00:11:22:33:44:55 wlan0mon
# For a specific victim: add -c <victim_MAC>
```

**Step 5 — Stop capture, rename, verify:**

```bash
# In terminal 1: Ctrl+C to stop airodump
# The capture is deauth_80211-01.cap

# Rename to the project convention (D-13)
mv deauth_80211-01.cap deauth_80211.pcap

# Verify with tcpdump that deauth frames are present
tcpdump -r deauth_80211.pcap -c 20 | grep -i deauth
# Or: open in Wireshark and filter: wlan.fc.type_subtype == 0x000c
```

**Step 6 — Stop monitor mode:**

```bash
sudo airmon-ng stop wlan0mon
sudo systemctl restart NetworkManager   # restore normal WiFi
```

### Metadata to Record in `docs/capture_procedure.md` (DATA-03)

The planner MUST ensure this document captures at minimum (for each pcap):

| Field | Example Value |
|-------|--------------|
| Filename | `deauth_80211.pcap` |
| Capture date + time | 2026-04-22 14:30 UTC-5 |
| Duration | 5 minutes |
| NIC model | Alfa AWUS036ACM |
| NIC chipset | MediaTek MT7612U |
| Driver + version | mt76x2u (in-kernel, Kali 2026.1, kernel 6.14) |
| OS / tool | Kali Live USB 2026.1 + aircrack-ng 1.7 |
| AP model | Cisco Catalyst 2960-CX (lab UD) — confirm actual model |
| AP ESSID | `Lab-UD-Redes` |
| BSSID | `XX:XX:XX:XX:XX:XX` (record actual) |
| Channel | 6 |
| 802.11 band | 2.4 GHz |
| Victim client MAC | `YY:YY:YY:YY:YY:YY` (or broadcast) |
| Victim device | Laptop Windows 11 del lab |
| Attack command | `sudo aireplay-ng --deauth 10 -a <BSSID> wlan0mon` |
| Deauth frames injected | 10 |
| Capture filter used | `-c 6 --bssid <BSSID>` |
| Legal / ethical note | "Captura realizada en red de laboratorio controlada, sin afectar tráfico externo. Equipo y ESSID propiedad de Universidad Distrital, Facultad de Ingeniería." |

### Benign WLAN Capture Procedure (same AP, same duration, NO attack)

**Rationale:** D-13 requires `benign_wlan.pcap` as a reference class. Capture it on the same AP, same channel, same duration as the deauth capture, with the victim client performing normal activity (web browsing, ping, small file transfer).

**Recommended activity protocol (5 minutes):**
1. Min 0:00 — open Firefox, load `https://udistrital.edu.co` (30s)
2. Min 0:30 — `ping 8.8.8.8 -c 60` (60s)
3. Min 1:30 — browse 3-4 pages on udistrital.edu.co, scroll
4. Min 3:00 — download a small PDF (~1-2 MB) from the university site
5. Min 4:00 — idle (client stays associated, periodic beacons only)

**Capture command** (same as deauth, just omit the aireplay step):

```bash
sudo airodump-ng -c 6 --bssid 00:11:22:33:44:55 -w benign_wlan wlan0mon
# Leave running for 5 minutes. Ctrl+C.
mv benign_wlan-01.cap benign_wlan.pcap
```

### Windows Fallback (If Kali Live USB Is Not Available)

Per D-19, Kali Live USB is the recommended path. Windows alternatives exist but are **not recommended** because:
- Npcap on Windows **does** support monitor mode for MT7612U, but 802.11 frame capture on Windows is unreliable and driver-dependent. [CITED: aircrack-ng docs — Windows is listed as "possible but not recommended"]
- The lab UD PC likely does not have Npcap installed and the student may not have admin rights.

If Windows is the only option: install Wireshark + Npcap (with "capture in monitor mode" option during install), run Wireshark as administrator, select the interface, enable monitor mode via the Capture Options dialog. This path is documented in `docs/capture_procedure.md` as a fallback only.

**Assumption flags:**
- `[ASSUMED]` Lab UD has a Cisco Catalyst 2960-CX — REQUIREMENTS.md says "Cisco 2900 y Catalyst 2960" but exact model should be confirmed on first lab visit.
- `[ASSUMED]` Student has a bootable USB stick ≥4 GB for Kali Live — standard issue; if not, advisor escalation.
- `[ASSUMED]` The lab's WPA2/WPA3 setup allows capturing deauth frames — WPA3-SAE defeats some deauth attacks by design (802.11w Management Frame Protection). If the lab AP has MFP enabled, deauth injection may be ineffective and the capture will contain no deauth artifacts. Verify during first capture attempt; if MFP is on, negotiate with advisor to disable on the test AP or use a different AP.

---

## 7. Benign WLAN Capture — Covered in §6 Step 6

*(See §6 "Benign WLAN Capture Procedure" — merged with deauth procedure to keep the `docs/capture_procedure.md` structure unified.)*

---

## 8. Windows-Compatible `.gitignore`

### Recommended `.gitignore` (Windows + macOS + Linux safe)

```gitignore
# Python / build artifacts
__pycache__/
*.py[cod]
*$py.class
*.egg-info/
.eggs/
build/
dist/
.installed.cfg
*.egg
MANIFEST

# Virtual environments
.venv/
venv/
env/
ENV/

# IDE / editor
.idea/
.vscode/
*.swp
*.swo
.DS_Store
Thumbs.db

# Jupyter
.ipynb_checkpoints/
*.ipynb_checkpoints

# Testing / coverage
.pytest_cache/
.coverage
.coverage.*
htmlcov/
.tox/
.cache/

# Dataset — per D-16: CICIDS2017 NOT committed
data/raw/cicids2017/
data/interim/
data/processed/

# Models — per Phase 8 D-QA-03: winner.pkl WILL be committed as exception
data/models/
!data/models/.gitkeep
!data/models/winner.pkl
# Keras save format exception (future — Phase 8)
!data/models/winner.keras

# SQLite runtime DB (Phase 6)
data/ids.db
data/ids.db-journal
data/ids.db-wal
data/ids.db-shm

# Uploads (FastAPI temp files — Phase 6)
data/uploads/

# OS-specific
.AppleDouble
.LSOverride
desktop.ini

# Secrets
.env
.env.local
```

### Key Notes for the Planner

1. **No leading `/` on patterns that should match everywhere** — `.venv/` matches any directory named `.venv` at any depth. `/.venv/` would match only at repo root. Since lab PC installs at root, either works, but the no-leading-slash version is more forgiving across contributor environments.
2. **Negative patterns for winner.pkl** — the default `data/models/` is ignored, but `!data/models/winner.pkl` un-ignores the single file. This is a Phase 8 concern (QA-03 requires committing winner.pkl); Phase 1 can include the exception pre-emptively so Phase 8 doesn't need to touch `.gitignore`.
3. **`data/raw/captures/*.pcap` is NOT listed** — the captures DO get committed per D-13. If this changes later, add `data/raw/captures/` and `!data/raw/captures/*.pcap` explicitly. Current design: implicit allow.
4. **`.env` and `.env.local`** — not in scope for Phase 1 (no secrets), but future-proofing.
5. **Windows-specific** — `Thumbs.db` (explorer thumbnail cache), `desktop.ini`. macOS adds `.DS_Store`, `.AppleDouble`.
6. **SQLite journal/WAL files** — Phase 6 concern; included so a mid-project `.gitignore` update isn't needed.

### Verification Step for Planner

After creating `.gitignore`:
```bash
# Confirm no sensitive paths are tracked
git status --ignored
# Dry-run what would be committed
git add -n .
```

[CITED: GitHub's official Python .gitignore template — https://github.com/github/gitignore/blob/main/Python.gitignore — template above is adapted from it]

---

## 9. README.md (DOC-01) — Structure and Content

### Required (from DOC-01)

- Language: **Spanish** (CLAUDE.md directive).
- Max **3 commands** for install + run (DOC-01).
- Must work on **Windows lab PC** (SETUP-01).

### Recommended Structure

```markdown
# ProyectoRedes — Sistema inteligente de detección de amenazas en LAN/WLAN

[Metadata block: author, course, semester, paper reference, license]

## Descripción
[2 paragraphs: what the project does, why it exists — cite paper IEEE]

## Requisitos del sistema
- Python 3.11.x (probado con 3.11.9)
- Windows 10/11 (entorno del laboratorio UD) — macOS/Linux también soportados
- 8 GB RAM mínimo para entrenamiento (4 GB para demo)
- ~2 GB espacio en disco

## Instalación (3 comandos)

```powershell
# 1. Crear entorno y instalar dependencias
python run.py setup

# 2. (Opcional) Descargar CICIDS2017 LYCOS y validar hash
python run.py download-data

# 3. Lanzar demo (FastAPI + Streamlit)
python run.py demo
```

Al finalizar, abrir:
- Dashboard: http://127.0.0.1:8501
- API docs (Swagger): http://127.0.0.1:8000/docs

## Estructura del repositorio
[Brief tree — point at docs/architecture.md for full detail, Phase 5]

## Documentación
- `docs/risk_matrix.md` — tabla de decisión del clasificador de riesgo
- `docs/capture_procedure.md` — procedimiento reproducible de captura WLAN
- `docs/architecture.md` — arquitectura del sistema (creado en Phase 5)
- `docs/model_metrics.md` — métricas del modelo ganador (creado en Phase 5)
- `docs/limitaciones.md` — brechas paper-vs-código (creado en Phase 5, DOC-02)

## Tests
`python run.py test`

## Citación del paper
[Paper IEEE — 20202020028_EntregaNo3 (1).pdf, raíz del repo]

## Troubleshooting Windows
- Si `pip install -e .` falla: `set SETUPTOOLS_ENABLE_FEATURES=legacy-editable` y reintentar
- Si puerto 8000/8501 ocupado: `netstat -ano | findstr :8000`
- Si firewall bloquea: las URLs usan 127.0.0.1 (loopback), no debería pedir permiso

## Licencia
[MIT o Academic Use Only — D-21 planner's call]
```

### Key Notes

1. **The "3 commands" constraint is abstracted via `run.py`.** `run.py setup` internally does `venv create + pip install -r requirements.txt + pip install -e .` — three operations, one command. This is the whole point of D-03.
2. **Include `run.py download-data`** even though CICIDS2017 is used in Phase 2+ — having the command visible in the README now means the evaluator can run it without going back to a plan doc.
3. **Troubleshooting section** — addresses the two most common Phase 1 Windows failures: legacy-editable mode + firewall/port conflicts. PITFALLS.md §12 + setuptools §3767.
4. **Link to paper** — CLAUDE.md directive: do not modify, but reference from README.

**Assumption flags:**
- `[ASSUMED]` Student's email, student ID, course term dates — planner must confirm with student before committing.

---

## Runtime State Inventory

*(This is a greenfield scaffolding phase — minimal runtime state, but a few items exist.)*

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None (no existing database, no existing captures). `data/` directory does not yet exist in repo. | None — Phase 1 creates `data/` + `data/.gitkeep` |
| Live service config | None (no running services). | None |
| OS-registered state | None (no Task Scheduler, no systemd, no pm2 entries). | None |
| Secrets / env vars | None currently. `.env.example` is a Phase 6 concern but `.env` pattern can be added to `.gitignore` pre-emptively (done in §8). | None for Phase 1 |
| Build artifacts | None. A future `src/ids.egg-info/` will be created by `pip install -e .` — gitignored per §8. | None for Phase 1 — just ensure `.gitignore` covers `*.egg-info/` (it does) |

**Nothing found in category:** Explicitly verified — this is a greenfield phase. Research above is mostly prescriptive, not remediative.

---

## Common Pitfalls (Phase 1-specific)

### Pitfall 1: `pip install -e .` silently succeeds but `import ids` fails

**What goes wrong:** On certain setuptools versions + src-layout, `pip install -e .` reports success but `python -c "import ids"` raises `ModuleNotFoundError`. Common on older setuptools that treat `src/` as a namespace without explicit config.
**Root cause:** Missing `[tool.setuptools.packages.find] where = ["src"]` in `pyproject.toml`.
**Prevention:** Use the exact pyproject.toml template in §1 (always include `where = ["src"]` even though "it's the default for src-layout" in theory).
**Warning signs:** `pip install -e .` output mentions "empty" or "no packages found"; running `python -c "import ids"` immediately after install fails.

### Pitfall 2: `requirements.txt` not finding a `pandas==2.2.3` Windows wheel

**What goes wrong:** pandas 2.2.3 Python 3.11 Windows wheel exists on PyPI. If student's pip is too old (pre-21.0) it might fall back to sdist + build-from-source, which needs MSVC.
**Prevention:** `run.py setup` upgrades pip first (`pip install --upgrade pip`). Already in the skeleton above.
**Warning signs:** `Building wheels for collected packages: pandas` appears during install — means it's NOT using the pre-built wheel.

### Pitfall 3: Risk scorer tests pass locally but break in CI/other venvs

**What goes wrong:** Dictionary key ordering changed (Python 3.7+ guarantees order, but test assertions that depend on order can still drift). Less likely for this scorer (single-value return, not dict), but worth checking for `_BASE_BY_ATTACK` dict iteration if future code iterates it.
**Prevention:** Use `@pytest.mark.parametrize` with explicit test cases (done in §5). Do NOT generate test cases by iterating dicts — iteration order is deterministic but opaque.

### Pitfall 4: Risk scorer drifts from `docs/risk_matrix.md`

**What goes wrong:** Someone edits `scorer.py` without updating the markdown, or vice versa. The markdown becomes "evidence of intent" that differs from "code."
**Prevention:** Add a test case that parses `docs/risk_matrix.md`'s decision table and compares against `scorer.score()` output. If the markdown has a formal structure (markdown table), a ~30-line parser test makes the docs authoritative.
**Alternative:** At minimum, put a `[CITED: docs/risk_matrix.md]` comment at the top of `scorer.py` + a code-review rule that any change touches both files.

### Pitfall 5: LYCOS-IDS2017 download URL changes between planning and execution

**What goes wrong:** Le Mans university restructures the project page; the direct archive URL in `scripts/download_data.py` 404s.
**Prevention:** Test the URL during Phase 1 execution (not just planning). Plan includes a "verify URL works" step before pinning. If the URL has changed, document the new URL + new hash in the same commit that updates the script.
**Fallback:** Switch to original CICIDS2017 from UNB with a documented-in-DOC-02 note about why.

### Pitfall 6: Capture procedure docs miss critical metadata

**What goes wrong:** `docs/capture_procedure.md` exists but has gaps — no AP ESSID, no BSSID, no driver version. Result: non-reproducible; evaluator questions capture validity.
**Prevention:** §6 metadata table above is the checklist — every field must be filled before the pcap is committed. Consider a `scripts/validate_capture_docs.py` test that fails if the markdown has `[TODO]` or empty fields.

### Pitfall 7: Windows `.venv\Scripts\activate` quoting issues in README

**What goes wrong:** Student on macOS writes `.venv/bin/activate` in README; Windows evaluator copies it and gets "command not found." Or vice versa (backslashes in instructions on macOS).
**Prevention:** README shows BOTH (OS-conditional), or abstracts activation behind `run.py setup`'s final print statement (which already prints the correct command for the host OS — see §3 `cmd_setup`).

### Pitfall 8: `pip install -e .` on a venv with pandas 3.x already installed

**What goes wrong:** Student activates a pre-existing venv that has `pandas 3.0.2` (system default); `pip install -r requirements.txt` downgrades to 2.2.3 but conflicts linger.
**Prevention:** `run.py setup` creates a fresh venv; the README recommends always using `.venv` (not the global Python). If the venv exists, recommend `rm -rf .venv` + `python run.py setup` as the "reset" path.

---

## Code Examples (for the planner's task actions)

### Example 1: Create venv, install all deps, verify imports

```bash
# macOS/Linux
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
pip check
python -c "import ids; import pandas; import sklearn; import xgboost; import fastapi; import streamlit; import nfstream; import scapy; import keras; print('all imports OK, ids version:', ids.__version__)"
```

```powershell
# Windows
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
pip check
python -c "import ids; print('ids', ids.__version__)"
```

### Example 2: Run risk scorer tests with branch coverage

```bash
pytest tests/test_risk.py -v --cov=ids.risk --cov-branch --cov-report=term-missing --cov-fail-under=95
```

Expected output:
```
tests/test_risk.py::test_score[...] PASSED  (×25+)
---- coverage: platform ..., python 3.11.9 -----
Name                      Stmts   Miss Branch BrPart  Cover
ids/risk/scorer.py           15      0      8      0   100%
Required test coverage of 95% reached. Total coverage: 100.00%
```

### Example 3: Download dataset + validate hash

```bash
python run.py download-data
# Or directly:
python scripts/download_data.py
# First run prints: [WARN] EXPECTED_SHA256 is empty — pin this value: <hash>
# Developer edits the script with the hash, commits. Subsequent runs:
# [OK] SHA256 matches: <hash>
```

### Example 4: Capture deauth — single session from Kali Live USB

```bash
# All as root on Kali
airmon-ng check kill
airmon-ng start wlan0
iw dev                                               # confirm wlan0mon exists
airodump-ng wlan0mon                                 # identify target AP; Ctrl+C
airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF -w deauth_80211 wlan0mon &
sleep 30
aireplay-ng --deauth 10 -a AA:BB:CC:DD:EE:FF wlan0mon
sleep 30
kill %1
mv deauth_80211-01.cap deauth_80211.pcap
tcpdump -r deauth_80211.pcap -c 5 | grep -i deauth   # sanity-check
```

### Example 5: `run.py demo` — end-to-end

```bash
python run.py demo
# [run.py] Setting up demo processes...
# INFO:     Uvicorn running on http://127.0.0.1:8000
# You can now view your Streamlit app in your browser at http://127.0.0.1:8501
# [Ctrl+C]
# [run.py] shutting down demo...
# [run.py] streamlit exited cleanly
# [run.py] uvicorn exited cleanly
```

---

## State of the Art (Phase 1 relevant)

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `setup.py` + `setup.cfg` | `pyproject.toml` only (PEP 621) | PEP 621 accepted 2020; widespread adoption 2023-2024 | Phase 1 uses PEP 621. No `setup.py`. |
| `pip install -e .` requires `setup.py` | `pip install -e .` from pure `pyproject.toml` | PEP 660 (2021) + pip ≥21.3 | Works on Python 3.11.9's bundled pip ≥23.2 |
| Makefile for cross-platform runner | `run.py` using stdlib argparse + subprocess | Windows-first projects since ~2022 | D-03 locks in `run.py`-only |
| CICIDS2017 CSVs from UNB unchanged | LYCOS-IDS2017 (Lanvin 2022) with 21 bug fixes | Lanvin et al. 2022 | D-15 adopts LYCOS |
| rtl8812au out-of-tree DKMS for WLAN monitor | MT7612U in-kernel + rtl8812au in-kernel (6.14+) | Kernel 4.19 (2018), 6.14 (Feb 2026) | AWUS036ACM preferred (older in-kernel support) |
| pytest 9 not yet standard | pytest 8.3.x | pytest 9 released 2026 but ecosystem lagging | CLAUDE.md pins 8.x |

**Deprecated / outdated:**
- **Raw `pickle.dump` for sklearn models** — joblib is the recommended replacement.
- **`.h5` format for Keras** — deprecated in favor of `.keras` (Keras 3).
- **PyShark** — last release 2023 (v0.6); stale but not archived. Not used in this project.
- **CICFlowMeter Java** — not allowed (breaks `pip install` constraint per CLAUDE.md).

---

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Student's email is `jalvarezl@udistrital.edu.co` (placeholder) | §1 pyproject.toml | Low — metadata only, easy to correct |
| A2 | MIT license is appropriate; "Academic Use Only" is not SPDX-canonical | §1 pyproject.toml | Low — advisor may prefer different license |
| A3 | No PyPI version yanks between 2026-04-18 and Phase 1 execution | §2 requirements.txt | Medium — easy to detect via `pip install --dry-run` |
| A4 | Student's Windows lab PC is x86_64 (not ARM64) | §2 | Low — almost certainly true in a UD academic lab |
| A5 | LYCOS-IDS2017 archive URL resolves at execution time and remains ~1.5 GB | §4 | Medium — if URL is dead, fallback to UNB original (documented) |
| A6 | LYCOS-IDS2017 project does not publish a canonical SHA256 checksum | §4 | Low — worst case, developer computes and pins their own on first download |
| A7 | Lab UD has access to a monitor-mode-capable NIC (AWUS036ACM recommended, anything with `mac80211` monitor is fine) | §6 | **HIGH** — if no NIC available, Phase 1 capture gate fails; escalate to advisor in Week 1 |
| A8 | Lab UD AP does not have 802.11w Management Frame Protection enabled, so deauth injection is effective | §6 | **HIGH** — if MFP is on, deauth capture will have zero attack frames; either negotiate disabling MFP on test AP or use a non-MFP AP |
| A9 | Cisco Catalyst exact model in lab is 2960-CX | §6 capture metadata | Low — metadata field; correct on first lab visit |
| A10 | Student has a ≥4 GB USB stick for Kali Live | §6 | Low — standard issue; if not, minor purchase |
| A11 | Airtable labeling format (1 pcap = 1 class per D-13) aligns with Phase 3's feature extraction pipeline expectations | §6 | Low — Phase 3 will handle labeling from filename if D-13 is followed |
| A12 | Streamlit on Windows responds to `CTRL_BREAK_EVENT` reliably | §3 run.py | Low — fallback to `p.kill()` after 10s timeout covers the edge case |
| A13 | The `data/models/winner.pkl` exception in `.gitignore` is correct per Phase 8 D-QA-03 | §8 | Low — can be adjusted in Phase 8; pre-emptive here |

**If this table is empty:** N/A — this research has 13 assumptions. A7 and A8 are HIGH risk and need explicit user confirmation in the Phase 1 plan kickoff (likely as a "advisor escalation" step in the WLAN capture plan file).

---

## Open Questions (RESOLVED)

1. **LYCOS-IDS2017 canonical archive URL and SHA256**
   - What we know: Project is at `https://lycos-ids.univ-lemans.fr/`; GitHub mirror at `github.com/17204612710214/lycos-ids2017`.
   - What's unclear: Exact archive download URL and whether the page publishes a checksum.
   - Recommendation: First-run developer downloads, computes SHA256 locally, pins it in the script. Document the date of download in README.
   - **RESOLVED:** PLAN-03 uses `URL = "https://lycos-ids.univ-lemans.fr/dataset/lycos-ids2017.zip"` with `EXPECTED_SHA256 = ""` (compute-on-first-download policy per D-16; verifier warns rather than fails on empty hash).

2. **NIC availability in lab UD**
   - What we know: D-18 recommends AWUS036ACM; D-19 assumes a Kali Live USB workflow.
   - What's unclear: Does the lab already have an AWUS036ACM or equivalent? Does the student own one? Is there a budget?
   - Recommendation: Phase 1 plan includes an "advisor escalation" step in Week 1 to confirm NIC access. If blocked, fall back to AWID dataset per D-deferred.
   - **RESOLVED:** PLAN-04 Task 2 is `checkpoint:human-action` gated on NIC; escalation to docente Octavio Salcedo documented in `docs/capture_procedure.md §7`.

3. **802.11w MFP on lab AP**
   - What we know: Deauth injection on MFP-enabled APs is ineffective.
   - What's unclear: MFP status of the lab Catalyst 2960.
   - Recommendation: First capture attempt must verify that deauth frames appear in the pcap. If not, escalate to advisor for AP reconfiguration.
   - **RESOLVED:** PLAN-04 capture_procedure.md §1.3 flags MFP as a blocking gate; verifier script reports MFP status on first capture attempt.

4. **License choice — MIT vs Academic Use Only**
   - What we know: D-21 says "MIT o Academic Use Only — Claude can decide".
   - What's unclear: Does the university have a standard license for student academic work?
   - Recommendation: MIT is the safer technical default (SPDX-canonical, tooling-friendly). Flag in the plan for user/advisor confirmation.
   - **RESOLVED:** PLAN-01 pyproject.toml chose MIT per D-21.

5. **Capture duration per pcap**
   - What we know: "~5 minutes" proposed in §6 (my recommendation).
   - What's unclear: Does the paper or advisor specify a duration? Longer captures = more statistical significance, more disk space.
   - Recommendation: Plan suggests 5 min as a starting point; adjust based on first-capture file-size experience.
   - **RESOLVED:** PLAN-04 capture_procedure.md §4 sets 5 minutes per pcap as the baseline.

---

## Environment Availability

| Dependency | Required By | Available (macOS dev) | Available (Windows lab — assumed) | Version | Fallback |
|------------|-------------|----------------------|-----------------------------------|---------|----------|
| Python 3.11.x | All of Phase 1 | ✗ (macOS has 3.14.3 default) | ? | need to install | `pyenv install 3.11.9` or download from python.org |
| git | All | ✓ | ✓ (assumed — any dev lab has it) | 2.52.0 / ≥2.30 | N/A |
| pip | After python | ✓ | ✓ | 26.0 / ≥23.2 | `python -m ensurepip` |
| venv | After python | ✓ (stdlib) | ✓ (stdlib) | n/a | N/A |
| USB WiFi adapter with monitor mode | §6 WLAN capture | ✗ (dev has built-in WiFi — no monitor) | ? (lab UD) | AWUS036ACM recommended | Borrow from lab / purchase ~$40 USD |
| Kali Live USB | §6 WLAN capture | ✗ | ? | Kali 2026.1+ | Any modern Linux live USB with aircrack-ng |
| aircrack-ng suite | §6 WLAN capture | ✗ (not on macOS default) | ? (via Kali USB) | 1.7+ | tcpdump + manual frame injection (much harder) |
| Internet access for LYCOS download | §4 dataset download | ✓ | ✓ (assumed — lab has internet) | — | Offline copy from advisor |
| Disk space ~3 GB free | §4 + §6 | ✓ | ✓ (assumed) | — | Reduce subsample further |

**Missing dependencies with no fallback on the current (macOS) dev environment:**
- Python 3.11.x — must install via `pyenv install 3.11.9` or python.org before Phase 1 begins. (Dev's default Python 3.14 would violate D-20 + CLAUDE.md.)
- Monitor-mode WiFi adapter + Kali Live USB — these are only needed at WLAN capture time, which the plan can schedule to happen on the Windows lab PC, not the macOS dev machine. The dev machine does not need them.

**Missing dependencies with fallback:**
- None critical — Python 3.11 install is a precondition that `run.py setup` cannot handle (chicken/egg); document prominently in README.

**Unknown on the Windows lab PC:**
- Python 3.11.x presence
- Git installation and configuration
- Internet access policy (proxies? auth?)
- USB boot permissions for Kali Live

Plan must include a "Windows lab PC probe" step that verifies these in person on first lab visit.

---

## Sources

### Primary (HIGH confidence — verified 2026-04-18)

**Project canonical docs (read in full):**
- `.planning/research/STACK.md` — pinned versions + compatibility matrix
- `.planning/research/ARCHITECTURE.md` — `src/ids/` layout, 6 modules, inference façade
- `.planning/research/PITFALLS.md` §15 (risk scorer ad-hoc), §18 (Streamlit upload), §10 (pickle version mismatch), §12 (Windows firewall)
- `.planning/research/SUMMARY.md` §Implications for Roadmap §Phase 1
- `.planning/REQUIREMENTS.md` — SETUP-01..05, DATA-02/03, RISK-01..03, DOC-01
- `.planning/phases/01-.../01-CONTEXT.md` — D-01..D-21
- `CLAUDE.md` — stack pins, Spanish docs, Windows-first execution

**Official documentation:**
- setuptools `pyproject.toml` config — https://setuptools.pypa.io/en/latest/userguide/pyproject_config.html
- setuptools package discovery (src layout) — https://setuptools.pypa.io/en/latest/userguide/package_discovery.html
- setuptools editable installs (PEP 660) — https://setuptools.pypa.io/en/latest/userguide/development_mode.html
- Python Packaging User Guide — https://packaging.python.org/en/latest/guides/writing-pyproject-toml/
- PEP 660 — https://peps.python.org/pep-0660/
- PEP 621 — https://peps.python.org/pep-0621/
- Python `subprocess` stdlib — https://docs.python.org/3/library/subprocess.html
- Python `signal` stdlib — https://docs.python.org/3/library/signal.html
- aircrack-ng `airmon-ng` — https://www.aircrack-ng.org/doku.php?id=airmon-ng
- aircrack-ng `airodump-ng` — https://www.aircrack-ng.org/doku.php?id=airodump-ng
- aircrack-ng `aireplay-ng` / deauth — https://www.aircrack-ng.org/doku.php?id=deauthentication
- MT7612U driver (morrownr) — https://github.com/morrownr/7612u
- Alfa AWUS036ACM product info — https://yupitek.com/en/products/alfa/awus036acm/
- LYCOS-IDS2017 project — https://lycos-ids.univ-lemans.fr/
- LYCOS-IDS2017 source — https://github.com/17204612710214/lycos-ids2017
- Lanvin CRiSIS 2022 paper — https://hal.science/hal-03775466/file/CRiSIS_2022_Maxime_Lanvin.pdf
- GitHub Python `.gitignore` template — https://github.com/github/gitignore/blob/main/Python.gitignore

### Secondary (MEDIUM confidence — verified against primary)

- setuptools GitHub discussions #3872, #3346, #3767 — editable install + src-layout edge cases
- pypa/setuptools issue #3226 — pyproject.toml-only editable
- Stefan Scherfke blog — "Handling sub-process hierarchies on Linux, OS X and Windows" (2013, but the signal/process-group pattern is stable)
- GeeksforGeeks — airodump-ng + aireplay-ng tutorial
- Simon Willison's TIL — "Python packages with pyproject.toml and nothing else"

### Tertiary (LOW confidence — flagged for validation at execution time)

- Exact LYCOS-IDS2017 archive download URL (page structure may change)
- AWUS036ACM availability in UD lab UD
- Lab AP WPA configuration and MFP status

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — verified against STACK.md + CLAUDE.md; versions pinned from PyPI live metadata.
- pyproject.toml template: HIGH — matches setuptools official documentation and known-good patterns.
- `run.py` cross-platform pattern: HIGH on POSIX, MEDIUM on Windows (CTRL_BREAK_EVENT edge cases documented, fallback exists).
- LYCOS download URL: MEDIUM — source confirmed; exact archive path needs verification at execution time.
- LYCOS SHA256: LOW — not published canonically; must be computed on first download.
- AWUS036ACM chipset correction: HIGH — cross-verified ALFA product docs + kernel driver docs.
- Aircrack-ng procedure: HIGH — canonical tool, procedure documented in official aircrack-ng wiki.
- Windows firewall on 127.0.0.1: HIGH — loopback is never firewalled on Windows by default.
- Risk scorer test matrix: HIGH — derived directly from D-08/D-09/D-10 enumeration.
- `.gitignore` template: HIGH — GitHub canonical Python template + project-specific overlays.

**Research date:** 2026-04-18
**Valid until:** 2026-05-18 (30 days — stack is stable; LYCOS URL and NIC availability are the only TTL-sensitive items)

---

## Plan Decomposition Hint

Phase 1 covers 11 requirements and has 9 distinct research focus areas. The planner should decompose Phase 1 into **5 plan files** matching natural seams — each plan has a dependency-clean boundary and can complete independently.

**Recommended decomposition:**

| Plan | Title | Owns Research Areas | Owns Requirements | Depends On | Parallelizable? |
|------|-------|---------------------|-------------------|------------|-----------------|
| **PLAN-01** | Paquete `ids` + dependencias pineadas | §1 pyproject.toml, §2 requirements.txt, §3 run.py, §8 .gitignore | SETUP-01, SETUP-02, SETUP-03, SETUP-04, SETUP-05 | None (first) | No — all later plans depend on this |
| **PLAN-02** | Clasificador de riesgo + tests + docs | §5 risk scorer decision table + implementation + test matrix + docs/risk_matrix.md | RISK-01, RISK-02, RISK-03 | PLAN-01 (need `ids` package + pytest) | Yes — parallel with PLAN-03 and PLAN-04 after PLAN-01 |
| **PLAN-03** | Descarga del dataset CICIDS2017 (LYCOS) + validación de hash | §4 LYCOS download + scripts/download_data.py | (no direct requirement; unblocks Phase 2 DATA-01) | PLAN-01 (needs `run.py` dispatch target) | Yes — parallel with PLAN-02 and PLAN-04 |
| **PLAN-04** | Captura WLAN (deauth 802.11 + benign referencia) + docs | §6 aircrack-ng procedure + docs/capture_procedure.md + NIC chipset clarification | DATA-02, DATA-03 | PLAN-01 (needs repo layout). Gated by lab access + NIC availability (external dependency — escalate early) | Partially — procedure documentation can proceed without captures; captures require physical lab access |
| **PLAN-05** | README.md en español + metadatos del proyecto | §9 README structure + license decision | DOC-01 | PLAN-01, PLAN-02, PLAN-03, PLAN-04 (needs all commands + procedures documented before README can reference them accurately) | No — finalizes Phase 1 |

**Execution order:**
```
PLAN-01 (serial, blocks all)
  ├─ PLAN-02  ┐
  ├─ PLAN-03  ├─ these three run in parallel after PLAN-01
  └─ PLAN-04  ┘
PLAN-05 (serial, after 02/03/04 — but can draft skeleton earlier)
```

**Estimated wave structure per plan:**
- PLAN-01: Wave 1 (pyproject.toml + requirements.txt) → Wave 2 (run.py commands) → Wave 3 (install + verify).
- PLAN-02: Wave 1 (scorer implementation + docs) → Wave 2 (tests + coverage enforcement).
- PLAN-03: Wave 1 (script + README URL pin) → Wave 2 (test on dev machine + pin hash).
- PLAN-04: Wave 1 (procedure doc) → Wave 2 (capture execution on lab visit, gated by A7/A8).
- PLAN-05: Single wave — synthesize all prior outputs.

**Critical gates:**
- After PLAN-01: `pip install -e .` works on a clean Windows VM (or equivalent check on dev macOS).
- After PLAN-02: `pytest --cov=ids.risk --cov-branch --cov-fail-under=95` passes.
- After PLAN-03: `python scripts/download_data.py` succeeds with hash match on a second run.
- After PLAN-04: `deauth_80211.pcap` and `benign_wlan.pcap` exist in `data/raw/captures/` and `tcpdump -r deauth_80211.pcap` shows deauth frames.
- After PLAN-05: Fresh `git clone` + README "3 commands" completes on a clean Windows PC without manual intervention.

**Advisor escalation triggers (plan must include):**
- **Lab access unavailable by end of Week 1** → escalate to Octavio Salcedo before Phase 2 planning begins.
- **No monitor-mode-capable NIC by end of Week 2** → scope reduction (cite AWID fallback per deferred).
- **MFP on lab AP blocks deauth** → negotiate AP reconfiguration or use non-MFP test AP.

---

*Phase 1 research complete. Ready for `/gsd:plan-phase`.*
