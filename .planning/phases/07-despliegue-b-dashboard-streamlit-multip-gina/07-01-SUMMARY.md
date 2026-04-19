---
phase: 07-despliegue-b-dashboard-streamlit-multip-gina
plan: 01
subsystem: dashboard
tags: [streamlit, httpx, plotly, styling, gate:DASH-07, wave-1]
requires:
  - src/ids/api/schemas.py       # Pydantic v2 response shapes (Phase 6 canonical)
  - src/ids/api/main.py          # 4 endpoints FastAPI (Phase 6 canonical)
provides:
  - dashboard/__init__.py         # marca paquete importable
  - dashboard/api_client.py       # IDSClient (httpx wrapper) + 2 exceptions
  - dashboard/styling.py          # RISK_COLORS dict + style_risk_column
  - dashboard/plots.py            # 3 Plotly figure builders
  - tests/test_dashboard_api_client.py
  - tests/test_dashboard_styling.py
  - tests/test_dashboard_plots.py
  - tests/conftest.py             # añade skip_if_no_plotly marker
affects:
  - Fase 7-02 (dashboard/app.py + pages/) consume IDSClient + 3 plots + RISK_COLORS
tech-stack:
  added:
    - plotly==6.7.0 (ya pineado; instalado en venv)
  patterns:
    - "httpx.MockTransport sobre respx (stdlib-friendlier, sin deps adicionales)"
    - "color_discrete_map=RISK_COLORS en risk_donut → paridad visual con tabla Styler"
    - "Empty-first design: None/empty DF → _empty_figure annotation"
    - "Anti-drift gate via test estático line-by-line (patrón 06-02)"
key-files:
  created:
    - dashboard/__init__.py
    - dashboard/api_client.py
    - dashboard/styling.py
    - dashboard/plots.py
    - tests/test_dashboard_api_client.py
    - tests/test_dashboard_styling.py
    - tests/test_dashboard_plots.py
  modified:
    - tests/conftest.py (append skip_if_no_plotly marker; simetría con skip_if_no_shap)
decisions:
  - "httpx.MockTransport en vez de respx: respx añadiría una dep más a requirements-dev.txt por 0 valor neto — MockTransport es stdlib del propio httpx y el handler signature es idéntica en expresividad"
  - "color_discrete_map=RISK_COLORS en risk_donut: garantiza que el sector 'crítico' del donut sea exactamente rojo #F44336, el mismo hex que la celda de la tabla; sin esta paridad la sustentación mostraría inconsistencia visual"
  - "Fallback #E0E0E0 en style_risk_column (no raise): defense-in-depth sobre el CHECK constraint de storage/schema.py — si el cliente recibe datos legacy con typos, se renderiza en gris neutro en vez de crashear la UI completa"
  - "Empty-first design: DataFrames vacíos retornan Figure con annotation 'Sin datos' en vez de raise — primer arranque de la demo (antes de clasificar cualquier pcap) no rompe visualmente"
  - "Case-sensitive style_risk_column ('ALTO' → gris): el contrato canónico de 'bajo'|'medio'|'alto'|'crítico' (minúsculas) es enforced por storage/schema.py; el styling replica ese contrato sin normalización silenciosa"
metrics:
  duration_minutes: ~5.7
  tasks_completed: 2
  files_created: 7
  files_modified: 1
  tests_added: 22
  commits: 4
  completed_date: "2026-04-19"
---

# Phase 7 Plan 01: Dashboard Helpers (api_client + styling + plots) Summary

**One-liner:** 3 módulos puros + 22 tests (`dashboard.{api_client,styling,plots}`) que desacoplan I/O httpx + colores + Plotly de la composición Streamlit, fijando los contratos que 07-02 compondrá sin lógica propia; gate DASH-07 enforced por test estático (grep → 0 imports de `ids.inference`).

## Tasks Completed

