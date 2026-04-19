# ProyectoRedes — Sistema inteligente de detección de amenazas en LAN/WLAN

## What This Is

Entregable académico para Redes de Comunicaciones III (Universidad Distrital Francisco José de Caldas, docente Octavio José Salcedo Parra). Es una aplicación web que recibe capturas de tráfico de red (.pcap o CSV del dataset CICIDS2017), las procesa con un modelo de Machine Learning entrenado, clasifica cada flujo como benigno o anómalo, asigna un nivel de riesgo (bajo/medio/alto/crítico) y muestra los resultados en un dashboard interactivo. Está pensada como demostración funcional del sistema descrito en el paper IEEE del estudiante — no es un producto comercial.

## Core Value

El administrador de red sube un archivo .pcap del laboratorio y en pocos segundos ve una lista de alertas clasificadas por tipo de ataque y nivel de riesgo, con métricas del modelo documentadas y reproducibles.

## Requirements

### Validated

- **DOC-01** — README en español con install Windows (3 comandos) + macOS/Linux; referencia paper IEEE + docs/risk_matrix.md + docs/capture_procedure.md. *Validado en Phase 1 (01-05) — pendiente dry-run manual en lab UD*

### Active

- [ ] **MODEL-01**: Notebook de exploración (EDA) sobre CICIDS2017 con distribuciones de clases, valores faltantes, correlaciones y selección de features
- [ ] **MODEL-02**: Pipeline de preparación (limpieza, Min-Max, codificación categóricas, SMOTE para balanceo) reproducible desde el notebook
- [ ] **MODEL-03**: Entrenamiento de los 3 algoritmos (Random Forest, XGBoost, Autoencoder) con validación cruzada k=5
- [ ] **MODEL-04**: Comparación documentada en métricas (Precision, Recall, F1, FPR) con selección del mejor modelo según mayor F1 y menor FPR
- [ ] **MODEL-05**: Exportación del modelo ganador a .pkl con su pipeline de inferencia (preprocesamiento + clasificador) empaquetado
- [ ] **DATA-01**: Capturas propias en formato .pcap realizadas en el laboratorio UD (Cisco 2900, Catalyst 2960) para ataques WLAN no cubiertos por CICIDS2017 (deauth 802.11, evil twin)
- [ ] **DATA-02**: Script/notebook que extrae features a nivel de flujo desde archivos .pcap propios (compatible con el espacio de features de CICIDS2017)
- [ ] **API-01**: API REST con FastAPI que expone endpoint para clasificar flujos (individuales o por lote) devolviendo etiqueta, confianza y nivel de riesgo
- [ ] **API-02**: Endpoint que acepta un archivo .pcap o CSV, lo preprocesa y devuelve la lista de alertas clasificadas
- [ ] **API-03**: Persistencia en SQLite de eventos y alertas (timestamp, flujo origen, clasificación, riesgo, tipo de ataque inferido, segmento LAN/WLAN)
- [ ] **DASH-01**: Dashboard Streamlit con carga de archivo, tabla de alertas con nivel de riesgo coloreado y métricas agregadas
- [ ] **DASH-02**: Visualizaciones del dashboard — conteos por tipo de ataque, serie temporal de eventos, distribución de riesgo
- [ ] **DASH-03**: Filtros por tipo de ataque y segmento de red (LAN vs WLAN), con historial navegable de eventos desde SQLite
- [ ] **DOC-02**: Documentación de métricas del modelo, decisiones de diseño y limitaciones conocidas alineada con la estructura CRISP-DM del paper

### Out of Scope

- **Captura de tráfico en vivo desde la web** — El paper indica sniffers externos (tcpdump/Wireshark) que producen .pcap; la web consume esos archivos. Permite reproducibilidad y demo fuera del lab sin permisos root ni modo monitor en el navegador
- **Docker, Kafka, Redis, colas de mensajería** — Restricción explícita: entorno universitario simple; setup debe ser `pip install` + `streamlit run`
- **Frontend en React** — Se eligió Streamlit por simplicidad y menor esfuerzo; suficiente para demo académica
- **Despliegue en producción / hardening de seguridad** — Es entregable académico, no un IDS comercial; se ejecuta localmente
- **Detección de ataques de día cero con LSTM / autoencoders variacionales** — Listado como trabajo futuro en el paper; fuera del alcance de esta entrega
- **Integración con UEBA o telemetría de usuarios** — El paper lo menciona como perspectiva complementaria; no es parte del entregable mínimo
- **Notificaciones externas (email, Slack)** — Las alertas se muestran en el dashboard; no hay push a sistemas externos
- **Multi-modelo en producción (elegir modelo desde la API)** — Se entrega sólo el ganador; los 3 se comparan únicamente en el notebook

