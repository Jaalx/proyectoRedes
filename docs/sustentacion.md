# Plan de Sustentación — ProyectoRedes

**Autor:** Javier Álvarez (Código 20202020028)
**Asignatura:** Redes de Comunicaciones III
**Docente:** Octavio José Salcedo Parra
**Universidad Distrital Francisco José de Caldas**
**Última actualización:** 2026-04-19

---

## Duración: 20 minutos (+ 10 min Q&A)

El plan siguiente distribuye 20 minutos de demo efectiva. Se reservan 10 minutos
adicionales para preguntas del jurado. Si en cualquier segmento el sistema falla,
saltar al video de backup (`docs/video_script.md` para referencias) y continuar
con la narrativa.

---

## Checklist pre-demo

Ejecutar **30 minutos antes** de entrar a la sustentación:

| Ítem | Estado esperado | Cómo verificarlo |
|---|---|---|
| Dataset LYCOS descargado | `data/raw/cicids2017/` con ≥1 CSV | `python run.py download-data` o manual |
| Capturas WLAN presentes | `data/raw/captures/deauth_80211.pcap` + `benign_wlan.pcap` | `ls data/raw/captures/` |
| `winner.pkl` committed/presente | `data/models/winner.pkl` existe | `python scripts/export_winner.py` |
| Firewall Windows OK | No popups al arrancar `run.py demo` | `netsh advfirewall firewall show rule name=all | findstr 8000` |
| Red del lab disponible | Dashboard abre `http://127.0.0.1:8501` | `python run.py demo` + navegador |
| Video backup grabado | `docs/demo_video.mp4` existe | ver `docs/video_script.md` |
| Dry-run final verde | `python scripts/qa_dryrun.py` imprime PASSED | CLI |

Si cualquier ítem falla, **ajustar el orden del demo** (ver §Contingencias).

---

## Orden de la demo (20 min)

### Segmento 1 — Install check (1 min)

**Objetivo:** demostrar que la instalación es de 3 comandos sobre un Windows limpio.

**Acciones:**
- Abrir PowerShell pre-iniciado en la carpeta clonada
- Mostrar que `python run.py setup` ya corrió (skip re-run para no perder 5 min)
- Ejecutar `python scripts/qa_dryrun.py` → verificar `=== Dry-run PASSED ===`
- Mencionar los 3 comandos del README: `setup` / `download-data` / `demo`

**Narrativa:**
> El paper fija que el evaluador no debe instalar Docker ni gestores complejos.
> Todo corre con `pip install -r requirements.txt` sobre Python 3.11 estándar del
> lab UD. `python run.py` es el único runner multiplataforma.

---

### Segmento 2 — Tour del Dashboard (5 min)

**Objetivo:** presentar la UI multipágina y los componentes del paper §VI-F.

**Acciones:**
- Ejecutar `python run.py demo` (arranca API :8000 + dashboard :8501 con shutdown limpio en Ctrl+C)
- Abrir `http://127.0.0.1:8501` en el navegador
- **Página Resumen:**
  - Mostrar las 3 visualizaciones Plotly: serie temporal de eventos, barra por tipo de ataque, donut de distribución de riesgo
  - Filtros del sidebar: URL del backend, Segmento (LAN/WLAN/Todos), Tipo de ataque (multiselect)
  - Footer con 4 métricas del modelo (`/metrics` endpoint): Tipo, F1, Precision, FPR
- **Página Alertas:** mostrar el file_uploader vacío esperando input
- **Página Historial:** mostrar la paginación vacía, date_inputs, filtro de risk_level

**Narrativa:**
> La arquitectura Streamlit-consume-FastAPI enforza separación estricta — el
> dashboard jamás importa `ids.inference` (test estático `test_dashboard_package_does_not_import_ids_inference`
> lo gate-ea). Toda comunicación pasa por `dashboard/api_client.py::IDSClient` usando httpx.

---

### Segmento 3 — Upload de .pcap → clasificación en vivo (5 min)

**Objetivo:** ejecutar el happy path del paper §VI-F: upload .pcap → alerta clasificada.

