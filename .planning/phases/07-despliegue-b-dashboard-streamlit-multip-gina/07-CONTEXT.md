# Phase 7: Despliegue B — Dashboard Streamlit Multipágina - Context

**Gathered:** 2026-04-19
**Status:** Ready for planning
**Mode:** Auto-generated (autonomous chain)

<domain>
## Phase Boundary

Frontend multipágina Streamlit que consume la API de Phase 6 exclusivamente vía `httpx` (cliente `api_client.IDSClient`). **Nunca importa `ids.inference` directamente** — anti-pattern que haría el API dead code. Entregables:

1. `dashboard/app.py` — multipágina (Resumen, Alertas, Historial)
2. `dashboard/api_client.py` — wrapper httpx sobre los 4 endpoints
3. Tabla de alertas con nivel de riesgo coloreado (verde/amarillo/naranja/rojo)
4. 3 visualizaciones Plotly: serie temporal, barra por tipo de ataque, donut de distribución de riesgo
5. Filtros: attack_type + segment LAN/WLAN
6. Historial paginado desde `/events`
7. `st.download_button` para CSV
8. `.streamlit/config.toml` con `maxUploadSize=1024` para .pcap grandes

**No entrega:** QA/reproducibility (Phase 8).
</domain>

<decisions>
## Implementation Decisions — Claude's Discretion

### Layout

```
dashboard/
    __init__.py
    app.py                   # Entry point — landing page "Resumen"
    api_client.py            # IDSClient — httpx wrapper
    styling.py               # Risk level color map + CSS injection
    plots.py                 # 3 Plotly figure functions
    pages/
        1_Alertas.py         # Nueva clasificación (upload .pcap / JSON)
        2_Historial.py       # Paginated /events con filtros

.streamlit/
    config.toml              # maxUploadSize=1024
```

### IDSClient wrapper

```python
class IDSClient:
    def __init__(self, base_url="http://127.0.0.1:8000", timeout=30):
        self.client = httpx.Client(base_url=base_url, timeout=timeout)
    def classify(self, flows: list[dict]) -> list[dict]:
        r = self.client.post("/classify", json=flows); r.raise_for_status(); return r.json()
    def upload(self, pcap: bytes, filename: str) -> list[dict]:
        r = self.client.post("/upload", files={"file": (filename, pcap)}); ...
    def events(self, attack_type=None, segment=None, page=1, page_size=50): ...
    def metrics(self) -> dict: ...
```

### Risk level styling

```python
RISK_COLORS = {
    "bajo": "#4CAF50",      # verde
    "medio": "#FFEB3B",     # amarillo
    "alto": "#FF9800",      # naranja
    "crítico": "#F44336",   # rojo
}

def style_risk_column(val):
    return f"background-color: {RISK_COLORS.get(val, '#E0E0E0')}"
```

Aplicado con `st.dataframe(df.style.applymap(style_risk_column, subset=['risk_level']))`.

### Plotly figures

1. **Serie temporal** — eventos por hora, últimos 24h. `px.line(df, x='hour', y='count', color='segment')`
2. **Barra por tipo de ataque** — conteo agregado. `px.bar(df, x='attack_type', y='count', color='attack_type')`
3. **Donut de riesgo** — distribución porcentual. `px.pie(df, values='count', names='risk_level', hole=0.4, color_discrete_map=RISK_COLORS)`

### Filtros

- `st.sidebar.multiselect("Tipo de ataque", options=ATTACK_TYPES)`
- `st.sidebar.radio("Segmento", ["Todos", "LAN", "WLAN"])`
- `st.sidebar.slider("Confianza mínima", 0.0, 1.0, 0.5)`

### Tests

- `tests/test_api_client.py` — mocka httpx, verifica requests y parseo
- `tests/test_dashboard_plots.py` — verifica que las 3 Plotly figures se construyen sin errores
- `tests/test_dashboard_integration.py` — marcado `@skip_if_no_streamlit` (streamlit.testing.v1.AppTest); ejecuta páginas contra API mockeada

### Runtime gates

- `@skip_if_no_streamlit` — tests de página que requieren streamlit
- `@skip_if_no_plotly` — para tests de plots (ya pineado en requirements.txt)

### run.py integration

`python run.py demo` (de Phase 1) ya spawnea ambos procesos:
- uvicorn 127.0.0.1:8000
- streamlit run dashboard/app.py --server.port 8501 --server.address 127.0.0.1

### Cross-platform

- Streamlit funciona idéntico Windows/Mac
- httpx cross-plat
- Plotly cross-plat
- El único gotcha es firewall Windows para port 8501 — ya documentado en README

</decisions>

<canonical_refs>
- REQUIREMENTS.md (DASH-01..06)
- src/ids/api/* (Phase 6 contracts)
- docs/model_metrics.md (leído por /metrics endpoint)
- run.py demo subcommand (Phase 1)
</canonical_refs>

<specifics>
- **Multi-page Streamlit**: usar pattern `pages/` directory (convención oficial)
- **No acceso directo a la DB**: solo vía `/events` endpoint — anti-drift crítico
- **Error handling**: IDSClient convierte httpx.HTTPError a excepciones de dominio (APIConnectionError, APIValidationError)
- **Idioma**: UI 100% en español para evaluador académico
</specifics>

<deferred>
- Autenticación en la UI → fuera de scope (local demo)
- WebSocket streaming de alertas → fuera de scope (batch)
- Mobile layout → Streamlit default responsivo es suficiente
- Theming custom → defaults de Streamlit
</deferred>

---

*Phase: 07-despliegue-b-dashboard-streamlit-multip-gina*