| Task | Name                                                        | Commit RED | Commit GREEN | Files                                                                                                                                                                                |
| ---- | ----------------------------------------------------------- | ---------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | IDSClient wrapper httpx + excepciones de dominio + 10 tests | `bac3967`  | `85b70e4`    | `dashboard/__init__.py`, `dashboard/api_client.py`, `tests/test_dashboard_api_client.py`, `tests/conftest.py` (append skip_if_no_plotly)                                              |
| 2    | RISK_COLORS styling + 3 Plotly figures + 12 tests           | `31f455e`  | `d70d958`    | `dashboard/styling.py`, `dashboard/plots.py`, `tests/test_dashboard_styling.py`, `tests/test_dashboard_plots.py`                                                                      |

## Task 1 — IDSClient (DASH-07 gate arquitectónico)

Creó `dashboard/api_client.py` (~165L) con `IDSClient(base_url="http://127.0.0.1:8000", timeout=30.0, transport=None)`:

- **4 métodos públicos** (paridad 1:1 con los endpoints Phase 6):
  - `classify(flows: list[dict]) -> list[dict]` — POST /classify
  - `upload(pcap: bytes, filename: str, segment: str = "LAN") -> list[dict]` — POST /upload multipart + query segment
  - `events(attack_type, segment, risk_level, date_from, date_to, run_id, page=1, page_size=50) -> dict` — GET /events con filtros omitidos si None
  - `metrics() -> dict` — GET /metrics tolera Nones (placeholders `{WINNER_TYPE}`)

- **2 excepciones de dominio**:
  - `APIConnectionError` (extends RuntimeError) — para `httpx.ConnectError|ConnectTimeout|ReadTimeout|WriteTimeout|PoolTimeout`
  - `APIValidationError` — para 4xx con `detail` extraído del JSON body

- **5xx burbujea como `httpx.HTTPStatusError`** intencionalmente — es un bug del backend, no se enmascara.

- **Context manager** (`__enter__`/`__exit__`/`close`) para liberación determinista de pooled connections.

- **Gate DASH-07 enforced** por `test_api_client_does_not_import_ids_inference`: lee el source de `dashboard/api_client.py` línea por línea, ignora comentarios y docstrings (que mencionan legítimamente `ids.inference`), y asserta que ninguna línea de código (no-comentario) empiece por `from ids.inference` o `import ids.inference`. Patrón heredado 1:1 de `tests/test_inference.py::test_classify_flows_does_not_import_fastapi` de 06-02.

### Tests (10/10 passing)

1. `test_classify_posts_flows_and_returns_alerts` — happy path + captura body JSON
2. `test_upload_sends_multipart_pcap_bytes` — multipart con filename + bytes + query `segment=LAN`
3. `test_events_propagates_query_params_exactly` — params omitidos si None (risk_level/date_from/run_id)
4. `test_metrics_returns_full_metrics_dict_with_nones_tolerated` — happy path
5. `test_metrics_tolerates_null_values` — placeholders `{WINNER_TYPE}` → None
6. `test_connect_error_translates_to_domain_exception` — URL en el mensaje de error
7. `test_read_timeout_translates_to_domain_exception` — simetría timeout
8. `test_422_response_translates_to_validation_error` — detail expuesto
9. `test_400_without_detail_still_raises_validation_error` — robust al body en texto plano
10. `test_api_client_does_not_import_ids_inference` — **gate DASH-07** (test estático)

## Task 2 — RISK_COLORS + 3 Plotly figures (DASH-02, DASH-03)

### `dashboard/styling.py`

`RISK_COLORS: dict[str, str]` — 4 keys exactas `{"bajo":"#4CAF50", "medio":"#FFEB3B", "alto":"#FF9800", "crítico":"#F44336"}` (Material Design 500s). Política de sincronización triple obligatoria documentada inline:

1. `src/ids/risk/scorer.py` (Literal RiskLevel)
2. `src/ids/storage/schema.py` (CHECK constraint)
3. `src/ids/api/schemas.py` (Literal risk_level)
4. `dashboard/styling.py` (este archivo)

