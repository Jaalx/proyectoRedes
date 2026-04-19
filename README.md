# ProyectoRedes — Sistema inteligente de detección de amenazas en LAN/WLAN

**Autor:** Javier Álvarez (Código 20202020028)
**Curso:** Redes de Comunicaciones III — Universidad Distrital Francisco José de Caldas
**Docente:** Octavio José Salcedo Parra
**Paper de referencia:** `20202020028_EntregaNo3 (1).pdf` (archivo raíz del repositorio — no modificar)
**Licencia:** MIT (ver `pyproject.toml`)

---

## Descripción

Aplicación web que recibe capturas de tráfico de red (`.pcap` o CSV del dataset CICIDS2017), las procesa con un modelo de Machine Learning entrenado, clasifica cada flujo como benigno o anómalo, asigna un nivel de riesgo (**bajo / medio / alto / crítico**) y muestra los resultados en un dashboard interactivo.

**Propuesta de valor:** el administrador de red sube un archivo `.pcap` del laboratorio y en pocos segundos ve una lista de alertas clasificadas por tipo de ataque y nivel de riesgo, con métricas del modelo documentadas y reproducibles.

El proyecto operacionaliza las 6 fases de CRISP-DM descritas en el paper IEEE del autor (Secciones VI-A a VI-F), extendiéndolas con:
- Capturas **WLAN propias** del laboratorio UD (deauth 802.11 + referencia benigna) para evaluación cross-dataset frente al dataset LAN público.
- **LYCOS-IDS2017** (Lanvin et al. CRiSIS 2022) en lugar del CICIDS2017 original de UNB — corrige 21 bugs conocidos del dataset base (Engelen et al. WTMC 2021).
- Pipeline `imblearn.Pipeline(MinMax → OneHot → SMOTE)` con split 80/20 antes del resampling (previene leakage estructural).

---

## Requisitos del sistema

| Requisito | Valor | Notas |
|---|---|---|
| Python | **3.11.x** (probado con 3.11.9+) | `pyproject.toml` pina `>=3.11,<3.12`. NO usar 3.12/3.13/3.14 — PROJECT.md lock. Si tu host tiene otra versión, instalar 3.11 paralelo (ver §Troubleshooting). |
| Sistema operativo | Windows 10/11 (lab UD — objetivo principal) — macOS / Linux soportados para desarrollo | Captura WLAN requiere Kali Live USB; ver `docs/capture_procedure.md`. |
| RAM | 4 GB demo / 8 GB entrenamiento | TensorFlow 2.21 es el componente más pesado. |
| Disco | ~3 GB (venv + TensorFlow + dataset) | Dataset LYCOS-IDS2017 ≈ 1.5 GB comprimido. |
| Red | Acceso a internet para `pip install` y descarga inicial del dataset | Tras `download-data`, el resto funciona offline. |

### Dependencias fijadas (extracto de `requirements.txt`)

Versiones críticas pineadas con `==` para reproducibilidad sobre el PC Windows del lab UD:

```
pandas==2.2.3            # NO 3.x (breaking changes)
scikit-learn==1.8.0
xgboost==3.2.0
imbalanced-learn==0.14.1
keras==3.14.0
tensorflow==2.21.0
fastapi==0.136.0
streamlit==1.56.0
nfstream==6.6.0
joblib==1.5.3
```

Ver `requirements.txt` para el manifiesto completo (10 pins críticos + rangos conservadores para transitivos).

---

## Instalación en Windows (lab UD) — 3 comandos

El objetivo del proyecto es el PC Windows del Laboratorio de Redes UD. Abrir **PowerShell** en la carpeta clonada del repositorio y ejecutar:

```powershell
# 1. Crear entorno y instalar dependencias (venv + pip install -r + pip install -e .)
python run.py setup

# 2. Activar el venv (Windows)
.venv\Scripts\activate

# 3. Lanzar la demo (FastAPI + Streamlit, ambos en 127.0.0.1)
python run.py demo
```

Opcionalmente, entre el paso 2 y el paso 3, descargar el dataset:

