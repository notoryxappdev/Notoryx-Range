from datetime import datetime, timedelta, timezone
import pytest
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_senders import summarize_received_senders
NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
def p(sender, packet_id, seconds=0, rssi=None):
    return ReceivedPacket("meshcore", NOW + timedelta(seconds=seconds), b"x", sender_id=sender, packet_id=packet_id, rssi_dbm=rssi)
def test_groups_by_protocol_and_sender_and_tracks_observed_window():
    result = summarize_received_senders([p("b",1,2,-100),p("a",2,1,-90),p("b",1,3,-80)])
    assert [x.sender_id for x in result] == ["a","b"]
    assert result[1].packets == 2 and result[1].unique_packet_ids == 1
    assert result[1].first_received_at == NOW + timedelta(seconds=2)
    assert result[1].last_received_at == NOW + timedelta(seconds=3)
    assert result[1].median_rssi_dbm == -90
def test_missing_sender_is_kept_as_unknown_group():
    result = summarize_received_senders([p(None, None)])
    assert len(result) == 1 and result[0].sender_id is None and result[0].identified_packets == 0
def test_empty_input_and_invalid_input():
    assert summarize_received_senders([]) == ()
    with pytest.raises(ValueError): summarize_received_senders([object()])
