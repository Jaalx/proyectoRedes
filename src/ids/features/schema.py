"""Schema CICIDS2017 + alignment NFStream → CICIDS2017 (DATA-04).

Referencias:
- Sharafaldin 2018 (UNB) — dataset original y orden canónico de 79 columnas
- Engelen et al. WTMC 2021 — 21 features miscalculados (documentados en Phase 2)
- nfstream.org/docs/api — columnas NFStream 6.6 con statistical_analysis=True

El contrato `align_to_cicids_schema(nfstream_df)` aplica rename + derivaciones
aritméticas + fill-zero y retorna DataFrame con las 78 columnas CICIDS2017
(sin Label — lo añade el caller) en el orden canónico.

Guard contra Inf/NaN (PITFALLS §6): cuando denominador == 0 en derivaciones
(Flow Bytes/s, Flow Packets/s, Down/Up Ratio, Average Packet Size, etc.),
el resultado es 0 — NO Inf.

Cualquier cambio a `CICIDS2017_COLUMNS` o `NFSTREAM_TO_CICIDS` debe actualizar
tests + DOC-02 (Limitaciones, Phase 5) en el mismo commit (política análoga a
§9 de `docs/risk_matrix.md`).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ---- Schema canónico CICIDS2017 (79 columnas, orden UNB) --------
# 78 features + Label (última). La feature "Destination Port" es la primera
# post-drop del 5-tuple (Phase 2 `LEAKAGE_FEATURES` elimina Flow ID, Source IP,
# Source Port, Destination IP — el "Destination Port" original se reincorpora
# como feature numérica porque no filtra identidad per-flujo sino servicio).
CICIDS2017_COLUMNS: tuple[str, ...] = (
    "Destination Port",
    "Flow Duration",
    "Total Fwd Packets", "Total Backward Packets",
    "Total Length of Fwd Packets", "Total Length of Bwd Packets",
    "Fwd Packet Length Max", "Fwd Packet Length Min",
    "Fwd Packet Length Mean", "Fwd Packet Length Std",
    "Bwd Packet Length Max", "Bwd Packet Length Min",
    "Bwd Packet Length Mean", "Bwd Packet Length Std",
    "Flow Bytes/s", "Flow Packets/s",
    "Flow IAT Mean", "Flow IAT Std", "Flow IAT Max", "Flow IAT Min",
    "Fwd IAT Total", "Fwd IAT Mean", "Fwd IAT Std",
    "Fwd IAT Max", "Fwd IAT Min",
    "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std",
    "Bwd IAT Max", "Bwd IAT Min",
    "Fwd PSH Flags", "Bwd PSH Flags", "Fwd URG Flags", "Bwd URG Flags",
    "Fwd Header Length", "Bwd Header Length",
    # "Fwd Header Length.1" es columna duplicada (bug CICFlowMeter original UNB);
    # Phase 2 `LEAKAGE_FEATURES` la elimina junto con el 5-tuple. Preservamos la
    # entrada aquí para mantener el contrato de 79 columnas canónicas — los
    # consumidores downstream (notebook 02_preparation.ipynb, Phase 4 training)
    # aplican `drop_leakage_features` para llegar al subset de 71 features + Label.
    "Fwd Header Length.1",
    "Fwd Packets/s", "Bwd Packets/s",
    "Min Packet Length", "Max Packet Length",
    "Packet Length Mean", "Packet Length Std", "Packet Length Variance",
    "FIN Flag Count", "SYN Flag Count", "RST Flag Count",
    "PSH Flag Count", "ACK Flag Count", "URG Flag Count",
    "CWE Flag Count", "ECE Flag Count",
    "Down/Up Ratio", "Average Packet Size",
    "Avg Fwd Segment Size", "Avg Bwd Segment Size",
    "Fwd Avg Bytes/Bulk", "Fwd Avg Packets/Bulk", "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk", "Bwd Avg Packets/Bulk", "Bwd Avg Bulk Rate",
    "Subflow Fwd Packets", "Subflow Fwd Bytes",
    "Subflow Bwd Packets", "Subflow Bwd Bytes",
    "Init_Win_bytes_forward", "Init_Win_bytes_backward",
    "act_data_pkt_fwd", "min_seg_size_forward",
    "Active Mean", "Active Std", "Active Max", "Active Min",
    "Idle Mean", "Idle Std", "Idle Max", "Idle Min",
    "Label",
)

# ---- Rename directo NFStream → CICIDS2017 -----------------------
# Tabla de equivalencias NFStream 6.6 (columnas con `statistical_analysis=True`)
# → etiquetas canónicas CICIDS2017 (Sharafaldin 2018).
#
# Cubre: puertos, duración, conteos direccionales de paquetes/bytes, estadísticas
# de longitud de paquete (min/max/mean/stddev) por dirección y bidireccional,
# inter-arrival times (IAT) por dirección y bidireccional, conteos de flags TCP
# (FIN/SYN/RST/PSH/ACK/URG/CWR/ECE) bidireccionales y direccionales de PSH/URG.
#
# Features CICIDS2017 SIN equivalente NFStream directo → ver `_FILL_ZERO_COLUMNS`
# (se emiten con 0 para preservar el orden canónico y evitar feature-name mismatch
# en el pipeline sklearn — PITFALLS §14).
NFSTREAM_TO_CICIDS: dict[str, str] = {
    "dst_port": "Destination Port",
    "bidirectional_duration_ms": "Flow Duration",
    "src2dst_packets": "Total Fwd Packets",
    "dst2src_packets": "Total Backward Packets",
    "src2dst_bytes": "Total Length of Fwd Packets",
    "dst2src_bytes": "Total Length of Bwd Packets",
    "src2dst_max_ps": "Fwd Packet Length Max",
    "src2dst_min_ps": "Fwd Packet Length Min",
    "src2dst_mean_ps": "Fwd Packet Length Mean",
    "src2dst_stddev_ps": "Fwd Packet Length Std",
    "dst2src_max_ps": "Bwd Packet Length Max",
    "dst2src_min_ps": "Bwd Packet Length Min",
    "dst2src_mean_ps": "Bwd Packet Length Mean",
    "dst2src_stddev_ps": "Bwd Packet Length Std",
    "bidirectional_max_piat_ms": "Flow IAT Max",
    "bidirectional_min_piat_ms": "Flow IAT Min",
    "bidirectional_mean_piat_ms": "Flow IAT Mean",
    "bidirectional_stddev_piat_ms": "Flow IAT Std",
    "src2dst_duration_ms": "Fwd IAT Total",
    "src2dst_max_piat_ms": "Fwd IAT Max",
    "src2dst_min_piat_ms": "Fwd IAT Min",
    "src2dst_mean_piat_ms": "Fwd IAT Mean",
    "src2dst_stddev_piat_ms": "Fwd IAT Std",
    "dst2src_duration_ms": "Bwd IAT Total",
    "dst2src_max_piat_ms": "Bwd IAT Max",
    "dst2src_min_piat_ms": "Bwd IAT Min",
    "dst2src_mean_piat_ms": "Bwd IAT Mean",
    "dst2src_stddev_piat_ms": "Bwd IAT Std",
    "src2dst_psh_packets": "Fwd PSH Flags",
    "dst2src_psh_packets": "Bwd PSH Flags",
    "src2dst_urg_packets": "Fwd URG Flags",
    "dst2src_urg_packets": "Bwd URG Flags",
    "bidirectional_min_ps": "Min Packet Length",
    "bidirectional_max_ps": "Max Packet Length",
    "bidirectional_mean_ps": "Packet Length Mean",
    "bidirectional_stddev_ps": "Packet Length Std",
    "bidirectional_fin_packets": "FIN Flag Count",
    "bidirectional_syn_packets": "SYN Flag Count",
    "bidirectional_rst_packets": "RST Flag Count",
    "bidirectional_psh_packets": "PSH Flag Count",
    "bidirectional_ack_packets": "ACK Flag Count",
    "bidirectional_urg_packets": "URG Flag Count",
    # CICIDS2017 "CWE" es un typo histórico (Sharafaldin 2018) por "CWR"; NFStream
    # usa el nombre correcto `bidirectional_cwr_packets`. Preservamos el typo
    # CICIDS2017 en el destino para compatibilidad estricta del esquema.
    "bidirectional_cwr_packets": "CWE Flag Count",
    "bidirectional_ece_packets": "ECE Flag Count",
}

# ---- Columnas CICIDS2017 sin equivalente NFStream → fill-zero ---
# Documentado como limitación en DOC-02 (Phase 5). Se emiten con 0 para
# preservar el orden canónico y evitar feature-name mismatch (PITFALLS §14).
#
# Headers y bulks: NFStream no expone longitud total de headers ni métricas
# bulk por dirección con `statistical_analysis=True` (sí existen en el extra
# profile L7 que desactivamos con `n_dissections=0`).
# Subflows: CICIDS2017 los deriva con una heurística de idle_timeout — por
# defecto NFStream agrega todo en un único flow; emitimos 0 para todos los
# subflow_* (el valor ≈ Total_* cuando hay un solo flow).
# Init_Win y act_data_pkt_fwd, min_seg_size_forward: Layer-4 details que
# NFStream no extrae por defecto.
# Active/Idle: heurística CICIDS2017 con activity_timeout — sin equivalente
# directo NFStream.
_FILL_ZERO_COLUMNS: tuple[str, ...] = (
    "Fwd Header Length", "Bwd Header Length",
    # "Fwd Header Length.1" es duplicada del bug CICFlowMeter; se emite con 0
    # para preservar el orden canónico de 79 cols y `drop_leakage_features`
    # (Phase 2) la elimina downstream.
    "Fwd Header Length.1",
    "Fwd Avg Bytes/Bulk", "Fwd Avg Packets/Bulk", "Fwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk", "Bwd Avg Packets/Bulk", "Bwd Avg Bulk Rate",
    "Subflow Fwd Packets", "Subflow Fwd Bytes",
    "Subflow Bwd Packets", "Subflow Bwd Bytes",
    "Init_Win_bytes_forward", "Init_Win_bytes_backward",
    "act_data_pkt_fwd", "min_seg_size_forward",
    "Active Mean", "Active Std", "Active Max", "Active Min",
    "Idle Mean", "Idle Std", "Idle Max", "Idle Min",
)


def _safe_divide(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    """División guard: retorna 0 donde denom == 0 (PITFALLS §6 Flow Bytes/s Inf bug).

    Implementación vectorizada con np.where; evita emitir Inf/NaN que rompería
    MinMaxScaler downstream (PITFALLS §6 del research).

    Args:
        numerator: serie numerador.
        denominator: serie denominador (mismo índice que numerator).

    Returns:
        Serie `numerator / denominator` con 0 en las filas donde denom==0.
    """
    return pd.Series(
        np.where(denominator != 0, numerator / denominator.replace(0, 1), 0.0),
        index=numerator.index,
    )


def align_to_cicids_schema(nfstream_df: pd.DataFrame) -> pd.DataFrame:
    """Aplica rename + derivaciones + fill-zero y retorna DataFrame 78 cols.

    Contrato: el output tiene EXACTAMENTE las 78 columnas CICIDS2017 (sin Label)
    en el orden canónico. Label lo añade el caller (notebook o loader).

    Pasos:
    1. Rename NFStream → CICIDS2017 (44 columnas directas, per `NFSTREAM_TO_CICIDS`).
    2. Derivaciones aritméticas (Flow Bytes/s, Flow Packets/s, Down/Up Ratio,
       Average Packet Size, Avg Fwd/Bwd Segment Size, Packet Length Variance)
       con guard contra división por cero via `_safe_divide`.
    3. Fill-zero para features sin equivalente NFStream directo (`_FILL_ZERO_COLUMNS`).
    4. Reordenar al orden canónico (78 cols, sin Label); descartar columnas
       NFStream sin equivalente CICIDS2017 (ids, ips, timestamps).

    Args:
        nfstream_df: DataFrame emitido por `NFStreamer(...).to_pandas()`.

    Returns:
        DataFrame alineado al subset de CICIDS2017 usado para entrenar (78 cols).
    """
    out = nfstream_df.rename(columns=NFSTREAM_TO_CICIDS).copy()

    # ---- Derivaciones (guard contra división por cero) ----------
    if "Flow Duration" in out.columns:
        dur_s = out["Flow Duration"] / 1000.0  # ms → s para *_/s
        if (
            "Total Fwd Packets" in out.columns
            and "Total Backward Packets" in out.columns
            and "Total Length of Fwd Packets" in out.columns
            and "Total Length of Bwd Packets" in out.columns
        ):
            total_bytes = (
                out["Total Length of Fwd Packets"]
                + out["Total Length of Bwd Packets"]
            )
            total_pkts = out["Total Fwd Packets"] + out["Total Backward Packets"]
            out["Flow Bytes/s"] = _safe_divide(total_bytes, dur_s)
            out["Flow Packets/s"] = _safe_divide(total_pkts, dur_s)
            out["Fwd Packets/s"] = _safe_divide(out["Total Fwd Packets"], dur_s)
            out["Bwd Packets/s"] = _safe_divide(
                out["Total Backward Packets"], dur_s
            )
            out["Down/Up Ratio"] = _safe_divide(
                out["Total Backward Packets"], out["Total Fwd Packets"]
            )
            out["Average Packet Size"] = _safe_divide(total_bytes, total_pkts)
            out["Avg Fwd Segment Size"] = _safe_divide(
                out["Total Length of Fwd Packets"], out["Total Fwd Packets"]
            )
            out["Avg Bwd Segment Size"] = _safe_divide(
                out["Total Length of Bwd Packets"], out["Total Backward Packets"]
            )
    if "Packet Length Std" in out.columns:
        out["Packet Length Variance"] = out["Packet Length Std"] ** 2

    # ---- Fill-zero para features sin equivalente NFStream -------
    for col in _FILL_ZERO_COLUMNS:
        if col not in out.columns:
            out[col] = 0

    # ---- Orden canónico (sin Label) -----------------------------
    expected = [c for c in CICIDS2017_COLUMNS if c != "Label"]
    # Cualquier columna no en expected se descarta (ids/ips/timestamps NFStream)
    missing = [c for c in expected if c not in out.columns]
    for col in missing:
        out[col] = 0
    return out[expected]
