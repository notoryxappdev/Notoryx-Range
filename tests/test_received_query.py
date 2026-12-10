from datetime import datetime, timedelta, timezone
import pytest

from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_query import query_received_packets

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def p(seconds, protocol="meshcore", rssi=-90, snr=None):
    return ReceivedPacket(protocol, NOW + timedelta(seconds=seconds), b"x",
                          sender_id="node", packet_id=seconds, channel=2,
                          rssi_dbm=rssi, snr_db=snr)


def test_query_filters_protocol_channel_time_and_telemetry():
    items = [p(0), p(1, protocol="meshtastic", snr=2), p(2, rssi=None, snr=3)]
    result = query_received_packets(items, protocol="meshcore", channel=2,
                                    received_after=NOW, received_before=NOW+timedelta(seconds=2),
                                    require_snr=True)
    assert result == (items[2],)


def test_query_is_inclusive_at_time_boundaries_and_preserves_order():
    items = [p(2), p(1), p(0)]
    assert query_received_packets(items, received_after=NOW+timedelta(seconds=1),
                                  received_before=NOW+timedelta(seconds=2)) == tuple(items[:2])


def test_query_rejects_naive_or_reversed_time_bounds():
    with pytest.raises(ValueError, match="timezone-aware"):
        query_received_packets([], received_after=datetime(2026, 1, 1))
    with pytest.raises(ValueError, match="later"):
        query_received_packets([], received_after=NOW+timedelta(seconds=1), received_before=NOW)


def test_query_rejects_invalid_records_and_flags():
    with pytest.raises(ValueError, match="item 0"):
        query_received_packets([object()])
    with pytest.raises(ValueError, match="booleans"):
        query_received_packets([], require_rssi=1)
