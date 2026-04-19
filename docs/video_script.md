# Guion del Video Backup — ProyectoRedes

**Autor:** Javier Álvarez (Código 20202020028)
**Asignatura:** Redes de Comunicaciones III
**Docente:** Octavio José Salcedo Parra
**Universidad Distrital Francisco José de Caldas**
**Última actualización:** 2026-04-19

---

## Objetivo

Video de **15 minutos** grabado como fallback si la demo en vivo falla durante
la sustentación (por Wi-Fi del lab inestable, firewall del PC del aula, o
cualquier bloqueo imprevisto). El video reproduce **el mismo flujo narrativo**
del plan `docs/sustentacion.md` — **no** es un extra, es un mirror exacto.

**Archivo final:** `docs/demo_video.mp4` (o link público si el tamaño excede 500 MB).

---

## Software de grabación

### Recomendado: OBS Studio (gratuito, Windows + Mac + Linux)

- **Descarga:** https://obsproject.com/
- **Configuración mínima sugerida:**
  - Resolución: `1920x1080` (FHD)
  - FPS: `30`
  - Encoder: `x264` (software) si no hay GPU NVIDIA; `NVENC H.264` si hay
  - Bitrate: `5000 kbps` (suficiente para capturas de pantalla; más sube el
    tamaño sin mejora visible)
  - Formato de salida: `.mp4`
- **Escenas a configurar:**
  1. "Demo principal" — captura de pantalla completa + webcam en esquina (PIP)
  2. "Terminal zoom" — captura solo PowerShell/Terminal (para segmentos CLI)

### Audio

- **Micrófono condensador USB** si está disponible (Rode NT-USB, Blue Yeti, etc.)
- **Fallback:** AirPods Pro, audífonos con micrófono, o el micrófono integrado
  del portátil
- **Ajustar niveles antes de grabar:** hablar normal a 30cm del mic, el
  `dB meter` de OBS debe oscilar entre `-12 dB` y `-6 dB` (nunca clip al 0)
- **Grabar en una sala silenciosa** — evitar cafeterías, ventanas abiertas con
  tráfico, ventiladores cerca del mic

### Video / Iluminación

- **Fondo neutro:** pared lisa, biblioteca ordenada, o fondo virtual sobrio.
  Evitar fondos con movimiento (TV, acuarios).
- **Luz:** luz natural desde la ventana frontal, o ring light LED básica.
  Evitar contraluz (ventana detrás del presentador).
- **Cámara web:** Logitech C920 o similar 1080p; cámara integrada del portátil
  funciona si la luz es buena.

---

## Segmentos con timestamps (total: 15:00)

### 00:00 – 01:00 · Intro (1 min)

**Mostrar en pantalla:**
- Slide con: título del proyecto, nombre del autor, código (20202020028),
  asignatura, docente, fecha

**Narrativa (guion literal):**
> "Buenas tardes. Soy Javier Álvarez, código 20202020028, estudiante de Redes
> de Comunicaciones III con el docente Octavio José Salcedo Parra. Este video
> documenta la demostración funcional del proyecto ProyectoRedes — un sistema
> de detección de amenazas en redes LAN y WLAN basado en Machine Learning,
> desarrollado como entregable académico sobre la arquitectura descrita en mi
> paper IEEE. El video cubre install, dashboard, clasificación de un pcap,
> interpretabilidad SHAP y limitaciones honestas del trabajo."

---

### 01:00 – 03:00 · Install demo (2 min)

**Mostrar en pantalla:**
- PowerShell abierta en la carpeta raíz del repo (Windows lab UD)
- Ejecutar los 3 comandos del README en orden

**Comandos literales a ejecutar (o a mostrar ya ejecutados):**
```powershell
# 1. Setup (puede estar ya ejecutado de una sesión previa)
python run.py setup

# 2. Activar venv
.venv\Scripts\activate

# 3. Dry-run de QA para validar el entorno
python scripts/qa_dryrun.py
```

**Narrativa:**
> "El setup es de 3 comandos sobre un Windows limpio — `setup` crea el venv e
> instala 10 dependencias pineadas, `activate` entra al venv, y el script
> `qa_dryrun.py` valida nueve checks: Python 3.11, venv activo, el paquete
> `ids` importable, FastAPI y dashboard cargables, pytest verde, `winner.pkl`
> presente, capturas WLAN, y dataset LYCOS. Aquí vemos que todos pasan o son
> warnings no bloqueantes de gates del lab UD."

