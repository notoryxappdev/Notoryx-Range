"""Conservative duplicate audit for receive-side packet evidence."""
from dataclasses import dataclass
from .received_packets import ReceivedPacket


@dataclass(frozen=True)
class DuplicateGroup:
    protocol: str
    sender_id: int | str
    packet_id: int | str
    first_index: int
    duplicate_indices: tuple[int, ...]
    payload_collision: bool


@dataclass(frozen=True)
class DeduplicationAudit:
    total_packets: int
    packets_with_identity: int
    packets_without_identity: int
    duplicate_packets: int
    groups: tuple[DuplicateGroup, ...]


def audit_received_duplicates(packets: tuple[ReceivedPacket, ...] | list[ReceivedPacket]) -> DeduplicationAudit:
    """Group only explicit protocol+sender+packet IDs; never hash payload heuristically.

    A repeated identity with differing payload bytes is marked as a collision,
    not silently treated as an identical retransmission. Input order is retained.
    """
    if not isinstance(packets, (tuple, list)):
        raise ValueError("packets must be a tuple or list")
    groups: dict[tuple[str, int | str, int | str], list[int]] = {}
    payloads: dict[tuple[str, int | str, int | str], bytes] = {}
    for index, packet in enumerate(packets):
        if not isinstance(packet, ReceivedPacket):
            raise ValueError(f"item {index} must be a ReceivedPacket")
        if packet.sender_id is None or packet.packet_id is None:
            continue
        key = (packet.protocol, packet.sender_id, packet.packet_id)
        groups.setdefault(key, []).append(index)
        payloads.setdefault(key, packet.payload)
    results = []
    for (protocol, sender, packet_id), indexes in groups.items():
        if len(indexes) < 2:
            continue
        first = indexes[0]
        results.append(DuplicateGroup(
            protocol=protocol, sender_id=sender, packet_id=packet_id,
            first_index=first, duplicate_indices=tuple(indexes[1:]),
            payload_collision=any(packets[i].payload != payloads[(protocol, sender, packet_id)] for i in indexes[1:]),
        ))
    duplicate_count = sum(len(group.duplicate_indices) for group in results)
    with_identity = sum(len(indexes) for indexes in groups.values())
    return DeduplicationAudit(
        total_packets=len(packets),
        packets_with_identity=with_identity,
        packets_without_identity=len(packets)-with_identity,
        duplicate_packets=duplicate_count,
        groups=tuple(results),
    )
