from datetime import datetime, timezone
import pytest
from notoryx_range.execution import PacketEvent, PacketState
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_correlation import correlate_received_packets
NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
def events(): return (PacketEvent(7, PacketState.PLANNED, NOW), PacketEvent(7, PacketState.ATTEMPTED, NOW))
def packet(packet_id=99): return ReceivedPacket("meshcore", NOW, b"x", sender_id="node-a", packet_id=packet_id)
def test_explicit_identity_match():
    r = correlate_received_packets(events(), [packet()], identities={7: ("meshcore", "node-a", 99)})
    assert r[0].received_indices == (0,) and r[0].matched and not r[0].ambiguous
def test_unmatched_and_ambiguous_are_preserved():
    missing = correlate_received_packets(events(), [], identities={7: ("meshcore", "node-a", 99)})
    dup = correlate_received_packets(events(), [packet(), packet()], identities={7: ("meshcore", "node-a", 99)})
    assert not missing[0].matched and dup[0].received_indices == (0, 1) and dup[0].ambiguous
def test_never_guesses_sequence_as_packet_id():
    r = correlate_received_packets(events(), [packet(7)], identities={7: ("meshcore", "node-a", 99)})
    assert not r[0].matched
def test_rejects_mapping_for_unattempted_sequence():
    with pytest.raises(ValueError, match="attempted"):
        correlate_received_packets((PacketEvent(7, PacketState.PLANNED, NOW),), [], identities={7: ("meshcore", "node-a", 99)})
