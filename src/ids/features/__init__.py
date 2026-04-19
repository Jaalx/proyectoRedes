"""Submódulo features (CRISP-DM Fase 3).

Helpers testeables para extracción y alineación de features de flujo desde
`.pcap` al esquema canónico CICIDS2017. Consumido por:
- Plan 03-03 (notebook 02_preparation.ipynb + test e2e)
- Phase 6 (API /upload — inferencia sobre .pcap subidos)

API pública re-exportada desde schema, segment, flow_extractor.
"""
from ids.features.flow_extractor import extract_flows_from_pcap
from ids.features.schema import (
    CICIDS2017_COLUMNS,
    NFSTREAM_TO_CICIDS,
    align_to_cicids_schema,
)
from ids.features.segment import add_segment

__all__ = [
    "CICIDS2017_COLUMNS",
    "NFSTREAM_TO_CICIDS",
    "add_segment",
    "align_to_cicids_schema",
    "extract_flows_from_pcap",
]
