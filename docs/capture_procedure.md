# Procedimiento de captura WLAN (DATA-02 + DATA-03)

**Referencia académica:** paper IEEE del autor (Javier Álvarez, 20202020028), Secciones VI-A a VI-C — adquisición de datos propios complementarios a CICIDS2017 para evaluación cross-dataset LAN vs WLAN.

**Alcance (D-12):** solo ataque **deauth 802.11** + captura benigna de referencia del mismo AP. Evil twin y ARP spoofing quedan aplazados a v2 (CONTEXT.md Deferred Ideas).

**Labeling (D-13):** un archivo `.pcap` = una clase. Los archivos son:
- `data/raw/captures/deauth_80211.pcap` — contiene el ataque.
- `data/raw/captures/benign_wlan.pcap` — tráfico normal del mismo AP, misma duración, sin ataque.

---

## 1. Prerrequisitos

### 1.1 Hardware

| Componente | Recomendado | Alternativa | Chipset |
|---|---|---|---|
| NIC USB con modo monitor | **Alfa AWUS036ACM** | Alfa AWUS036ACH | AWUS036ACM: MediaTek MT7612U (in-kernel desde Linux 4.19). AWUS036ACH: Realtek RTL8812AU (in-kernel desde kernel 6.14 / Kali 2026.1). **AMBOS SIRVEN**; AWUS036ACM es la recomendación por madurez del driver. |
| USB ≥ 4 GB | Para Kali Live | cualquier marca | — |
| Equipo de captura | Laptop con boot USB habilitado | Laptop del lab UD si permite USB boot | — |
| AP bajo prueba | Cisco Catalyst 2960 (o similar del lab UD) | Cualquier AP 2.4 GHz del lab sin 802.11w MFP | — |

### 1.2 Software

- **Kali Live USB 2026.1+** (evita pelear con drivers en Windows — D-19).
- **aircrack-ng suite** 1.7+ (viene preinstalado en Kali: `airmon-ng`, `airodump-ng`, `aireplay-ng`).
- **tcpdump** (Kali) o **Wireshark** (para verificación post-captura).

### 1.3 Gates críticos (debe confirmarse ANTES de capturar)

1. **Gate NIC**: el operador tiene acceso físico a un USB WiFi con modo monitor. Si no: escalar al docente Octavio Salcedo en Week 1.
2. **Gate MFP**: el AP de prueba NO tiene 802.11w Management Frame Protection activado. Si MFP está activado, los deauth frames están protegidos y la captura NO contendrá el ataque. Verificar con el administrador del lab; si no se puede desactivar, escalar al docente.
3. **Gate acceso**: el lab UD está disponible en un horario donde se puede atacar un AP sin afectar servicios de producción.

---

## 2. Procedimiento de captura — deauth 802.11

Todo ejecutado como root en Kali desde el USB Live.

### Paso 1. Identificar interfaz WLAN y habilitar modo monitor

```bash
iw dev                                   # listar interfaces inalámbricas; anotar nombre (p. ej. wlan0)
sudo airmon-ng check kill                # matar NetworkManager y wpa_supplicant (evitan monitor)
sudo airmon-ng start wlan0               # habilita modo monitor; crea wlan0mon
iw dev                                   # confirmar que wlan0mon aparece
```

### Paso 2. Escanear y localizar el AP objetivo

```bash
sudo airodump-ng wlan0mon                # escaneo amplio; anotar:
                                         #   - ESSID del AP objetivo (p. ej. "Lab-UD-Redes")
                                         #   - BSSID (MAC del AP, formato XX:XX:XX:XX:XX:XX)
                                         #   - CH (canal)
                                         # Ctrl+C para detener
```

### Paso 3. Capturar (en terminal 1)

```bash
# Reemplazar <BSSID> y <CH> con los valores del Paso 2.
sudo airodump-ng -c <CH> --bssid <BSSID> -w deauth_80211 wlan0mon
# Sale: deauth_80211-01.cap (formato pcap compatible)
# Dejar corriendo — no Ctrl+C todavía.
```

### Paso 4. Inyectar deauth (en terminal 2)

```bash
# 10 frames deauth hacia broadcast (todos los clientes del AP)
sudo aireplay-ng --deauth 10 -a <BSSID> wlan0mon
# Para atacar un cliente específico (si conoce su MAC):
# sudo aireplay-ng --deauth 10 -a <BSSID> -c <MAC_VICTIMA> wlan0mon
```

### Paso 5. Detener captura y renombrar

```bash
# Terminal 1: Ctrl+C
mv deauth_80211-01.cap deauth_80211.pcap
# Sanity check rápido - deben aparecer tramas deauth:
tcpdump -r deauth_80211.pcap -c 20 | grep -i deauth
# Alternativa en Wireshark — filtro: wlan.fc.type_subtype == 0x000c
```

### Paso 6. Restaurar modo normal

```bash
sudo airmon-ng stop wlan0mon
sudo systemctl restart NetworkManager
```

---

## 3. Procedimiento de captura — benigno WLAN

Mismo AP, mismo canal, misma duración que la captura de ataque. SIN inyección de deauth.

### Actividad del cliente víctima durante 5 minutos

