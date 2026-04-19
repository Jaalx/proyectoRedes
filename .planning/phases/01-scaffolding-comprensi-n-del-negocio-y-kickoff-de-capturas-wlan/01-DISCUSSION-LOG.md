# Phase 1: Scaffolding, Comprensión del Negocio y Kickoff de Capturas WLAN - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-18
**Phase:** 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan
**Areas discussed:** Capturas WLAN, Tabla de riesgo concreta, Dataset (oficial vs LYCOS), Runner multiplataforma

---

## Area Selection

| Option | Description | Selected |
|--------|-------------|----------|
| Capturas WLAN (riesgo alto) | Alcance mínimo viable, NIC, herramienta, labeling | ✓ |
| Tabla de riesgo concreta | Umbrales específicos (label, confidence, attack_type) → {bajo/medio/alto/crítico} | ✓ |
| Dataset: oficial vs LYCOS corregido | CICIDS2017 oficial vs LYCOS-IDS2017 (labels corregidos) | ✓ |
| Runner multiplataforma | Makefile vs run.py vs ambos | ✓ |

---

## Capturas WLAN

### ¿Qué NIC tienes disponible para capturas en modo monitor?

| Option | Description | Selected |
|--------|-------------|----------|
| Alfa AWUS036ACS/NHA (o similar) | USB Wi-Fi adapter con chipset Atheros/Realtek | |
| NIC interna del PC del lab (Intel/Broadcom) | Varía: muchas Intel soportan modo monitor en Linux, pocas en Windows | |
| No lo sé, necesito verificar con el lab UD | Escalar al docente o responsable del laboratorio | |

**User's choice (free text):** "No lo sé, lo que funcione con un windows"
**Notes:** Queda como Claude's Discretion D-18 — recomendación: USB Alfa AWUS036ACM. Spike temprano en Phase 1.

### ¿Qué ataques WLAN capturarás como mínimo?

| Option | Description | Selected |
|--------|-------------|----------|
| Solo deauth 802.11 (Recomendado) | Bajo riesgo técnico, aireplay-ng | ✓ |
| Deauth + evil twin | Más completo, requiere hostapd | |
| Deauth + evil twin + ARP spoof | Los 3 ataques, más tiempo | |

**User's choice:** Solo deauth 802.11
**Notes:** Evil twin y ARP spoofing quedan como deferred / stretch.

### ¿Cómo harás la captura en sí?

| Option | Description | Selected |
|--------|-------------|----------|
| Kali VM + aircrack-ng suite | Toolchain estándar, mucha documentación | |
| Wireshark/tcpdump en Linux nativo | Simple si hay Linux en el lab | |
| Windows + Wireshark + Npcap | Compatible con lab pero problemático | |

**User's choice (free text):** "Lo que mejor funcione en windows, no lo sé"
**Notes:** Queda como Claude's Discretion D-19 — recomendación: Kali Live USB + aircrack-ng. Evita drivers de monitor mode en Windows. Ejecución del sistema sí en Windows.

### ¿Cómo etiquetarás las capturas propias?

| Option | Description | Selected |
|--------|-------------|----------|
| Por archivo (Recomendado) | 1 pcap = 1 clase | ✓ |
| Por ventana temporal dentro del pcap | Más preciso, más trabajo | |
| Sin labeling, solo qualitative | Reduce rigor | |

**User's choice:** Por archivo
**Notes:** Archivos objetivo: `deauth_80211.pcap`, `benign_wlan.pcap`.

---

## Tabla de riesgo concreta

### ¿Qué determina primero el nivel de riesgo?

| Option | Description | Selected |
|--------|-------------|----------|
| Tipo de ataque (Recomendado) | Cada tipo mapea a un rango de riesgo; confianza modula | ✓ |
| Confianza del modelo | Umbrales solo por confianza | |
| Matriz 2D (tipo × confianza) | Cada combinación tiene nivel propio | |

**User's choice:** Tipo de ataque
**Notes:** —

### ¿Cómo agrupas los ataques por severidad base?

| Option | Description | Selected |
|--------|-------------|----------|
| Port scan/BF=bajo, DoS/DDoS/Botnet=medio, ARP/evil twin=alto, deauth/lateral VLAN=crítico | Agrupación por impacto | ✓ |
| Reconocimiento=bajo, DoS=alto, Spoofing/MITM/Lateral=crítico | Más conservador | |
| Quiero definirlo yo con tabla propia | Free text | |

**User's choice:** Port scan/BF=bajo, DoS/DDoS/Botnet=medio, ARP/evil twin=alto, deauth/lateral VLAN=crítico
**Notes:** —

### Confianza como modulador dentro del rango base