## Context

**Origen académico:** El proyecto desarrolla la propuesta del paper IEEE `20202020028_EntregaNo3 (1).pdf` (en la raíz del repositorio). El paper ya está definido en metodología, objetivos y arquitectura; este proyecto es la implementación funcional de esa propuesta.

**Metodología guía:** CRISP-DM (6 fases iterativas) — comprensión del negocio, comprensión de los datos, preparación, modelado, evaluación, despliegue. El roadmap debería respetar este ciclo.

**Dataset principal:** CICIDS2017 (~5.6M registros, 80 features, público). Cubre DoS, port scan, brute force, infiltration, botnets, web attacks — mayormente tráfico cableado (LAN, IEEE 802.3). **No cubre bien los ataques WLAN** específicos del paper (deauth 802.11, evil twin), por lo que se complementa con capturas propias del laboratorio UD.

**Brecha académica que se llena:** Literatura existente se concentra en redes IoT o entornos generalizados; pocos trabajos atienden LAN/WLAN empresariales/académicos con énfasis en el medio inalámbrico. El diferencial del proyecto es combinar CICIDS2017 con tráfico WLAN propio.

**Entorno de demostración:** Laboratorio de redes UD con routers Cisco 2900 (IOS 15.1), switches Catalyst 2960, PCs con Windows. La instalación debe funcionar en ese entorno sin privilegios de administrador del sistema.

**Interpretabilidad:** El paper referencia SHAP como valor añadido; considerar si se incluye en el notebook de evaluación (ayuda a sustentación académica).

## Constraints

- **Stack**: Python 3.11, FastAPI, Scikit-learn, XGBoost, pandas, numpy, Streamlit, SQLite — Decidido por el estudiante; balance entre herramientas estándar ML y simplicidad de despliegue
- **Setup**: Debe correr con `pip install -r requirements.txt` y `streamlit run app.py` — Los evaluadores no instalarán Docker ni gestores complejos
- **Sin infraestructura adicional**: No Docker, Kafka, Redis, Celery — Restricción explícita del autor; entorno universitario
- **Timeline**: Entrega final del semestre — Define fecha límite dura; prioriza ruta crítica (notebook → modelo exportado → API → dashboard)
- **Frontend**: Streamlit (no React) — Elegido sobre las dos opciones del paper por tiempo y curva de aprendizaje
- **Ingesta**: Batch (upload de .pcap o CSV) — Primary path; reconciliado con la arquitectura del paper donde los sniffers son externos
- **Dataset**: CICIDS2017 + capturas propias del lab UD — Primary es el dataset público; capturas propias cubren brecha WLAN
- **Documentación**: Repositorio ya contiene el paper IEEE como PDF en la raíz — No sobrescribir ni modificar ese archivo
- **Idioma**: Documentación, README y UI en español — Audiencia académica colombiana

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Streamlit en lugar de React | Reduce esfuerzo frontend, suficiente para demo académica, interpretación nativa de pandas | — Pendiente |
| Batch-first (upload de archivos) en lugar de captura en vivo | Reconcilia la arquitectura del paper (sniffers producen .pcap externamente) con simplicidad y reproducibilidad de demo | — Pendiente |
| Entrenar los 3 algoritmos, entregar el mejor | CRISP-DM Fase 5 exige comparación; solo el ganador se exporta a .pkl | — Pendiente |
| Complementar CICIDS2017 con capturas propias | CICIDS2017 no cubre deauth 802.11 ni evil twin; capturas propias del lab UD sí | — Pendiente |
| FastAPI sobre Flask | Documentación automática (OpenAPI), validación Pydantic, soporte async — tomar ventaja académica | — Pendiente |
| SQLite para logs de alertas | Cero configuración, archivo único, suficiente para auditoría de eventos en una demo | — Pendiente |
| Mantener el paper PDF como fuente de verdad del diseño | Ya fue entregado y evaluado; el código debe alinearse con lo escrito en él | — Pendiente |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-19 — Phase 1 complete (scaffolding + risk scorer + dataset script + captura procedure + README); 3 operator gates pending (Windows lab dry-run, LYCOS download/hash pin, WLAN physical capture)*