```powershell
python run.py download-data
```

Al finalizar `python run.py demo`, abrir en el navegador:
- Dashboard Streamlit: http://127.0.0.1:8501
- API FastAPI (Swagger docs): http://127.0.0.1:8000/docs

Ctrl+C en la terminal cierra ambos procesos limpiamente (D-05).

---

## Desarrollo en macOS / Linux

El stack funciona idéntico en Unix; solo cambia la activación del venv:

```bash
# 1. Crear entorno e instalar dependencias
python run.py setup

# 2. Activar el venv (macOS / Linux)
source .venv/bin/activate

# 3. Lanzar la demo
python run.py demo
```

El runner `python run.py` es **multiplataforma** (D-03): detecta `os.name == 'nt'` y ajusta paths y señales automáticamente (`CREATE_NEW_PROCESS_GROUP` en Windows, `start_new_session` en POSIX). No se necesita Makefile ni herramientas adicionales.

**Nota sobre Python 3.11:** `pyproject.toml` fija `requires-python = ">=3.11,<3.12"`. Si `python --version` en tu shell reporta 3.12+ o 3.14, instalar Python 3.11 paralelamente (pyenv en macOS, `py -3.11` en Windows — ver §Troubleshooting) antes de `python run.py setup`.

---

## Comandos disponibles (`run.py`)

`run.py` es el único runner multiplataforma del proyecto. Reemplaza el Makefile tradicional (D-03).

| Comando | Acción |
|---|---|
| `python run.py setup` | Crea `.venv/`, instala `requirements.txt`, instala el paquete en modo editable. |
| `python run.py download-data` | Descarga LYCOS-IDS2017 a `data/raw/cicids2017/` y valida SHA256. Ver §Dataset. |
| `python run.py train` | Ejecuta los notebooks de entrenamiento (disponible desde Phase 4). |
| `python run.py test` | Corre la suite de pytest (`tests/`). |
| `python run.py run` | Levanta solo la API FastAPI en 127.0.0.1:8000 (disponible desde Phase 6). |
| `python run.py demo` | Levanta API + dashboard Streamlit con shutdown limpio en Ctrl+C. |

Los 6 subcomandos están implementados desde Phase 1 (PLAN-01). Los que dependen de fases posteriores (`train`, `run`, `demo`) imprimen un mensaje informativo y salen con código 2 si el módulo requerido aún no existe.

---

## Dataset (LYCOS-IDS2017)

**URL:** https://lycos-ids.univ-lemans.fr/
**Mirror:** https://github.com/17204612710214/lycos-ids2017
**Paper:** Lanvin et al., "Errors in the CICIDS2017 Dataset", CRiSIS 2022.
**SHA256 esperado:** ver `EXPECTED_SHA256` en `scripts/download_data.py` (se pina tras la primera descarga exitosa — política D-16).

La descarga automática se realiza con:

```bash
python run.py download-data
# internamente: python scripts/download_data.py
```

El directorio `data/raw/cicids2017/` está en `.gitignore` — los CSVs NO se commitean. Solo `scripts/download_data.py` queda versionado con la URL + hash.

**Primera descarga real:** `scripts/download_data.py` se entrega con `EXPECTED_SHA256 = ""` por diseño (LYCOS no publica checksum oficial). La primera ejecución imprime `[WARN] EXPECTED_SHA256 vacío — hash computado: <64-hex>` y sale con exit 0. El desarrollador pega el hash en el script y lo commitea con `chore(01-03): pin EXPECTED_SHA256 tras primera descarga real en lab UD`.