**Acciones:**
- En la página **Alertas**, asegurar sidebar con Segmento = WLAN
- Click en el file_uploader → seleccionar `data/raw/captures/deauth_80211.pcap`
- Observar el `st.spinner('Clasificando como segmento WLAN...')`
- Verificar que aparece una tabla de alertas con:
  - `attack_type = Deauth`
  - `risk_level = crítico` (fila roja por `style_risk_column`)
  - `confidence > 0.9`
- Click en "Descargar CSV" → verificar que el archivo se descarga con nombre `alertas_deauth_80211.pcap.csv`

**Narrativa:**
> Esta es la propuesta de valor del proyecto: el administrador sube un .pcap del
> laboratorio y en pocos segundos ve una lista de alertas clasificadas por tipo
> y nivel de riesgo. El nivel "crítico" para deauth 802.11 viene de la función
> pura `ids.risk.scorer.score()` (tabla en `docs/risk_matrix.md`).

---

### Segmento 4 — SHAP + segment breakdown (5 min)

**Objetivo:** exhibir los diferenciadores académicos: interpretabilidad SHAP y
evaluación segmentada LAN/WLAN.

**Acciones:**
- Abrir `notebooks/04_evaluation.ipynb` exportado como HTML (si no se grabó,
  usar el notebook en Jupyter en modo read-only)
- Mostrar la celda de `shap.summary_plot` global — destacar los top-5 features
  por importancia (`Packet Length Mean`, `Flow Duration`, etc.)
- Mostrar al menos un `shap.force_plot` / `waterfall_plot` por clase de ataque
- Scroll a la sección "Segment Breakdown" — mostrar la tabla comparativa F1 por
  segmento LAN vs WLAN → barra Plotly
- Abrir sección "Cross-dataset Evaluation" — reportar honestamente la
  degradación de métricas al pasar de LAN a capturas WLAN propias

**Narrativa:**
> El paper §VI-E compromete SHAP como diferenciador. Aquí está cumplido:
> `shap.TreeExplainer` sobre el XGBoost ganador. La segmentación LAN/WLAN es la
> contribución académica específica del trabajo — cuantifica la brecha que el
> modelo muestra al enfrentarse a tráfico 802.11 no visto durante el
> entrenamiento.

---

### Segmento 5 — Limitaciones y contribuciones (4 min)

**Objetivo:** cerrar con honestidad metodológica y dejar clara la contribución.

**Acciones:**
- Abrir `docs/limitaciones.md` en el IDE o navegador
- Enumerar las **7 brechas paper-vs-código** con 30s cada una:
  1. Ataques WLAN sin muestras de entrenamiento (contribución)
  2. LSTM mencionado, no implementado (marcado future work)
  3. Baseline 94.3% F1 como referencial, no replicado exacto
  4. Notificaciones limitadas al dashboard (no email/SMS)
  5. Métricas WLAN reportadas sobre capturas propias (no benchmark público)
  6. Features RSSI/management-frame específicas de 802.11 ausentes
  7. Validación en producción fuera de scope (trabajo futuro)
- Mencionar la **contribución académica** explícita: reconciliar CRISP-DM con
  las ausencias estructurales del paper (SMOTE leakage, bugs Engelen 2021,
  capturas WLAN propias del lab UD)

**Narrativa:**
> El paper se escribió antes del código. Durante la implementación afloraron 7
> brechas que no se ocultan — están documentadas en `docs/limitaciones.md` con
> un párrafo de reconciliación por cada una. Esto convierte el entregable en
> una **pieza de metodología honesta** más que en una carrera de números.

---

## Q&A — Preguntas anticipadas

### Q1: "¿No hay data leakage con SMOTE?"

**Respuesta:** No. Phase 3 usa `imblearn.pipeline.Pipeline` (no `sklearn.pipeline.Pipeline`)
y el split 80/20 estratificado sucede ANTES de cualquier `fit_resample`. El gate
está enforced por `test_preprocess_splits.py`. Ver `docs/architecture.md` §"Pipeline
de preparación" para el diagrama.

### Q2: "¿Por qué 94.3% no se reproduce exacto?"

