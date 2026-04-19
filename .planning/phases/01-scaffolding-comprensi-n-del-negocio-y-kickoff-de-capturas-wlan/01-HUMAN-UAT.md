---
status: partial
phase: 01-scaffolding-comprensi-n-del-negocio-y-kickoff-de-capturas-wlan
source: [01-VERIFICATION.md]
started: 2026-04-19T04:20:00Z
updated: 2026-04-19T04:20:00Z
---

## Current Test

[awaiting human testing — 3 operator gates identified by verifier]

## Tests

### 1. SETUP-01 dry-run end-to-end en Windows lab UD
expected: En un equipo Windows 11 limpio del laboratorio UD, ejecutar `python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt && pip install -e .` completa sin errores y `python -c "import ids; print(ids.__version__)"` imprime `0.1.0`. `pip check` reporta cero conflictos. Esto valida toda la matriz de compatibilidad de dependencias en el entorno real de evaluación (dev host es macOS + Python 3.14, no puede reproducir Windows 3.11 localmente).
result: [pending]

### 2. Descargar LYCOS-IDS2017 y fijar EXPECTED_SHA256
expected: En el lab UD con conexión de red, ejecutar `python run.py download-data`. La primera ejecución imprime `[WARN] EXPECTED_SHA256 vacio — hash computado: <hex>`. Copiar ese hash de 64 chars a `scripts/download_data.py` línea ~49 (reemplazar `EXPECTED_SHA256 = ""` con el valor computado). Re-ejecutar y confirmar `[OK] SHA256 match`. El archivo `data/raw/cicids2017/provenance.json` queda versionado con URL + fecha + hash. Commit la edición de download_data.py + provenance.json.
result: [pending]

### 3. Captura WLAN física (DATA-02)
expected: Producir `data/raw/captures/deauth_80211.pcap` y `data/raw/captures/benign_wlan.pcap` siguiendo `docs/capture_procedure.md §2`. Requisitos:
  - Reservar ventana en el lab UD con acceso al AP Cisco/Catalyst
  - NIC en modo monitor — recomendado Alfa AWUS036ACM (chipset MT7612U, no confundir con rtl8812au del AWUS036ACH)
  - Bootear Kali Live USB (evita problemas de drivers en Windows/Npcap)
  - Capturar ~5 minutos de cada tipo (deauth attack + tráfico benigno de referencia)
  - Validar con `python scripts/verify_capture.py data/raw/captures/deauth_80211.pcap --mode attack` (exit 0 + conteo de frames deauth)
  - Si 802.11w MFP está activo en el AP y bloquea la inyección de deauth: escalar al docente Octavio José Salcedo Parra con las 3 opciones documentadas en `docs/capture_procedure.md §7` (reducir a análisis cualitativo, sustituir por dataset AWID, o extender timeline)
  - Commit los dos `.pcap` (son binarios pequeños, <10 MB típicamente)
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
