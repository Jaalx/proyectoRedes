#!/usr/bin/env python
"""Validador de capturas WLAN.

Verifica sobre un archivo .pcap que:
  1. Es un pcap parseable por scapy.
  2. Contiene frames 802.11 (dot11 layer).
  3. (Si --mode attack) contiene >=1 deauth frame
     (subtype 0x000c en management frames).
  4. (Si --mode benign) contiene 0 deauth frames (opcional — pasa con advertencia
     si aparece 1, pero señala).

Uso:
    python scripts/verify_capture.py data/raw/captures/deauth_80211.pcap --mode attack
    python scripts/verify_capture.py data/raw/captures/benign_wlan.pcap --mode benign

Dependencias: scapy==2.7.0 (ya en requirements.txt de PLAN-01).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable


def _load_scapy():
    """Importación diferida para permitir tests sin scapy instalado."""
    from scapy.all import Dot11, Dot11Deauth, rdpcap  # type: ignore
    return Dot11, Dot11Deauth, rdpcap


def has_80211_frames(packets: Iterable) -> bool:
    """True si al menos un paquete tiene capa Dot11."""
    Dot11, _, _ = _load_scapy()
    for pkt in packets:
        if pkt.haslayer(Dot11):
            return True
    return False


def count_deauth_frames(packets: Iterable) -> int:
    """Cuenta frames con subtype deauth (0x000c en management frames)."""
    Dot11, Dot11Deauth, _ = _load_scapy()
    total = 0
    for pkt in packets:
        if pkt.haslayer(Dot11Deauth):
            total += 1
            continue
        # Fallback: inspeccionar type/subtype cuando Dot11Deauth no dissects
        if pkt.haslayer(Dot11):
            dot11 = pkt.getlayer(Dot11)
            # type=0 (management), subtype=12 (0x000c deauth)
            if getattr(dot11, "type", None) == 0 and getattr(dot11, "subtype", None) == 12:
                total += 1
    return total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Valida un .pcap de captura WLAN (DATA-02)",
    )
    parser.add_argument("pcap", type=Path, help="Ruta al archivo .pcap a validar")
    parser.add_argument(
        "--mode",
        choices=("attack", "benign", "any"),
        default="any",
        help="attack: requiere >=1 deauth frame; benign: idealmente 0; any: solo valida 802.11",
    )
    args = parser.parse_args(argv)

    if not args.pcap.exists():
        print(f"[FAIL] archivo no existe: {args.pcap}")
        return 1

    _, _, rdpcap = _load_scapy()
    try:
        packets = list(rdpcap(str(args.pcap)))
    except Exception as e:
        print(f"[FAIL] no se pudo leer pcap: {e}")
        return 1

    if not packets:
        print(f"[FAIL] pcap vacío: {args.pcap}")
        return 1

    if not has_80211_frames(packets):
        print(f"[FAIL] {args.pcap} NO contiene frames 802.11. ¿Capturado sin modo monitor?")
        return 1

    deauth_n = count_deauth_frames(packets)
    print(f"[INFO] total paquetes: {len(packets)}, deauth frames: {deauth_n}")

    if args.mode == "attack":
        if deauth_n < 1:
            print(f"[FAIL] modo=attack requiere >=1 deauth frame; encontrados {deauth_n}.")
            print("       Posibles causas: 802.11w MFP activo en AP, canal equivocado, cliente no asociado.")
            return 1
        print(f"[OK] deauth frames: {deauth_n} (>=1 requerido).")
        return 0

    if args.mode == "benign":
        if deauth_n > 0:
            print(f"[WARN] modo=benign detectó {deauth_n} deauth frames — la captura puede estar contaminada.")
            # No fallar; solo advertir.
        print(f"[OK] pcap con {len(packets)} frames 802.11; {deauth_n} deauth frames.")
        return 0

    # mode == any
    print(f"[OK] pcap parseable con {len(packets)} frames 802.11.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
