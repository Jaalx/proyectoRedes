"""Generador de .pcap sintético para tests (MODEL-PREP-03).

Produce 1-2 flujos TCP/IP bidireccionales parseables por NFStream y scapy.
Suficiente para test de esquema (columna-a-columna NFStream → CICIDS2017),
NO para test de distribución/ML.

scapy 2.7.0 es pure-Python y funciona en macOS + Linux + Windows sin
dependencias C (a diferencia de nfstream). El fixture se puede invocar en
dev host sin instalar nfstream.
"""
from __future__ import annotations

from pathlib import Path

from scapy.all import Ether, IP, TCP, wrpcap


def generate_synthetic_pcap(path: Path, n_packets: int = 20) -> Path:
    """Genera .pcap con N paquetes TCP/IP bidireccionales entre 10.0.0.1 ↔ 10.0.0.2.

    Los paquetes alternan dirección para formar un flujo bidireccional que
    NFStream aggregará como un único registro con features forward/backward
    no-cero. El payload de 40 bytes garantiza que las estadísticas de
    tamaño (mean/std/max/min) sean distintas de cero.

    Args:
        path: ruta destino del .pcap (se escribe con scapy.wrpcap).
        n_packets: número de paquetes a generar (default 20 → 10 fwd + 10 bwd).

    Returns:
        Path escrito (conveniencia para encadenamiento en tests).
    """
    packets = []
    for i in range(n_packets):
        direction = i % 2
        if direction == 0:
            src_ip, dst_ip = "10.0.0.1", "10.0.0.2"
            src_port, dst_port = 45678, 80
        else:
            src_ip, dst_ip = "10.0.0.2", "10.0.0.1"
            src_port, dst_port = 80, 45678
        pkt = (
            Ether(src="00:11:22:33:44:55", dst="66:77:88:99:aa:bb")
            / IP(src=src_ip, dst=dst_ip)
            / TCP(
                sport=src_port,
                dport=dst_port,
                flags="PA",
                seq=i * 100,
                ack=(i + 1) * 100,
            )
            / ("X" * 40)
        )
        packets.append(pkt)
    wrpcap(str(path), packets)
    return path
