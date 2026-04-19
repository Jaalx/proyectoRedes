"""FastAPI app (API-02..08) — CRISP-DM Fase 6 Despliegue A.

Endpoints::

    POST /classify   body: ClassifyRequest | list[FlowIn]  → list[AlertOut]
    POST /upload     multipart (.pcap o .csv)              → list[AlertOut]
    GET  /events     paginado + filtros                    → EventsPage
    GET  /metrics    sin params (lee docs/model_metrics.md)→ MetricsOut

Startup (lifespan hook)::

    1. init_db(db_path)   — crea data/ids.db con PRAGMA WAL (idempotente)
    2. _load_winner()     — precalienta el modelo vía lru_cache; API-06 wiring

CORS::

    Permitido SOLO a ``http://127.0.0.1:8501`` (Streamlit dashboard Phase 7).

Bind por defecto::

    uvicorn ids.api.main:app --host 127.0.0.1 --port 8000   # (run.py run)

Anti-drift (paper §VII):
- La API NO implementa scoring/risk/clasificación — delega en
  ``ids.inference.classify_flows`` (fachada única, 06-02).
- La API NO importa streamlit (este módulo tiene que seguir siendo
  ``grep -n 'streamlit' src/ids/api/main.py`` → 0 imports).

Inyección de estado para tests::

    app.state.db_path         # override DB path
    app.state.metrics_path    # override docs/model_metrics.md path

Producción usa ``ids.config.DB_PATH`` y ``docs/model_metrics.md`` relativo
al cwd del proceso uvicorn.
"""
from __future__ import annotations

import io
import logging
import tempfile
from pathlib import Path
from typing import Optional, Union

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ids.api.metrics_parser import parse_model_metrics
from ids.api.schemas import (
    AlertOut,
    ClassifyRequest,
    EventOut,
    EventsPage,
    FlowIn,
    MetricsOut,
)
from ids.inference import AlertRecord, _load_winner, classify_flows

logger = logging.getLogger(__name__)


# ---- App construction -----------------------------------------------

app = FastAPI(
    title="IDS — ProyectoRedes",
    version="0.1.0",
    description=(
        "Sistema inteligente de detección de amenazas LAN/WLAN. "
        "CRISP-DM Fase 6 Despliegue A — backend FastAPI + SQLite. "
        "Fachada única de inferencia: todos los endpoints delegan en "
        "`ids.inference.classify_flows` (anti-drift gate, paper §VII)."
    ),
)

# CORS abierto SOLO al dashboard Streamlit (Phase 7). Producción-like:
# ningún otro origen. Si el dashboard cambia de puerto, sincronizar aquí.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8501"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


# ---- Default paths (override por app.state en tests) ----------------


def _default_db_path() -> Optional[Path]:
    """None → usa ``ids.config.DB_PATH`` (default en ``ids.storage.get_connection``).

    Override vía ``app.state.db_path`` para tests con ``tmp_path``.
    """
    return getattr(app.state, "db_path", None)


def _default_metrics_path() -> Path:
    """docs/model_metrics.md relativo al cwd del servidor.

    Override vía ``app.state.metrics_path`` para tests.
    """
    return getattr(app.state, "metrics_path", Path("docs/model_metrics.md"))


# ---- Startup hook (API-06 wiring) -----------------------------------


@app.on_event("startup")
def _on_startup() -> None:
    """Inicializa DB + precalienta modelo ANTES del primer request.

    - ``init_db()`` es idempotente — crea archivo + esquema WAL si falta.
    - ``_load_winner()`` puebla el ``@lru_cache(maxsize=1)`` — el siguiente
      endpoint que llame ``classify_flows`` NO recarga el modelo (API-06).
    - Si ``_load_winner`` falla (p.ej. winner.pkl corrupto), loggeamos warning
      pero NO crasheamos el startup — la carga lazy en primer request aún
      funcionará y un request posterior podrá reportar el error con contexto.
    """
    from ids.storage import init_db

    db = _default_db_path()
    created = init_db(db)
    logger.info("SQLite ready at %s (PRAGMA journal_mode=WAL)", created)
    try:
        bundle = _load_winner()
        logger.info(
            "Model loaded (type=%s, mock=%s)",
            bundle.get("model_type"),
            bundle.get("is_mock", False),
        )
    except Exception as exc:  # pragma: no cover - ruta defensiva
        logger.warning("Model preload failed (will retry per-request): %s", exc)