`style_risk_column(val: Optional[str]) -> str` retorna CSS `"background-color: #<hex>"`. Fallback a `#E0E0E0` (gris) para None, string vacío y valores fuera del conjunto canónico (case-sensitive — `"ALTO"` → gris). Aplicable directo a `pandas.Styler.applymap(style_risk_column, subset=["risk_level"])`.

### `dashboard/plots.py`

3 funciones que aceptan `Optional[pd.DataFrame]` y retornan `plotly.graph_objects.Figure`:

- `timeseries_figure(df)` — `px.line(x="hour", y="count", color="segment")` con `hovermode="x unified"`, título "Eventos por hora (últimas 24h)".
- `attack_type_bar(df)` — `px.bar(x="attack_type", y="count", color="attack_type")` ordenado descendente por count, `showlegend=False` (color por attack_type ya comunica).
- `risk_donut(df)` — `px.pie(hole=0.4, color="risk_level", color_discrete_map=RISK_COLORS)` con `textposition="inside"`, `textinfo="percent+label"`.

Diseño **empty-first**: cada función chequea `df is None or df.empty` y retorna `_empty_figure(message)` con annotation centrada en español ("Sin eventos registrados aún", "Sin ataques detectados", "Sin alertas registradas"). Paridad visual garantizada: `color_discrete_map=RISK_COLORS` hace que el sector "crítico" del donut sea exactamente el mismo `#F44336` que la celda coloreada en la tabla.

### Tests (5 styling + 7 plots = 12/12 passing)

Styling:
1. `test_risk_colors_has_exactly_the_four_canonical_levels` — keys == {bajo,medio,alto,crítico}, len == 4
2. `test_risk_colors_values_are_hex6_uppercase` — regex `^#[0-9A-F]{6}$`
3. `test_risk_colors_semantic_order_green_yellow_orange_red` — hex exactos
4. `test_style_risk_column_returns_css_for_known_level` — 4 niveles → CSS
5. `test_style_risk_column_fallback_for_missing_or_unknown` — None/""/"desconocido"/"ALTO" → #E0E0E0

Plots (bajo `skip_if_no_plotly`):
6. `test_timeseries_figure_with_data_returns_line_figure` — Figure + traces + título español
7. `test_attack_type_bar_with_data_returns_bar_figure` — `data[0].type == "bar"`
8. `test_risk_donut_with_data_is_donut_with_risk_colors_map` — `data[0].type=="pie" + hole==0.4` + paridad RISK_COLORS por label
9. `test_timeseries_figure_empty_returns_figure_with_no_data_annotation`
10. `test_attack_type_bar_empty_returns_figure_with_no_data_annotation`
11. `test_risk_donut_empty_returns_figure_with_no_data_annotation`
12. `test_plots_handle_none_input_without_crash` — defensive None input

## conftest.py Modification

Añadido marker `skip_if_no_plotly` al final de `tests/conftest.py` (post-`skip_if_no_shap`) con `_has_plotly()` helper que captura `Exception` (no solo ImportError) por simetría con `_has_xgboost`/`_has_tensorflow`/`_has_shap`. Aunque plotly está pineado en `requirements.txt`, el marker existe por consistencia y safety-net en dev hosts atípicos.

## Deviations from Plan

None. Plan ejecutado exactamente como escrito. Un par de micro-ajustes:

1. **Tests totales: 22 vs 15 planificados** — El plan estimaba 15 tests mínimos (7 api_client + 4 styling + 4 plots). Ejecuté 22 (10 + 5 + 7) porque:
   - api_client: 3 tests extra para cubrir simetría de errores (`test_read_timeout`, `test_400_without_detail`, `test_metrics_tolerates_null_values`) — adiciones cheap que cubren ramas reales del `_request` helper.
   - styling: 1 test extra (`test_risk_colors_semantic_order_green_yellow_orange_red`) que pinea los hex exactos — protege el contrato visual contra cambios accidentales.
   - plots: 1 test extra (`test_plots_handle_none_input_without_crash`) que verifica el caso defensive `None` (backend caído, DF no construido) en las 3 funciones.

   No son deviations, son adiciones cheap que cubren ramas del código ya escrito por el plan. Zero líneas de código productivo extra vs plan.

