from datetime import datetime, timezone
import pytest

from notoryx_range.received_dedup import audit_received_duplicates
from notoryx_range.received_packets import ReceivedPacket

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def packet(payload, *, sender="node", packet_id=7, protocol="meshcore"):
    return ReceivedPacket(protocol, NOW, payload, sender_id=sender, packet_id=packet_id)


def test_audit_groups_only_explicit_identity_and_preserves_order():
    items = [packet(b"a"), packet(b"a"), packet(b"b", packet_id=8),
             packet(b"c", sender=None), packet(b"a", protocol="meshtastic")]
    result = audit_received_duplicates(items)
    assert result.total_packets == 5
    assert result.packets_with_identity == 4
    assert result.packets_without_identity == 1
    assert result.duplicate_packets == 1
    assert result.groups[0].first_index == 0
    assert result.groups[0].duplicate_indices == (1,)
    assert not result.groups[0].payload_collision


def test_same_identity_with_different_payload_is_collision_not_exact_duplicate():
    result = audit_received_duplicates([packet(b"first"), packet(b"changed")])
    assert result.groups[0].payload_collision


def test_same_packet_id_from_different_senders_is_not_duplicate():
    result = audit_received_duplicates([packet(b"x", sender="a"), packet(b"x", sender="b")])
    assert result.duplicate_packets == 0
    assert result.groups == ()


def test_rejects_non_packet_items():
    with pytest.raises(ValueError, match="item 0"):
        audit_received_duplicates([object()])
