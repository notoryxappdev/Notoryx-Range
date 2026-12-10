"""Descriptive rollups for a received capture catalog."""
from dataclasses import dataclass
from collections import Counter

from .received_capture_catalog import CaptureCatalog


@dataclass(frozen=True)
class CaptureCatalogSummary:
    capture_count: int
    packet_count: int
    empty_capture_count: int
    protocol_counts: tuple[tuple[str, int], ...]
    source_counts: tuple[tuple[str, int], ...]
    packets_with_rssi: int
    packets_with_snr: int
    packets_with_sender_id: int
    packets_with_packet_id: int


def summarize_capture_catalog(catalog: CaptureCatalog) -> CaptureCatalogSummary:
    """Count recorded evidence and telemetry availability without scoring it."""
    if not isinstance(catalog, CaptureCatalog):
        raise ValueError("catalog must be a CaptureCatalog")
    protocols = Counter(item.protocol for item in catalog.captures)
    sources = Counter(item.source for item in catalog.captures)
    packets = [packet for capture in catalog.captures for packet in capture.packets]
    return CaptureCatalogSummary(
        capture_count=len(catalog.captures),
        packet_count=len(packets),
        empty_capture_count=sum(not capture.packets for capture in catalog.captures),
        protocol_counts=tuple(sorted(protocols.items())),
        source_counts=tuple(sorted(sources.items())),
        packets_with_rssi=sum(packet.rssi_dbm is not None for packet in packets),
        packets_with_snr=sum(packet.snr_db is not None for packet in packets),
        packets_with_sender_id=sum(packet.sender_id is not None for packet in packets),
        packets_with_packet_id=sum(packet.packet_id is not None for packet in packets),
    )