| Option | Description | Selected |
|--------|-------------|----------|
| <0.5 → bajar un nivel, ≥0.9 → subir un nivel (Recomendado) | Documentable, explicable | ✓ |
| Sin modulación, usar severidad base | Más simple | |
| Confianza <0.6 → descartar (no alerta) | Oculta incertidumbre | |

**User's choice:** <0.5 bajar, ≥0.9 subir
**Notes:** Clamping: no baja de bajo ni sube de crítico.

### ¿Qué pasa cuando el modelo clasifica un flujo como benigno?

| Option | Description | Selected |
|--------|-------------|----------|
| N/A, no se registra alerta (Recomendado) | Benigno → sin alerta | ✓ |
| Se registra en events pero no genera alerta | Audit trail | |
| Benigno con confianza baja → riesgo bajo | Puede inflar FP | |

**User's choice:** N/A
**Notes:** `score("benign", *, *)` retorna None / sentinel. Decisión de loggear en `events` pendiente para Phase 6.

---

## Dataset: oficial vs LYCOS corregido

### ¿Qué versión del dataset usar?

| Option | Description | Selected |
|--------|-------------|----------|
| LYCOS-IDS2017 (Recomendado) | Labels corregidos Lanvin 2022, arregla bugs | ✓ |
| CICIDS2017 oficial UNB | Alineado con paper IEEE, bugs documentados | |
| Ambos, comparar | Más rigor, más tiempo | |

**User's choice:** LYCOS-IDS2017
**Notes:** Se justifica académicamente en DOC-02 citando a Lanvin.

### ¿Cómo manejas el dataset (~7GB) en el repo?

| Option | Description | Selected |
|--------|-------------|----------|
| .gitignore data/raw/, script de descarga (Recomendado) | URL + hash en README | ✓ |
| Git LFS | Overkill para 1 usuario | |
| Drive compartido, instrucciones | Menos reproducible | |

**User's choice:** gitignore + script
**Notes:** Script con validación de hash.

### ¿Entrenas con todo o subsample?

| Option | Description | Selected |
|--------|-------------|----------|
| Subsample estratificado (Recomendado) | ~500k-1M filas, minutos vs horas | ✓ |
| Dataset completo | 5.6M filas, pesado | |
| Por día | CICIDS2017 dividido por días de ataque | |

**User's choice:** Subsample estratificado
**Notes:** Parámetro `SAMPLE_SIZE` en notebook, None = full para corrida final.

---

## Runner multiplataforma

### Estrategia de comandos reproducibles

| Option | Description | Selected |
|--------|-------------|----------|
| Solo run.py multiplataforma (Recomendado) | Un solo script Python | ✓ |
| Makefile + run.bat | Duplica mantenimiento | |
| Makefile + equivalentes en README | Usuario copia-pega en Windows | |

**User's choice:** Solo run.py
**Notes:** —

### Entorno virtual

| Option | Description | Selected |
|--------|-------------|----------|
| venv + pip (Recomendado) | Universal, cero dependencias extra | ✓ |
| uv | Ultra-rápido pero menos universal en labs | |
| poetry | Curva de aprendizaje | |

**User's choice:** venv + pip
**Notes:** —

### Arranque dual API + dashboard

| Option | Description | Selected |
|--------|-------------|----------|
| `python run.py demo` lanza ambos (Recomendado) | Subprocess, shutdown con Ctrl+C | ✓ |
| Dos terminales manuales | Más visible para evaluador | |
| Solo streamlit, API opcional | Complejiza dashboard | |

**User's choice:** `python run.py demo`
**Notes:** —

### Nombre paquete

| Option | Description | Selected |
|--------|-------------|----------|
| `ids` (Recomendado) | Corto, claro, alineado con arquitectura | ✓ |
| `proyecto_redes` | Nombre repo, largo | |
| `redes_ids` | Híbrido, largo | |

**User's choice:** `ids`
**Notes:** —

---

## Claude's Discretion

- **NIC WLAN** (usuario desconoce): recomendación Claude → USB Alfa AWUS036ACM (chipset rtl8812au)
- **Herramienta captura Windows** (usuario desconoce): recomendación Claude → Kali Live USB + aircrack-ng suite
- **Versión Python exacta**: 3.11.x (cualquier patch reciente)
- **Licencia / autor en `pyproject.toml`**: Claude decide; usar código y nombre del estudiante

## Deferred Ideas

- Evil twin capture (v2 / stretch)
- ARP spoofing capture (v2 / stretch)
- Git LFS (rechazado)
- Dataset AWID como alternativa WLAN (backup si capturas propias fallan)
- Modulación temporal del riesgo (stateless por ahora)
- CI/CD GitHub Actions (fuera de alcance académico)
