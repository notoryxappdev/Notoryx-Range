from datetime import datetime, timezone
import pytest

from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_summary import summarize_received_packets

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def p(protocol, sender, packet_id, rssi=None, snr=None):
    return ReceivedPacket(protocol, NOW, b"x", sender_id=sender,
                          packet_id=packet_id, rssi_dbm=rssi, snr_db=snr)


def test_summary_groups_protocols_and_reports_missing_metrics():
    result = summarize_received_packets([
        p("meshcore", "a", 1, -90, 4), p("meshcore", "a", 2, -100),
        p("meshtastic", None, None),
    ])
    assert result.total_packets == 3
    assert result.identified_packets == 2
    assert result.unidentified_packets == 1
    meshcore, meshtastic = result.protocols
    assert meshcore.packets == 2
    assert meshcore.unique_senders == 1
    assert meshcore.median_rssi_dbm == -95
    assert meshcore.median_snr_db == 4
    assert meshtastic.median_rssi_dbm is None


def test_empty_summary_is_explicit_and_deterministic():
    assert summarize_received_packets([]).protocols == ()


def test_summary_rejects_non_packet_values():
    with pytest.raises(ValueError, match="item 0"):
        summarize_received_packets([object()])