2. **No invoqué `gsd-sdk`** — comando no está instalado en PATH en este entorno. Usé `git` directo para commits y construí el SUMMARY a mano siguiendo el template. Actualizaciones de STATE/ROADMAP/REQUIREMENTS se hacen directamente via Edit tool.

## Verification Evidence

### Test suite
```bash
$ /tmp/ids-venv-eda/bin/python -m pytest tests/ -q --tb=no
307 passed, 10 skipped, 29 warnings in 10.01s
```

Baseline pre-plan: 285 passed + 10 skipped (Phase 6 closed). Delta: +22 tests nuevos (10 + 5 + 7), 0 regresiones.

### Gate DASH-07 (grep architectural)
```bash
$ grep -rn "from ids.inference\|import ids.inference" dashboard/
(no output — 0 matches)
```

### Smoke import (7 símbolos públicos)
```bash
$ /tmp/ids-venv-eda/bin/python -c "
from dashboard.api_client import IDSClient, APIConnectionError, APIValidationError
from dashboard.styling import RISK_COLORS, style_risk_column
from dashboard.plots import timeseries_figure, attack_type_bar, risk_donut
print('ok')
"
ok
```

## Artifacts Ready for 07-02 Wave 2

`07-02` (dashboard/app.py + pages/) puede arrancar inmediatamente — los contratos están fijos:

- `IDSClient` expone 4 métodos estables (classify/upload/events/metrics) + 2 excepciones catchables.
- `RISK_COLORS` + `style_risk_column` aplicables directo a `df.style.applymap(style_risk_column, subset=["risk_level"])`.
- `timeseries_figure(df)` / `attack_type_bar(df)` / `risk_donut(df)` aceptan DataFrames + degradan graceful a "Sin datos" si el backend aún no tiene eventos.

La lógica UI (sidebar filtros, multipágina, `st.file_uploader`, `st.download_button`) se compone en 07-02 sin tocar lógica de red ni colores hardcoded.

## Requirements Closed

- [x] **DASH-02** — RISK_COLORS dict (4 colores canónicos) + style_risk_column aplicable a pandas Styler. Cierre completo: la paridad se aprovecha en 07-02 al renderizar `st.dataframe(df.style.applymap(...))`.
- [x] **DASH-03** — 3 visualizaciones Plotly (timeseries, attack type bar, risk donut). Cierre completo API-side: las funciones están listas para `st.plotly_chart(fig, use_container_width=True)`; 07-02 solo compone llamadas.
- [x] **DASH-07** — IDSClient como única superficie de comunicación con el backend; gate enforced por test estático + grep `from ids.inference` → 0.

## Self-Check: PASSED

Files created:
- `FOUND: dashboard/__init__.py`
- `FOUND: dashboard/api_client.py`
- `FOUND: dashboard/styling.py`
- `FOUND: dashboard/plots.py`
- `FOUND: tests/test_dashboard_api_client.py`
- `FOUND: tests/test_dashboard_styling.py`
- `FOUND: tests/test_dashboard_plots.py`

Commits exist in git log:
- `FOUND: bac3967` — test(07-01): add failing tests for IDSClient httpx wrapper
- `FOUND: 85b70e4` — feat(07-01): implement IDSClient httpx wrapper for 4 FastAPI endpoints
- `FOUND: 31f455e` — test(07-01): add failing tests for RISK_COLORS styling + 3 Plotly figures
- `FOUND: d70d958` — feat(07-01): implement RISK_COLORS styling + 3 Plotly figures