**Visual:** mostrar la salida del `qa_dryrun.py` con PASSED.

---

### 03:00 – 08:00 · Dashboard tour (5 min)

**Mostrar en pantalla:**
- Ejecutar `python run.py demo` — arranca uvicorn :8000 + streamlit :8501
- Abrir `http://127.0.0.1:8501` en Chrome/Edge/Firefox

**Acciones en orden:**

1. **Página Resumen (tiempo: 2 min):**
   - Mostrar las 3 visualizaciones Plotly: serie temporal, barra por ataque, donut de riesgo
   - Desplegar el sidebar: URL del backend, Segmento (cambiar Todos → LAN → WLAN), Tipo de ataque (multiselect)
   - Scroll al footer: 4 métricas (`/metrics`) — Tipo, F1, Precision, FPR

2. **Página Alertas (tiempo: 1 min):**
   - Navegar desde el sidebar
   - Mostrar el file_uploader vacío, el selector de segmento, y el mensaje
     de ayuda

3. **Página Historial (tiempo: 2 min):**
   - Navegar desde el sidebar
   - Mostrar los 2 date_inputs (Desde / Hasta), filtro risk_level, paginación
   - Si hay eventos persistidos de sesiones previas, mostrar la tabla coloreada

**Narrativa:**
> "El dashboard es multipágina — Resumen, Alertas, Historial. El contrato
> visual del paper §VI-F está cumplido: tabla coloreada verde/amarillo/naranja/rojo,
> tres visualizaciones Plotly, filtros LAN y WLAN. Arquitectónicamente, el
> dashboard nunca importa el modelo — toda comunicación pasa por la API REST.
> Esto lo enforza un test estático package-wide."

---

### 08:00 – 13:00 · Upload + clasificación + SHAP (5 min)

**Mostrar en pantalla:**

1. **Upload (tiempo: 2 min):**
   - Ir a página Alertas
   - Cambiar sidebar Segmento a "WLAN"
   - Click en file_uploader → seleccionar `data/raw/captures/deauth_80211.pcap`
   - Observar el spinner "Clasificando como segmento WLAN..."
   - Verificar que aparece la tabla coloreada con:
     - `attack_type = Deauth`
     - `risk_level = crítico` (fila roja)
     - `confidence > 0.9`
   - Click "Descargar CSV" → mostrar que el archivo se guarda en Descargas

2. **SHAP (tiempo: 2 min):**
   - Abrir `notebooks/04_evaluation.ipynb` exportado como HTML en el navegador
   - Scroll a la celda `shap.summary_plot` — destacar top-5 features más
     importantes
   - Scroll a un `shap.force_plot` / `waterfall_plot` por clase de ataque

3. **Segment breakdown + cross-dataset (tiempo: 1 min):**
   - Scroll a la sección "Segment Breakdown" del mismo notebook
   - Mostrar la tabla F1 por LAN vs WLAN + gráfico Plotly de barra
   - Scroll a "Cross-dataset Evaluation" — reportar honestamente la
     degradación de métricas en WLAN

**Narrativa:**
> "Aquí está la propuesta de valor: el administrador sube un pcap del
> laboratorio y en pocos segundos ve una alerta crítica de deauth 802.11
> coloreada de rojo. El criterio de color viene de la función pura
> `ids.risk.scorer.score()` — tabla de decisión en `docs/risk_matrix.md`.
> SHAP cuantifica qué features del flujo llevaron al modelo a la decisión.
> El segment breakdown es la contribución académica — el gráfico LAN vs
> WLAN muestra cuánto se degrada el modelo al enfrentarse a tráfico 802.11
> no visto durante el entrenamiento."

---

### 13:00 – 15:00 · Limitaciones + cierre (2 min)

**Mostrar en pantalla:**
- Abrir `docs/limitaciones.md` en el IDE o navegador
- Scroll rápido por las 7 brechas paper-vs-código

