"""Schemas Pydantic v2 para API request/response (API-02..05).

Convenciones de diseño:

- **Input schemas** (``FlowIn``): ``model_config = ConfigDict(extra='allow')``
  para aceptar features arbitrarias. CICIDS2017 tiene ~78 columnas; no las
  listamos en el schema porque la fuente de verdad es
  ``bundle['feature_names']`` del modelo entrenado.

- **Output schemas** (``AlertOut``, ``EventOut``): Literals para
  ``segment`` / ``risk_level`` → rechazo automático de valores inválidos al
  serializar. Es defense-in-depth junto al CHECK constraint de
  ``ids.storage.schema`` (06-01) — si el storage deja pasar un typo, Pydantic
  lo rechaza al serializar; si Pydantic deja pasar algo, el CHECK lo rechaza
  al persistir. Dos gates independientes.

- **Timestamps**: ISO-8601 como ``str`` (NO ``datetime``) — evita problemas
  de serialización JSON entre timezones y mantiene paridad con
  ``ids.inference.AlertRecord.timestamp`` y
  ``ids.storage.queries._utcnow_iso``.

- **MetricsOut**: TODOS los campos numéricos son ``Optional[float]`` porque
  ``docs/model_metrics.md`` puede tener placeholders ``{WINNER_TYPE}`` /
  ``{F1_RF}`` sin poblar en dev host (el notebook 04_evaluation solo corre
  en el venv lab UD). El endpoint responde ``null`` en lugar de crashear.

Sincronización triple obligatoria: cualquier cambio a los valores canónicos
(``{"LAN","WLAN"}``, ``{"bajo","medio","alto","crítico"}``) debe tocar:

1. ``src/ids/api/schemas.py`` (este archivo — Literals)
2. ``src/ids/storage/schema.py`` (CHECK constraints)
3. ``src/ids/risk/scorer.py`` (RiskLevel Literal)
4. ``tests/test_api_schemas.py`` (parametrize de casos inválidos)
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---- Input: /classify body ------------------------------------------


class FlowIn(BaseModel):
    """Un flujo de entrada para ``POST /classify``.

    Se permiten features arbitrarias (``extra='allow'``) — no listamos las 78
    columnas CICIDS2017 en el schema. El bundle del modelo (``feature_names``)
    es la fuente de verdad en ``ids.inference.classify_flows``.

    Campos explícitos:
        flow_id: identificador único del flujo (requerido, no vacío).
        src_ip / dst_ip: opcionales — usados para logging y filtros en
            dashboards; no participan en la inferencia (no son features).
    """

    model_config = ConfigDict(extra="allow")

    flow_id: str = Field(..., min_length=1)
    src_ip: Optional[str] = None
    dst_ip: Optional[str] = None


class ClassifyRequest(BaseModel):
    """Wrapper para ``POST /classify``.

    Permite añadir metadata futura (``segment``, futuros ``run_tag``, etc.)
    sin breaking change. ``segment`` controla la etiqueta LAN/WLAN que
    ``classify_flows`` adhiere a todos los ``AlertRecord`` retornados.
    """

    flows: list[FlowIn] = Field(..., min_length=0, max_length=10_000)
    segment: Literal["LAN", "WLAN"] = "LAN"


# ---- Output: /classify + /upload responses --------------------------


class AlertOut(BaseModel):
    """Representación JSON de un ``ids.inference.AlertRecord``.

    Shape idéntica al ``@dataclass(frozen=True) AlertRecord`` — 7 campos.
    Se serializa con ``model_dump()`` para retornar desde los endpoints.
    """

    flow_id: str
    label: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    attack_type: str
    segment: Literal["LAN", "WLAN"]
    risk_level: Literal["bajo", "medio", "alto", "crítico"]
    timestamp: str  # ISO-8601 UTC


# ---- Output: /events page -------------------------------------------


class EventOut(BaseModel):
    """Row de la tabla ``events`` (todos los flujos, incluso benignos).

    A diferencia de ``AlertOut`` (modelo de alerta), ``EventOut`` tiene
    ``risk_level`` y ``attack_type`` ``Optional`` porque:
    - Flujos benignos NO tienen ``risk_level`` (schema SQLite lo permite
      NULL en ``events`` aunque no en ``alerts``).
    - ``attack_type`` puede ser NULL para benignos (no hay ataque que tipificar).
    """

    id: int
    run_id: Optional[int] = None
    timestamp: str
    flow_id: str
    src_ip: Optional[str] = None
    dst_ip: Optional[str] = None
    predicted_class: str
    confidence: float
    attack_type: Optional[str] = None
    segment: Literal["LAN", "WLAN"]
    risk_level: Optional[Literal["bajo", "medio", "alto", "crítico"]] = None


class EventsPage(BaseModel):
    """Respuesta paginada de ``GET /events`` (API-04).

    - ``items``: rows de la página actual (hasta ``page_size``).
    - ``total``: total de filas que matchean filtros (sin paginación).
    - ``page``: página 1-indexed.
    - ``page_size``: límite por página (1..1000).
    - ``total_pages``: ceil(total / page_size); 0 si total=0.
    """

    items: list[EventOut]
    total: int = Field(..., ge=0)
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1, le=1000)
    total_pages: int = Field(..., ge=0)


# ---- Output: /metrics -----------------------------------------------


class MetricsOut(BaseModel):
    """Métricas del modelo ganador leídas de ``docs/model_metrics.md`` (API-05).

    Todos los campos numéricos son ``Optional`` porque el archivo puede tener
    placeholders ``{WINNER_TYPE}``, ``{F1_RF}``, etc. sin poblar (dev host
    sin notebook ejecutado). El endpoint retorna ``null`` en lugar de 500.

    ``source_path`` es obligatorio para trazabilidad — el cliente sabe de qué
    archivo vinieron las métricas (útil en sustentación + debug).
    """

    winner_type: Optional[str] = None
    f1: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    fpr: Optional[float] = None
    accuracy: Optional[float] = None
    source_path: str  # docs/model_metrics.md (para trazabilidad)


# ---- Error shape ----------------------------------------------------


class ErrorOut(BaseModel):
    """Shape consistente para errores (usado por exception handler global)."""

    error: str
    detail: Optional[str] = None


__all__ = [
    "AlertOut",
    "ClassifyRequest",
    "ErrorOut",
    "EventOut",
    "EventsPage",
    "FlowIn",
    "MetricsOut",
]