# ---- Helpers --------------------------------------------------------


def _record_to_alert_out(rec: AlertRecord) -> AlertOut:
    """Convierte ``AlertRecord`` (dataclass) → ``AlertOut`` (Pydantic)."""
    return AlertOut(
        flow_id=rec.flow_id,
        label=rec.label,
        confidence=rec.confidence,
        attack_type=rec.attack_type,
        segment=rec.segment,
        risk_level=rec.risk_level,
        timestamp=rec.timestamp,
    )


def _flows_to_dataframe(flows: list[FlowIn]) -> pd.DataFrame:
    """list[FlowIn] → DataFrame (conserva extras via ``model_dump()``)."""
    return pd.DataFrame([f.model_dump() for f in flows])


# ---- POST /classify (API-02) ----------------------------------------


@app.post(
    "/classify",
    response_model=list[AlertOut],
    summary="Clasifica un lote de flujos (API-02)",
    responses={
        422: {"description": "Body malformado o segment inválido"},
        500: {"description": "Error en la inferencia"},
    },
)
async def classify_endpoint(
    payload: Union[ClassifyRequest, list[FlowIn]],
) -> list[AlertOut]:
    """Acepta ``{"flows":[...], "segment":"LAN"}`` o ``[...]`` directo.

    El modelo ya está cargado por el startup hook — este endpoint NO lo recarga
    (API-06: ``_load_winner()`` es ``@lru_cache``).
    """
    if isinstance(payload, list):
        flows = payload
        segment = "LAN"
    else:
        flows = payload.flows
        segment = payload.segment

    if len(flows) == 0:
        # Llama classify_flows igual para que el warning del mock se emita
        # (sustentación debe ver la degradación visible incluso en no-op).
        await run_in_threadpool(
            classify_flows,
            pd.DataFrame(),
            persist=False,
            segment=segment,
            source="api:/classify:empty",
        )
        return []

    df = _flows_to_dataframe(flows)
    records = await run_in_threadpool(
        classify_flows,
        df,
        persist=True,
        segment=segment,
        source="api:/classify",
        db_path=_default_db_path(),
    )
    return [_record_to_alert_out(r) for r in records]


# ---- POST /upload (API-03) ------------------------------------------


@app.post(
    "/upload",
    response_model=list[AlertOut],
    summary="Sube .pcap o CSV y clasifica flujos (API-03)",
    responses={
        400: {"description": "Extensión no soportada o CSV malformado"},
        422: {"description": "segment inválido"},
        503: {"description": "Herramienta de extracción no disponible (nfstream)"},
    },
)
async def upload_endpoint(
    file: UploadFile = File(...),
    segment: str = Query("LAN", pattern="^(LAN|WLAN)$"),
) -> list[AlertOut]:
    """Procesa .pcap (via ``ids.features.extract_flows_from_pcap``) o .csv
    (via ``pd.read_csv``). Cualquier otra extensión → 400.

    Gate para dev host sin nfstream: .pcap retorna 503 con mensaje claro
    en lugar de 500 opaco — el operador sabe qué instalar.
    """
    name = (file.filename or "").lower()
    raw = await file.read()

    if name.endswith(".csv"):
        try:
            df = pd.read_csv(io.BytesIO(raw))
        except Exception as exc:
            raise HTTPException(400, detail=f"CSV parse error: {exc}") from exc

    elif name.endswith(".pcap"):
        # nfstream requiere path en disco (no bytes). Escribimos a tmpfile.
        try:
            from ids.features.flow_extractor import extract_flows_from_pcap
        except Exception as exc:
            # Import falló (p.ej. scapy/nfstream roto) — gate 503
            raise HTTPException(
                503,
                detail=(
                    "nfstream no disponible en este host. Instalar en el "
                    "venv del lab UD para procesar .pcap. "
                    f"Detalle: {exc}"
                ),
            ) from exc

        with tempfile.NamedTemporaryFile(suffix=".pcap", delete=False) as tmp:
            tmp.write(raw)
            tmp_path = Path(tmp.name)
        try:
            try:
                df = await run_in_threadpool(extract_flows_from_pcap, tmp_path)
            except ImportError as exc:
                # nfstream no disponible — gate para dev host
                raise HTTPException(
                    503,
                    detail=(
                        "nfstream no disponible en este host. Instalar en el "
                        "venv del lab UD para procesar .pcap. "
                        f"Detalle: {exc}"
                    ),
                ) from exc
        finally:
            try:
                tmp_path.unlink(missing_ok=True)
            except Exception:  # pragma: no cover - cleanup defensivo
                pass

    else:
        raise HTTPException(400, detail=f"extensión no soportada: {name!r}")

    if len(df) == 0:
        return []

    records = await run_in_threadpool(
        classify_flows,
        df,
        persist=True,
        segment=segment,  # type: ignore[arg-type]
        source=f"api:/upload:{name}",
        db_path=_default_db_path(),
    )
    return [_record_to_alert_out(r) for r in records]


