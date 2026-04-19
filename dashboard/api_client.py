"""Cliente httpx wrapper para el backend FastAPI (DASH-07).

Anti-drift gate (paper §VII): este módulo NUNCA importa ``ids.inference``.
Toda comunicación con el backend pasa por HTTP contra ``127.0.0.1:8000``.
Si este import apareciera, el API REST se convertiría en dead code y la
separación de capas prometida en sustentación colapsaría.

Contratos (fuente de verdad: ``src/ids/api/schemas.py``):

.. code-block:: text

    POST /classify   body: list[dict]  → list[dict]   (AlertOut)
    POST /upload     multipart .pcap   → list[dict]   (AlertOut)
    GET  /events     query filtros     → dict         (EventsPage)
    GET  /metrics    sin params        → dict         (MetricsOut)

Traducción de errores:

- ``httpx.ConnectError`` / ``httpx.ConnectTimeout`` / ``httpx.ReadTimeout``
  → ``APIConnectionError`` con URL en el mensaje.
- ``4xx`` → ``APIValidationError`` con el campo ``detail`` (cuando viene
  en JSON) expuesto en el mensaje.
- ``5xx`` → ``httpx.HTTPStatusError`` (bug del backend; dejamos burbujear
  para que el operador lo vea sin enmascarar).

Los errores ``httpx.HTTPError`` crudos NUNCA cruzan la frontera — la UI
Streamlit catcha solo ``APIConnectionError`` y ``APIValidationError``.
"""
from __future__ import annotations

from typing import Any, Optional

import httpx


class APIConnectionError(RuntimeError):
    """Fallo de red/timeout al contactar la API FastAPI."""


class APIValidationError(RuntimeError):
    """La API respondió con 4xx — payload inválido o filtros malformados."""


class IDSClient:
    """Wrapper thin-layer sobre ``httpx.Client`` para los 4 endpoints Phase 6.

    Args:
        base_url: URL base del backend. Default: ``http://127.0.0.1:8000``
            (coincide con ``run.py demo`` que arranca uvicorn en ese puerto).
        timeout: timeout en segundos por request. .pcap grandes → 30s
            razonable; reduce si el backend está en localhost.
        transport: inyectable para tests (``httpx.MockTransport``).
            Producción lo ignora.

    Usage:

        >>> with IDSClient() as client:
        ...     alerts = client.classify([{"flow_id": "f1"}])
        ...     metrics = client.metrics()
    """

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        timeout: float = 30.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        kwargs: dict[str, Any] = {"base_url": base_url, "timeout": timeout}
        if transport is not None:
            kwargs["transport"] = transport
        self.client = httpx.Client(**kwargs)
        self.base_url = base_url

    # --- context manager: liberación determinista de conexiones -------

    def __enter__(self) -> "IDSClient":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def close(self) -> None:
        self.client.close()

    # --- internal: traducción de errores ------------------------------

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        """Envía request y traduce httpx.HTTPError → excepciones de dominio.

        Errores de red (connect/timeout) → APIConnectionError.
        4xx → APIValidationError con detail.
        5xx → httpx.HTTPStatusError (burbujea; bug del backend).
        """
        try:
            response = self.client.request(method, url, **kwargs)
        except (
            httpx.ConnectError,
            httpx.ConnectTimeout,
            httpx.ReadTimeout,
            httpx.WriteTimeout,
            httpx.PoolTimeout,
        ) as exc:
            raise APIConnectionError(
                f"No se pudo contactar el backend en {self.base_url}{url}: {exc}"
            ) from exc

        if 400 <= response.status_code < 500:
            # FastAPI responde {'detail': str | list[dict]} para 422/400
            detail: Any
            try:
                payload = response.json()
                detail = payload.get("detail", payload) if isinstance(payload, dict) else payload
            except Exception:
                detail = response.text or "(sin cuerpo)"
            raise APIValidationError(
                f"{method} {url} respondió {response.status_code}: {detail}"
            )

        # 5xx → HTTPStatusError (dejamos que burbujee; bug del backend)
        response.raise_for_status()
        return response

    # --- public API: 4 endpoints --------------------------------------

    def classify(self, flows: list[dict]) -> list[dict]:
        """``POST /classify`` — body: ``list[dict]`` → ``list[dict]`` (AlertOut).

        Args:
            flows: lista de flujos con shape ``FlowIn`` (``flow_id`` obligatorio;
                features arbitrarias permitidas).

        Returns:
            Lista de ``AlertOut`` dicts (7 keys: flow_id, label, confidence,
            attack_type, segment, risk_level, timestamp).
        """
        response = self._request("POST", "/classify", json=flows)
        return response.json()

    def upload(self, pcap: bytes, filename: str, segment: str = "LAN") -> list[dict]:
        """``POST /upload`` — multipart .pcap/.csv → ``list[dict]`` (AlertOut).

        Args:
            pcap: bytes del archivo a subir (no se escribe a disco en el
                cliente — se reenvía directo al backend).
            filename: nombre del archivo (el backend infiere el parser por
                la extensión: .pcap → nfstream; .csv → pandas.read_csv).
            segment: ``"LAN"`` o ``"WLAN"`` — query param que etiqueta todas
                las alertas resultantes.

        Returns:
            Lista de ``AlertOut`` dicts.
        """
        response = self._request(
            "POST",
            "/upload",
            files={"file": (filename, pcap)},
            params={"segment": segment},
        )
        return response.json()

    def events(
        self,
        attack_type: Optional[str] = None,
        segment: Optional[str] = None,
        risk_level: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        run_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict:
        """``GET /events`` — filtros + paginación → ``dict`` (EventsPage shape).

        Keys esperadas en el retorno: ``items``, ``total``, ``page``,
        ``page_size``, ``total_pages``. Los filtros ``None`` se omiten del
        query string (el backend los interpreta como "sin filtro").

        Args:
            attack_type: filtra por tipo exacto (``"DoS"``, ``"PortScan"``, ...).
            segment: ``"LAN"`` o ``"WLAN"``.
            risk_level: ``"bajo"`` | ``"medio"`` | ``"alto"`` | ``"crítico"``.
            date_from / date_to: ISO-8601; lexicográficamente comparable.
            run_id: filtra por sesión de inferencia.
            page: 1-indexed (>= 1).
            page_size: 1..1000.

        Returns:
            Dict con 5 keys (items, total, page, page_size, total_pages).
        """
        params: dict[str, Any] = {"page": page, "page_size": page_size}
        for name, value in (
            ("attack_type", attack_type),
            ("segment", segment),
            ("risk_level", risk_level),
            ("date_from", date_from),
            ("date_to", date_to),
            ("run_id", run_id),
        ):
            if value is not None:
                params[name] = value
        response = self._request("GET", "/events", params=params)
        return response.json()

    def metrics(self) -> dict:
        """``GET /metrics`` → ``dict`` (MetricsOut shape).

        Los campos numéricos pueden ser ``None`` si ``docs/model_metrics.md``
        tiene placeholders sin poblar (el notebook 04_evaluation solo corre
        en el venv lab UD). El cliente NO falla — retorna el dict con Nones.

        Returns:
            Dict con keys: winner_type, f1, precision, recall, fpr, accuracy,
            source_path.
        """
        response = self._request("GET", "/metrics")
        return response.json()


__all__ = ["IDSClient", "APIConnectionError", "APIValidationError"]
