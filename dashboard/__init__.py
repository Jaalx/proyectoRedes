"""Paquete ``dashboard`` — capa de UI Streamlit multipágina.

Marca el directorio como importable para los tests y para ``streamlit run
dashboard/app.py``. El dashboard vive en la raíz del repo (no dentro del
paquete ``ids``) porque la entrega de Phase 7 es una aplicación desplegable
independiente, no un módulo de librería.

Gate arquitectónico DASH-07 (paper §VII): este paquete NUNCA importa
``ids.inference``. Toda comunicación con el backend pasa por HTTP contra
``127.0.0.1:8000`` vía ``dashboard.api_client.IDSClient``.
"""