**Narrativa (guion literal):**
> "Cierro con honestidad metodológica. El paper se escribió antes del código;
> durante la implementación afloraron 7 brechas que están documentadas aquí
> con un párrafo de reconciliación por cada una: ataques WLAN sin muestras de
> entrenamiento — cuantificadas como contribución; LSTM mencionado y no
> implementado — future work explícito; baseline 94.3% F1 como referencial,
> no replicado exacto; notificaciones limitadas al dashboard sin email/SMS;
> métricas WLAN sobre capturas propias no benchmark público; features RSSI
> y management-frame 802.11 ausentes; y validación en producción fuera de
> scope. El entregable es una pieza de metodología CRISP-DM honesta — no una
> carrera de números. Gracias."

**Cerrar con slide final:** "Gracias — ProyectoRedes — Javier Álvarez 20202020028"

---

## Checklist de grabación

Antes de presionar REC, verificar:

| Ítem | ¿OK? |
|---|---|
| Resolución OBS en 1920x1080 | [ ] |
| FPS = 30 | [ ] |
| Bitrate 5000 kbps | [ ] |
| Formato de salida .mp4 | [ ] |
| Micrófono seleccionado en OBS (NO "Default") | [ ] |
| Niveles de audio entre -12 y -6 dB hablando normal | [ ] |
| Fondo neutro, luz frontal | [ ] |
| Cámara web testeada (si va en PIP) | [ ] |
| Ventanas irrelevantes cerradas (notificaciones Slack/Teams/correo apagadas) | [ ] |
| Modo "No molestar" del SO activado | [ ] |
| `.venv` activo + FastAPI y Streamlit corriendo ANTES de presionar REC | [ ] |
| `data/models/winner.pkl` existe | [ ] |
| `data/raw/captures/deauth_80211.pcap` existe | [ ] |
| Notebook `04_evaluation.ipynb` exportado como HTML | [ ] |
| Test run completo de 2 min sin grabar (verificar audio+video) | [ ] |

---

## Upload / Storage

### Dónde guardar el MP4

1. **Primera opción (preferida):** committearlo en el repo bajo `docs/demo_video.mp4`
   - Requiere: tamaño ≤ 100 MB (límite GitHub sin Git LFS)
   - Si excede 100 MB: comprimir con handbrake a ~720p 24fps
2. **Segunda opción:** Git LFS (si el tamaño está entre 100-500 MB)
   - `git lfs track "*.mp4"` + `.gitattributes` commiteado
3. **Tercera opción:** subir a Google Drive / OneDrive compartido con el docente
   - Link público en `README.md` §Estado del proyecto
   - Permisos: solo lectura para `Octavio Salcedo` (email institucional)

### Compartir con el docente

- Email al docente Octavio José Salcedo Parra con:
  - Subject: "ProyectoRedes — Video backup sustentación — Javier Álvarez 20202020028"
  - Body: link al MP4 + plan de sustentación adjunto (`docs/sustentacion.md`)
  - Enviar **al menos 24 horas antes** de la sustentación (para tener ventana
    si hay que re-grabar)

### Nombrado del archivo

```
proyectoredes_demo_backup_<YYYY-MM-DD>_v<N>.mp4
```

Ejemplo: `proyectoredes_demo_backup_2026-04-25_v1.mp4`

Si hay que re-grabar, incrementar `v1` → `v2` (no sobrescribir el anterior hasta
confirmar que la nueva toma es correcta).

---

## Criterios de calidad (aceptación interna)

El video queda listo cuando:

- [ ] Duración entre 14:30 y 15:30 (buffer ±30s)
- [ ] Audio legible sin picos ni clipping
- [ ] Cada segmento visible y sin cortes abruptos
- [ ] Contraseñas y rutas privadas NO aparecen en pantalla
- [ ] Nombres de compañeros, usuarios de SSH, API keys NO aparecen
- [ ] El `winner.pkl` se carga correctamente en el demo del video
- [ ] El `.pcap` de `deauth_80211` se clasifica como crítico en el video
- [ ] Las 7 brechas de `docs/limitaciones.md` se mencionan
- [ ] Cierre con slide "Gracias" + datos del autor

---

*Este documento es el guion para el backup. NO se graba automáticamente — es
TODO del estudiante. Si cambia el plan de sustentación, actualizar AMBOS
archivos (`sustentacion.md` + `video_script.md`) en el mismo commit.*
