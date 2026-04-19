# Phase 1: Scaffolding, Comprensión del Negocio y Kickoff de Capturas WLAN - Context

**Gathered:** 2026-04-18
**Status:** Ready for planning

<domain>
## Phase Boundary

Esta fase entrega: (1) el paquete `ids` instalable con `pip install -e .` en Windows del lab UD; (2) `requirements.txt` pineado; (3) un clasificador de riesgo (`score()`) testeado exhaustivamente; (4) CICIDS2017 (variante LYCOS-IDS2017) descargable vía script; (5) las primeras capturas WLAN reales del lab para neutralizar el riesgo de calendario más alto del proyecto.

**No entrega:** EDA, preprocesamiento, modelos entrenados, API, dashboard — todo eso vive en fases posteriores.

</domain>

<decisions>
## Implementation Decisions

### Empaquetado y entry points

- **D-01:** Nombre del paquete importable es **`ids`** (corto, claro, alineado con ARCHITECTURE.md). `from ids.inference import classify_flows`.
- **D-02:** Layout **src/** — `src/ids/` + `pyproject.toml` con `tool.setuptools.packages.find` o equivalente moderno. Instalación en modo editable con `pip install -e .`.
- **D-03:** **Solo `run.py`** como runner multiplataforma. NO se usa Makefile. Targets expuestos: `python run.py setup`, `download-data`, `train`, `run`, `test`, `demo`. Razón: lab es Windows (sin make nativo), desarrollador en macOS; un único script elimina sorpresas de plataforma.
- **D-04:** Entorno Python con **venv + pip** estándar (no uv, no poetry). `python -m venv .venv && pip install -r requirements.txt && pip install -e .`.
- **D-05:** `run.py demo` lanza **ambos procesos** (uvicorn en 127.0.0.1:8000 + Streamlit en 127.0.0.1:8501) vía `subprocess` con shutdown limpio en Ctrl+C.

### Tabla de clasificación de riesgo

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

### Captura WLAN — alcance y labeling

- **D-12:** **Solo deauth 802.11 como ataque WLAN mínimo viable** para Phase 1. Evil twin y ARP spoofing quedan como **stretch / v2** (pueden entrar si sobra tiempo, pero no bloquean el avance a Phase 2).
- **D-13:** Labeling **por archivo**. Un `.pcap` = una clase. Archivos: `data/raw/captures/deauth_80211.pcap` (ataque), `data/raw/captures/benign_wlan.pcap` (tráfico normal de referencia).
- **D-14:** Procedimiento de captura documentado en `docs/capture_procedure.md` — herramienta usada, interfaz, modo monitor, duración, equipo Cisco/Catalyst, AP de referencia, cliente(s) víctima, comando exacto del ataque.

### Dataset base

- **D-15:** **LYCOS-IDS2017** (Lanvin et al. CRiSIS 2022) en lugar de CICIDS2017 oficial UNB. Razón: labels corregidos, 21 features miscalculados arreglados, duplicados eliminados. Se justifica académicamente citando a Lanvin en DOC-02 "Limitaciones y mejoras respecto al paper original".
- **D-16:** **Política git**: `data/raw/` en `.gitignore`. Script `scripts/download_data.py` (o comando `python run.py download-data`) descarga y valida hash. URL + hash documentados en `README.md` y en el propio script.
- **D-17:** **Subsample estratificado** para desarrollo e iteración: ~500k–1M filas manteniendo proporción de clases (usar `sklearn.model_selection.train_test_split(stratify=y)` o muestreo por clase). El notebook expone un parámetro `SAMPLE_SIZE` controlable (None = full dataset). Reporte final usa full dataset en una única corrida documentada.

### Claude's Discretion

- **D-18 (NIC WLAN):** Usuario NO sabe aún qué NIC tiene disponible. Claude recomendará en la fase de planning: comprar/conseguir un **USB Alfa AWUS036ACM (chipset rtl8812au)** por compatibilidad ampliamente documentada con modo monitor. Si el lab UD no provee uno, escalación al docente en Week 1 (gate crítico documentado en roadmap).
- **D-19 (Herramienta captura):** Usuario pidió "lo que mejor funcione en Windows". Claude recomienda **Kali Live USB + aircrack-ng suite** — evita pelear con drivers de monitor mode en Windows (Npcap es problemático). Flujo: bootear Kali desde USB → capturar con `airodump-ng` + `aireplay-ng` → guardar `.pcap` → copiar al equipo Windows para análisis. El PC con Windows del lab queda dedicado a análisis/ejecución del sistema.
- **D-20 (Versión Python exacta):** 3.11.x (research dice 3.11.9 pero cualquier 3.11.x sirve). Si el lab tiene 3.11 instalado, usar la versión del lab; si no, instalar la más reciente de la serie 3.11.
- **D-21 (Autor / metadatos en pyproject.toml):** Usar código de estudiante (20202020028) y nombre (Javier Álvarez) como autor; licencia MIT o "Academic Use Only" — Claude puede decidir.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project-level (always relevant)

- `.planning/PROJECT.md` — Core Value, stack commitments, Out of Scope, Key Decisions
- `.planning/REQUIREMENTS.md` — SETUP-01..05, DATA-02/03, RISK-01/02/03, DOC-01
- `.planning/ROADMAP.md` §Phase 1 — goal, success criteria, gates
- `20202020028_EntregaNo3 (1).pdf` — Paper IEEE del estudiante (contrato académico), especialmente §VII Arquitectura y §VIII Resultados Esperados

### Research (MUST read for this phase)

- `.planning/research/STACK.md` — versiones pineadas, compatibility matrix (pandas 2.2.3 < 3.0 crítico)
- `.planning/research/ARCHITECTURE.md` — `src/ids/` layout, 6 módulos, fachada de inferencia
- `.planning/research/PITFALLS.md` — §15 (risk scorer ad-hoc), §18 (Streamlit upload size), §10 (pickle version mismatch), §12 (Windows firewall)
- `.planning/research/SUMMARY.md` §Implications for Roadmap §Phase 1

### Dataset

- LYCOS-IDS2017 paper: Lanvin et al., "A near real-time approach to Big Data processing for cybersecurity," CRiSIS 2022 — para justificar elección en DOC-02
- Engelen et al. WTMC 2021 — para contexto de bugs en CICIDS2017 original
- URL de descarga LYCOS-IDS2017 debe validarse durante `/gsd:research-phase 1` o en el planner (puede estar en Zenodo, Figshare, o repo académico de Lanvin)

### Captura WLAN

- Docs de **aircrack-ng suite** (`airodump-ng`, `aireplay-ng`) — procedimiento estándar de captura de deauth
- Lista de NICs compatibles con modo monitor: https://www.aircrack-ng.org/doku.php?id=compatibility_drivers
- Documentación de Alfa AWUS036ACM (chipset rtl8812au) como opción recomendada

### No existen aún (se crearán en esta fase)

- `docs/risk_matrix.md` — documentación de la tabla de decisión de riesgo (D-06..D-11)
- `docs/capture_procedure.md` — procedimiento reproducible de captura WLAN (D-14)
- `README.md` — instalación + uso, en español (DOC-01)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

**Ninguno.** Proyecto greenfield. El único artefacto preexistente es el paper IEEE en la raíz del repositorio (`20202020028_EntregaNo3 (1).pdf`) que funciona como contrato académico, no como código.

### Established Patterns

Ninguno establecido aún. Esta fase DEFINE los patrones que usarán las demás fases:
- Un `src/`-layout con `pyproject.toml`
- Un runner único multiplataforma (`run.py`)
- Tests con pytest desde el inicio
- Docs en español, versionados en `docs/`
- Archivos `.pcap` en `data/raw/captures/` (committed), CSVs CICIDS en `data/raw/cicids2017/` (gitignored)

### Integration Points

No hay integración con código existente. La fase prepara:
- El paquete `ids` donde entrará `preprocess/`, `features/`, `models/`, `risk/`, `inference.py`, `storage/`, `api/` en fases posteriores
- `data/models/` (gitignored excepto `winner.pkl` — decidido en Phase 8)
- `tests/` con primera suite: `test_risk.py`
- `.gitignore` debe cubrir: `.venv/`, `__pycache__/`, `*.pyc`, `data/raw/cicids2017/`, `data/processed/`, `data/models/*.pkl`, `data/models/*.keras` (excepto quizás el winner), `.ipynb_checkpoints/`

</code_context>

<specifics>
## Specific Ideas

- **Paper como contrato**: el código debe poder demostrar todos los compromisos del paper. Si una decisión de Phase 1 contradice el paper, el paper gana (o se agrega a DOC-02 "Limitaciones").
- **Windows-first para ejecución**: todo lo que el evaluador vea corriendo debe funcionar en un PC Windows limpio del lab. macOS es solo para desarrollo. La captura WLAN sí puede ocurrir en Linux/Kali, pero el resultado (`.pcap`) se consume en Windows.
- **Rigor reproducible**: `requirements.txt` con `==` exacto, seeds fijados en `42`, hashes del dataset validados, scripts que funcionan offline una vez descargado el dataset.
- **Gate crítico de WLAN**: antes de cerrar Phase 1, las dos capturas (`deauth_80211.pcap` y `benign_wlan.pcap`) deben existir en el repo y el procedimiento documentado en `docs/capture_procedure.md`. Si no se logra en la primera semana, escalar al docente Octavio Salcedo con opciones: (a) reducir a análisis cualitativo sin capturas propias, (b) usar AWID dataset como sustituto, (c) extender timeline.

</specifics>

<deferred>
## Deferred Ideas

- **Evil twin capture**: aplazado a v2 / stretch dentro de Phase 1 si sobra tiempo tras deauth. Requiere configurar hostapd como AP trampa.
- **ARP spoofing capture**: aplazado. Simpler técnicamente (ettercap/arpspoof en el LAN cableado) pero no urgente para el MVP de detección.
- **Git LFS para el dataset**: rechazado; sobrecarga para proyecto académico con 1 usuario.
- **Dataset AWID para WLAN**: aplazado a v2 como backup si las capturas propias fallan completamente.
- **Modulación de riesgo por contexto temporal** (hora del día, día laborable): aplazado; el scorer actual es stateless y eso es deliberado.
- **CI/CD con GitHub Actions**: fuera de alcance del proyecto académico. La reproducibilidad se valida con dry-run en PC limpio durante Phase 8.

</deferred>

---

*Phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan*
*Context gathered: 2026-04-18*