**Fallback:** si la URL de LYCOS no responde, el docstring de `scripts/download_data.py` documenta cómo volver al CICIDS2017 original de UNB (requiere aceptar términos en https://www.unb.ca/cic/datasets/ids-2017.html).

---

## Captura WLAN pendiente (lab UD) — ACCIÓN DE USUARIO REQUERIDA

> **Los archivos `data/raw/captures/deauth_80211.pcap` y `data/raw/captures/benign_wlan.pcap` NO están todavía en el repositorio.**
> Se producen fuera del flujo automatizado porque requieren hardware físico del laboratorio.

El procedimiento reproducible completo (NIC recomendada **Alfa AWUS036ACM chipset MT7612U**, Kali Live USB, aircrack-ng, metadata completa) está documentado en **`docs/capture_procedure.md`**. Para completar las capturas:

1. **Reservar ventana** en el lab UD con acceso al AP Cisco/Catalyst.
2. **Conseguir NIC en modo monitor** — recomendado: **Alfa AWUS036ACM (chipset MT7612U)** — ver `docs/capture_procedure.md §1.1`. Alternativas compatibles listadas en el doc; escalar a docente si el lab no provee la NIC.
3. **Bootear Kali Live USB** — evita conflictos con drivers Windows/Npcap (D-19).
4. **Seguir el procedimiento** de `docs/capture_procedure.md §2` (deauth 802.11 con `airmon-ng` + `airodump-ng` + `aireplay-ng --deauth`) y `§3` (captura benigna de referencia, ~5 min).
5. **Validar** con:
   ```bash
   python scripts/verify_capture.py data/raw/captures/deauth_80211.pcap --mode attack
   python scripts/verify_capture.py data/raw/captures/benign_wlan.pcap  --mode benign
   ```
6. **Commitear los dos `.pcap`** — `.gitignore` ya los permite en `data/raw/captures/` por D-13.
7. **Escalar a docente Octavio José Salcedo Parra** si el AP tiene 802.11w MFP activo y bloquea los deauth (ver `docs/capture_procedure.md §1.3 + §7`) — el doc ofrece 3 opciones de escalación.

Mientras las capturas WLAN no existan, Phase 5 (MODEL-EVAL-06 — evaluación cross-dataset WLAN) queda **suspendida**. Phase 2 y Phase 3 pueden avanzar solo con el dataset LAN LYCOS-IDS2017.

---

## Clasificación de riesgo

La función pura `ids.risk.scorer.score(label, confidence, attack_type) -> RiskLevel | None` mapea cada predicción a uno de `{bajo, medio, alto, crítico}` o `None` para flujos benignos. La tabla de decisión completa está documentada en **`docs/risk_matrix.md`**.

Tests parametrizados (≥29 casos, cobertura de ramas ≥95%):

```bash
python run.py test
# o directamente:
python -m pytest tests/test_risk.py -v --cov=ids.risk --cov-branch --cov-fail-under=95
```

---

## Estructura del repositorio

```
.
├── README.md                          # este archivo (DOC-01)
├── pyproject.toml                     # PEP 621, src-layout, Python 3.11.x
├── requirements.txt                   # 10 pins críticos con ==
├── requirements-dev.txt               # jupyterlab, pytest, pytest-cov
├── run.py                             # runner multiplataforma (D-03)
├── .gitignore                         # excluye .venv, data/raw/cicids2017, modelos
├── src/
│   └── ids/
│       ├── __init__.py                # __version__ = "0.1.0"
│       ├── config.py                  # SEED=42, rutas canónicas
│       └── risk/
│           ├── __init__.py            # re-export de score + RiskLevel
│           └── scorer.py              # función pura score() — Phase 1
├── tests/
│   ├── test_config.py                 # Phase 1 — verifica paquete base
│   ├── test_risk.py                   # Phase 1 — risk scorer (31+ casos)
│   ├── test_runner.py                 # Phase 1 — CLI run.py
│   ├── test_download_data.py          # Phase 1 — script de descarga
│   ├── test_verify_capture.py         # Phase 1 — validador .pcap
│   └── test_readme.py                 # Phase 1 — presencia de secciones
├── scripts/
│   ├── download_data.py               # descarga + SHA256 + provenance
│   └── verify_capture.py              # valida .pcap con scapy
├── docs/
│   ├── risk_matrix.md                 # política de riesgo (Phase 1)
│   └── capture_procedure.md           # procedimiento WLAN (Phase 1)
└── data/
    ├── raw/
    │   ├── cicids2017/                # gitignored (D-16)
    │   └── captures/
    │       ├── deauth_80211.pcap      # PENDIENTE — captura física en lab UD (D-13)
    │       └── benign_wlan.pcap       # PENDIENTE — captura física en lab UD (D-13)
    └── models/                        # gitignored salvo winner.pkl (Phase 8)
```

---

## Documentación por fase

El proyecto sigue las 6 fases de CRISP-DM del paper, mapeadas a 8 fases de ejecución (ver `.planning/ROADMAP.md`). Los siguientes documentos se van agregando a `docs/` conforme avanzan las fases:

| Documento | Fase | Estado |
|---|---|---|
| `docs/risk_matrix.md` | Phase 1 | disponible |
| `docs/capture_procedure.md` | Phase 1 | disponible (captura física pending-user-action) |
| `docs/architecture.md` | Phase 5 | pendiente (DOC-03) |
| `docs/model_metrics.md` | Phase 5 | pendiente (MODEL-EVAL-07) |
| `docs/limitaciones.md` | Phase 5 | pendiente (DOC-02 — 7 brechas paper-vs-código) |

---

## Tests

```bash
python run.py test
# equivale a: python -m pytest tests/ -v
```

La suite crece por fase. Al cierre de Phase 1 cubre: paquete base (`test_config.py`), risk scorer (`test_risk.py`), CLI de `run.py` (`test_runner.py`), script de descarga (`test_download_data.py`), validador de capturas (`test_verify_capture.py`) y presencia de secciones en este README (`test_readme.py`).

---

## Troubleshooting Windows (lab UD)

### `pip install -e .` falla con "no packages found"

Modo editable fallback:

```powershell
set SETUPTOOLS_ENABLE_FEATURES=legacy-editable
python run.py setup
```

Ver setuptools issue #3767 — los Windows con setuptools <67.6 pueden requerir el modo legacy.

### Puerto 8000 o 8501 ocupado

```powershell
netstat -ano | findstr :8000
netstat -ano | findstr :8501
# Matar el PID si corresponde:
taskkill /PID <PID> /F
```

### Firewall bloquea `run.py demo`

`run.py demo` bindea a `127.0.0.1` (loopback) — Windows NO debería pedir permiso de firewall. Si aparece el popup, elegir "Redes privadas" y continuar; la app no abre puertos externos.

### Reset completo del entorno

Si el `.venv` está corrupto o tiene versiones mezcladas:

```powershell
# Windows (PowerShell):
Remove-Item -Recurse -Force .venv
python run.py setup
```

```bash
# macOS / Linux:
rm -rf .venv
python run.py setup
```

### `python run.py setup` usa el Python equivocado

`run.py` usa `sys.executable` para crear el venv — corre `run.py` con el Python 3.11.x que debe quedar dentro de `.venv/`. En Windows, si `python` apunta a 3.13+ o 3.14, usar el Python Launcher (`py`):

```powershell
py -3.11 run.py setup
```

En macOS con pyenv: `pyenv shell 3.11.9 && python run.py setup`.
En Linux con deadsnakes: `python3.11 run.py setup`.

### Verificar que el paquete instaló bien

Tras `python run.py setup` + activar venv:

```bash
python -c "import ids; print(ids.__version__)"     # debe imprimir: 0.1.0
python -c "from ids.config import SEED; print(SEED)"  # debe imprimir: 42
pip check                                            # debe imprimir: No broken requirements found.
```

Si `pip check` reporta conflictos, el sospechoso más común es `protobuf` (transitivo de TensorFlow + Streamlit). Pin manual: `pip install "protobuf>=4.25,<5"`.

---

## Estado del proyecto (2026-04-19)

Todas las 8 fases del roadmap están completas a nivel de código:

| Fase | Estado | Descripción |
|------|--------|-------------|
| 1 | Completa | Scaffolding, risk scorer, captura WLAN (procedure) |
| 2 | Completa | EDA notebook (CICIDS2017/LYCOS) |
| 3 | Completa | Preparación de datos + NFStream extractor |
| 4 | Completa | Entrenamiento RF + XGBoost + Autoencoder (k=5 CV) |
| 5 | Completa | Evaluación, winner selection, SHAP, docs DOC-02 |
| 6 | Completa | API REST (FastAPI) + SQLite WAL |
| 7 | Completa | Dashboard Streamlit multipágina |
| 8 | Completa | QA pillars, dry-run, docs de sustentación |

### Acciones pendientes del operador (lab UD)

Las siguientes acciones son **gates físicos** del laboratorio que no pueden
automatizarse desde el flujo de código y deben ejecutarse manualmente antes
de la sustentación:

1. **Dry-run de instalación en PC Windows limpio del lab** — ejecutar los 3
   comandos del README (`python run.py setup` + activar venv + `python run.py demo`)
   sobre un equipo del laboratorio recién aprovisionado para confirmar que no
   hay popups de firewall ni errores de permisos.
2. **Descargar LYCOS-IDS2017** via `python run.py download-data` y fijar el
   `EXPECTED_SHA256` en `scripts/download_data.py` tras la primera descarga
   (política D-16 — el hash se pinea post-descarga real en el lab UD porque
   LYCOS no publica checksum oficial).
3. **Captura física WLAN** (deauth 802.11 + referencia benigna) — ver
   `docs/capture_procedure.md` para el procedimiento completo con NIC
   recomendada (Alfa AWUS036ACM chipset MT7612U) y Kali Live USB.
4. **Ejecutar notebooks en orden sobre dataset real**: `notebooks/01_eda.ipynb`
   → `02_preparation.ipynb` → `03_training.ipynb` → `04_evaluation.ipynb`.
   Gate con `NBTEST=1 python -m pytest tests/test_*_notebook.py` o directo con
   `jupyter nbconvert --execute notebook.ipynb`.
5. **Generar `data/models/winner.pkl`** con `python scripts/export_winner.py`
   una vez que los notebooks 03 y 04 hayan producido los 3 bundles entrenados
   en `data/models/`.
6. **Validación pre-demo** — `python scripts/qa_dryrun.py` debe imprimir
   `=== Dry-run PASSED ===` sobre el PC final del lab antes de entrar a la
   sustentación.

### Documentos de sustentación

- `docs/sustentacion.md` — Plan de la defensa (20 min + 10 min Q&A)
- `docs/video_script.md` — Guion del video de backup (15 min con timestamps)
- `docs/limitaciones.md` — 7 brechas paper-vs-código honestamente reconciliadas
- `docs/model_metrics.md` — Tabla final del ganador (F1, Precision, Recall, FPR)
- `docs/architecture.md` — Diagrama del flujo upload → features → modelo → riesgo → SQLite → UI
- `docs/risk_matrix.md` — Política de riesgo 4 niveles (bajo/medio/alto/crítico)
- `docs/capture_procedure.md` — Procedimiento de captura WLAN (lab UD + Kali Live)

---

## Citación del paper

Javier Álvarez, "Sistema inteligente de detección de amenazas en LAN/WLAN usando Machine Learning", Universidad Distrital Francisco José de Caldas, Redes de Comunicaciones III, docente Octavio José Salcedo Parra, Código 20202020028. Archivo: `20202020028_EntregaNo3 (1).pdf` (raíz del repositorio).

Datasets y referencias metodológicas:
- Sharafaldin et al., "Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization" (CICIDS2017), ICISSP 2018.
- Engelen et al., "Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study", WTMC 2021.
- Lanvin et al., "Errors in the CICIDS2017 Dataset and the Significant Differences in Detection Performances It Makes" (LYCOS-IDS2017), CRiSIS 2022.

---

## Licencia

MIT — ver encabezado de `pyproject.toml`. Uso académico irrestricto; uso comercial permitido con atribución.

---

*Última actualización: cierre de Phase 8 del roadmap (`.planning/ROADMAP.md`) — 2026-04-19.*