**Respuesta:** Reconciliado en `docs/limitaciones.md §3`. El 94.3% del paper es
un baseline referencial sobre un subset específico de días de CICIDS2017 con
hiperparámetros no públicos. Este proyecto usa LYCOS-IDS2017 (Lanvin 2022 — fork
corregido) y semilla `SEED=42` centralizada — las métricas son reproducibles
bit-a-bit desde el repo, pero NO buscan replicar exactamente el 94.3%.

### Q3: "¿Por qué FPR importa más que accuracy?"

**Respuesta:** En un IDS, un falso positivo cuesta más que un falso negativo en
términos operacionales (fatiga de alertas del SOC). Paper §VI-E explícita el
criterio "mayor F1 con menor FPR", implementado en `ids.evaluation.select_winner`.

### Q4: "¿El modelo funciona con capturas WLAN reales?"

**Respuesta:** El modelo se entrenó solo con LAN (CICIDS2017). La sección
cross-dataset del notebook `04_evaluation.ipynb` reporta honestamente la
degradación al enfrentarse a las capturas propias WLAN del lab UD. Es la
contribución académica del trabajo. Documentado en `docs/limitaciones.md §1`.

### Q5: "¿Por qué Streamlit y no React?"

**Respuesta:** PROJECT.md lo fija explícitamente — curva de aprendizaje y tiempo
de desarrollo acotado. El paper §VI-F menciona dos opciones (React + FastAPI o
Streamlit); se eligió Streamlit por cumplir el mismo contrato visual (tabla
coloreada por riesgo, 3 plots, upload, filtros) con menor complejidad.

### Q6: "¿Cómo se escalaría a producción?"

**Respuesta:** Tres brechas documentadas como future work: (a) ingesta en tiempo
real vs batch (.pcap upload), (b) modelos LSTM / AutoML, (c) validación en
despliegue real con capturas de varios días. Ver `docs/limitaciones.md §7`.

---

## Contingencias

Si durante la demo en vivo algo falla, saltar a la opción correspondiente:

### Wi-Fi del lab falla
→ Usar video backup `docs/demo_video.mp4` (grabado con OBS Studio, 15 min,
  segmentos con timestamps en `docs/video_script.md`).

### FastAPI no arranca (firewall bloquea :8000)
→ Ejecutar `python run.py run --host 127.0.0.1 --port 8080` en loopback
  alternativo. El firewall Windows no debería bloquear loopback, pero si
  aparece el popup elegir "Redes privadas".
→ Si persiste: abrir `notebooks/04_evaluation.ipynb` exportado como HTML y
  narrar sobre las celdas pre-ejecutadas.

### Dashboard Streamlit se cuelga
→ Ctrl+C + re-arranque con `python run.py demo`. Si el re-arranque falla,
  pasar directo al video backup.

### winner.pkl corrupto o ausente
→ Ejecutar `python scripts/export_winner.py --dry-run` para diagnosticar.
→ Si no se puede regenerar en el momento: usar el `MockWinnerBundle` (fallback
  determinístico de Phase 6) — la demo muestra la arquitectura igual, aunque las
  métricas serán sintéticas. Mencionar explícitamente al jurado.

### Pcap fixture perdido
→ Generar uno sintético en el momento: `python -c "from tests.fixtures.pcap_generator import generate_synthetic_pcap; from pathlib import Path; generate_synthetic_pcap(Path('/tmp/sample.pcap'))"`.
→ Subir ese archivo al dashboard (produce 1 flujo LAN benigno, demo de la ruta
  CSV funciona igual).

### Se queda sin tiempo
→ Saltar directamente al Segmento 5 (Limitaciones) — es el cierre académico más
  valioso.

---

## Post-demo

- Commitear cualquier fix de emergencia antes de entregar el acceso al repo al
  jurado.
- Entregar al docente:
  - URL del repo (GitHub privado con acceso al docente)
  - `docs/sustentacion.md` (este documento)
  - `docs/limitaciones.md`
  - `docs/model_metrics.md`
  - `notebooks/04_evaluation.ipynb` exportado como HTML

---

*Este documento reemplaza cualquier guion ad-hoc previo. Si cambia la
duración o el orden, actualizar este archivo en el mismo commit.*
