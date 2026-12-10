from datetime import datetime, timedelta, timezone
import pytest
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_timeline import summarize_receive_timeline
START = datetime(2026, 12, 6, tzinfo=timezone.utc)
def p(seconds, rssi=None, sender="a", packet_id=1):
    return ReceivedPacket("meshcore", START + timedelta(seconds=seconds), b"x", sender_id=sender, packet_id=packet_id, rssi_dbm=rssi)
def test_buckets_are_half_open_and_keep_empty_intervals_omitted():
    buckets = summarize_receive_timeline([p(0,-100),p(9,-90),p(10,-80),p(31)], starts_at=START, interval=timedelta(seconds=10))
    assert [b.index for b in buckets] == [0,1,3]
    assert [b.packets for b in buckets] == [2,1,1]
    assert buckets[0].median_rssi_dbm == -95
def test_packets_before_start_are_excluded_and_identity_is_explicit():
    buckets = summarize_receive_timeline([p(-1),p(1,sender=None)], starts_at=START, interval=timedelta(seconds=10))
    assert len(buckets) == 1 and buckets[0].packets == 1 and buckets[0].identified_packets == 0
def test_rejects_invalid_window():
    with pytest.raises(ValueError, match="positive"):
        summarize_receive_timeline([], starts_at=START, interval=timedelta(0))