# ---- GET /events (API-04) -------------------------------------------


@app.get(
    "/events",
    response_model=EventsPage,
    summary="Historial de eventos paginado con filtros (API-04)",
)
async def events_endpoint(
    attack_type: Optional[str] = Query(None),
    segment: Optional[str] = Query(None, pattern="^(LAN|WLAN)$"),
    risk_level: Optional[str] = Query(
        None, pattern="^(bajo|medio|alto|crítico)$"
    ),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    run_id: Optional[int] = Query(None, ge=1),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=1000),
) -> EventsPage:
    """Lista eventos con 6 filtros opcionales + paginación ``{page, page_size}``.

    ``total_pages = ceil(total / page_size)``; cero si ``total == 0``.
    """
    from ids.storage import count_events, get_connection, list_events

    filters: dict[str, object] = dict(
        attack_type=attack_type,
        segment=segment,
        risk_level=risk_level,
        date_from=date_from,
        date_to=date_to,
        run_id=run_id,
    )

    def _query() -> tuple[list[dict], int]:
        with get_connection(_default_db_path()) as conn:
            rows = list_events(
                conn, page=page, page_size=page_size, **filters  # type: ignore[arg-type]
            )
            total = count_events(conn, **filters)  # type: ignore[arg-type]
        return rows, total

    rows, total = await run_in_threadpool(_query)
    total_pages = (total + page_size - 1) // page_size if total else 0
    return EventsPage(
        items=[EventOut(**r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


# ---- GET /metrics (API-05) ------------------------------------------


@app.get(
    "/metrics",
    response_model=MetricsOut,
    summary="Métricas del modelo ganador (API-05)",
    responses={503: {"description": "docs/model_metrics.md no encontrado"}},
)
async def metrics_endpoint() -> MetricsOut:
    """Lee ``docs/model_metrics.md`` y retorna ``MetricsOut``.

    Tolerante a placeholders ``{WINNER_TYPE}`` — el endpoint responde null en
    lugar de crashear (dev host sin notebook 04_evaluation ejecutado).
    """
    path = _default_metrics_path()
    try:
        data = parse_model_metrics(path)
    except FileNotFoundError as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    return MetricsOut(**data)


# ---- Global exception handler (ErrorOut shape) ----------------------


@app.exception_handler(Exception)
async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
    """Captura excepciones no manejadas → 500 con shape ErrorOut.

    NO captura ``HTTPException`` (FastAPI las maneja con su default handler).
    """
    if isinstance(exc, HTTPException):
        # Delega a FastAPI — no debería alcanzar este handler pero defensivo
        raise exc
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": "internal_server_error", "detail": str(exc)},
    )


__all__ = ["app"]