1. **0:00–0:30** — abrir Firefox, cargar `https://udistrital.edu.co`.
2. **0:30–1:30** — `ping 8.8.8.8 -c 60` (60 pings).
3. **1:30–3:00** — navegar 3-4 páginas en udistrital.edu.co con scroll.
4. **3:00–4:00** — descargar un PDF pequeño (≈1-2 MB) del sitio universitario.
5. **4:00–5:00** — cliente idle (el dispositivo sigue asociado al AP, solo beacons).

### Comando de captura (igual al Paso 3 del ataque, sin aireplay):

```bash
sudo airodump-ng -c <CH> --bssid <BSSID> -w benign_wlan wlan0mon
# Dejar 5 minutos; Ctrl+C.
mv benign_wlan-01.cap benign_wlan.pcap
```

### Copiar al equipo Windows (o al repo)

```bash
# Montar USB o usar scp hacia el equipo de desarrollo.
# Destino: data/raw/captures/deauth_80211.pcap y data/raw/captures/benign_wlan.pcap
```

---

## 4. Metadata de las capturas (DATA-03)

**Ambas capturas DEBEN registrar esta tabla completa.** Llenar los campos reemplazando los placeholders con valores reales observados en el momento de la captura. Esta es la evidencia de reproducibilidad requerida por DATA-03.

### 4.1 `deauth_80211.pcap`

| Campo | Valor |
|---|---|
| Archivo | `data/raw/captures/deauth_80211.pcap` |
| Fecha/hora | YYYY-MM-DD HH:MM UTC-5 (completar) |
| Duración | 5 minutos (o el tiempo real si difirió) |
| NIC modelo | Alfa AWUS036ACM (o modelo real usado) |
| NIC chipset | MediaTek MT7612U (o chipset real) |
| Driver + versión | mt76x2u in-kernel, Kali 2026.1, kernel 6.x (o driver/kernel real) |
| OS / herramienta | Kali Live USB 2026.1 + aircrack-ng 1.7 |
| AP modelo | Cisco Catalyst 2960-CX (confirmar modelo real del lab UD) |
| AP ESSID | `Lab-UD-Redes` (reemplazar con el real) |
| AP BSSID | `XX:XX:XX:XX:XX:XX` (reemplazar) |
| Canal | 6 (reemplazar) |
| Banda 802.11 | 2.4 GHz |
| MAC víctima | `YY:YY:YY:YY:YY:YY` o `FF:FF:FF:FF:FF:FF` (broadcast) |
| Dispositivo víctima | Laptop Windows 11 del lab |
| Comando ataque | `sudo aireplay-ng --deauth 10 -a <BSSID> wlan0mon` |
| Frames deauth inyectados | 10 |
| Filtro de captura | `-c <CH> --bssid <BSSID>` |
| 802.11w MFP | Deshabilitado (confirmar con admin del lab) |
| Nota legal/ética | "Captura realizada en red de laboratorio controlada propiedad de Universidad Distrital, Facultad de Ingeniería. No se afectaron servicios de producción ni tráfico de terceros." |

### 4.2 `benign_wlan.pcap`

Mismos campos que 4.1 excepto:
- Duración: 5 minutos.
- Comando ataque: **N/A** (no hubo inyección).
- Frames deauth inyectados: **0**.
- Protocolo de actividad: el de §3 (Firefox + ping + navegación + descarga + idle).

---

## 5. Validación automatizada

Tras copiar los .pcap al repositorio, ejecutar:

```bash
python scripts/verify_capture.py data/raw/captures/deauth_80211.pcap --mode attack
python scripts/verify_capture.py data/raw/captures/benign_wlan.pcap --mode benign
```

Salida esperada:
- `deauth_80211.pcap` → `[OK] deauth frames: N (>=1 requerido)`
- `benign_wlan.pcap` → `[OK] pcap con >=1 frame 802.11; 0 deauth frames (correcto)`

Si la validación falla, la captura NO es apta — repetir el procedimiento (típicamente: MFP activo en el AP, canal mal seleccionado, cliente desconectado antes del ataque).

---

## 6. Fallback Windows (si Kali Live no es posible)

Documentado como fallback NO recomendado (RESEARCH §6):

1. Instalar Wireshark + Npcap (seleccionar "capture in monitor mode" durante el instalador).
2. Ejecutar Wireshark como administrador.
3. Capture Options → seleccionar la NIC → habilitar "Capture packets in monitor mode".
4. Iniciar captura → reproducir el ataque desde otra máquina Linux.

Razón de no recomendado: modo monitor sobre Windows depende del driver del adaptador; Npcap puede fallar silenciosamente y producir pcaps sin frames 802.11 (solo Ethernet-reconstituidos). **Verificar con `scripts/verify_capture.py` antes de commitear.**

---

## 7. Escalación al docente

Si durante la Week 1 de la fase NO se puede confirmar los 3 gates (§1.3), escalar al docente **Octavio José Salcedo Parra** (UD, Redes III) con las siguientes opciones:

1. **Reducir alcance**: solo análisis cualitativo del paper, sin capturas propias. Requiere documentar en DOC-02 "Limitaciones" que la evaluación cross-dataset de Phase 5 queda restringida.
2. **Sustituto AWID**: usar AWID-3 dataset público de WLAN en lugar de capturas propias. Requiere adaptar Phase 3 flow extractor y documentar el cambio en DOC-02.
3. **Extender timeline**: una semana adicional para conseguir la NIC / acceso al lab.

---

*Documento creado en Phase 1 Plan 04. Actualizar cuando las capturas reales se registren (§4 metadata).*
