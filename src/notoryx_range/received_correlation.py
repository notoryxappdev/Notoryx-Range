"""Explicit identity-based correlation between attempts and received packets."""
from dataclasses import dataclass
from .execution import PacketEvent, PacketState, validate_event_stream
from .received_packets import ReceivedPacket

@dataclass(frozen=True)
class ReceiveCorrelation:
    sequence: int
    identity: tuple[str, int | str, int | str]
    received_indices: tuple[int, ...]
    @property
    def matched(self) -> bool: return bool(self.received_indices)
    @property
    def ambiguous(self) -> bool: return len(self.received_indices) > 1

def correlate_received_packets(events, packets, *, identities):
    """Match attempted sequences using an explicit caller-supplied identity map.

    Identities are (protocol, sender_id, packet_id). Sequence numbers are never
    assumed to equal radio packet IDs. Duplicate receive matches remain visible.
    Timestamps are not compared; no latency or clock synchronization is inferred.
    """
    validated = validate_event_stream(events)
    if not isinstance(packets, (tuple, list)): raise ValueError("packets must be a tuple or list")
    for i, packet in enumerate(packets):
        if not isinstance(packet, ReceivedPacket): raise ValueError(f"packets[{i}] must be a ReceivedPacket")
    if not isinstance(identities, dict): raise ValueError("identities must be a dictionary")
    attempted = {e.sequence for e in validated if e.state in {PacketState.ATTEMPTED, PacketState.DELIVERED, PacketState.FAILED, PacketState.TIMED_OUT}}
    if identities.keys() - attempted: raise ValueError("identities may only be supplied for attempted packet sequences")
    normalized = {}
    for sequence, identity in identities.items():
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1: raise ValueError("identity keys must be positive integer packet sequences")
        if not isinstance(identity, tuple) or len(identity) != 3: raise ValueError(f"identity for sequence {sequence} must be a 3-item tuple")
        protocol, sender_id, packet_id = identity
        if not isinstance(protocol, str) or not protocol.strip(): raise ValueError("identity protocol must be a non-empty string")
        for name, value in (("sender_id", sender_id), ("packet_id", packet_id)):
            if isinstance(value, bool) or not isinstance(value, (int, str)) or (isinstance(value, str) and not value.strip()): raise ValueError(f"identity {name} must be a non-empty string or integer")
        normalized[sequence] = identity
    result = []
    for sequence in sorted(attempted):
        identity = normalized.get(sequence)
        if identity is not None:
            indices = tuple(i for i, p in enumerate(packets) if (p.protocol, p.sender_id, p.packet_id) == identity)
            result.append(ReceiveCorrelation(sequence, identity, indices))
    return tuple(result)
