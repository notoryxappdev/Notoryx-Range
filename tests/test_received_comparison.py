from datetime import datetime, timezone
import pytest
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_capture import ReceivedCapture
from notoryx_range.received_comparison import compare_received_captures
NOW=datetime(2026,12,6,tzinfo=timezone.utc)
def capture(cid,protocol,packets):
    return ReceivedCapture(cid,protocol,NOW,"adapter","1",tuple(packets))
def test_comparison_reports_observed_deltas_only():
    a=capture("a","meshcore",[ReceivedPacket("meshcore",NOW,b"a",sender_id="n",packet_id=1,rssi_dbm=-110,snr_db=1)])
    b=capture("b","meshcore",[ReceivedPacket("meshcore",NOW,b"b",sender_id="n",packet_id=2,rssi_dbm=-100,snr_db=3),ReceivedPacket("meshcore",NOW,b"c")])
    result=compare_received_captures(a,b)
    assert result.packet_count_delta == 1
    assert result.after_identified_packets == 1
    assert result.median_rssi_delta_db == 10
    assert result.median_snr_delta_db == 2
def test_missing_metrics_remain_unavailable():
    a=capture("a","meshcore",[])
    b=capture("b","meshcore",[ReceivedPacket("meshcore",NOW,b"x")])
    result=compare_received_captures(a,b)
    assert result.median_rssi_delta_db is None and result.median_snr_delta_db is None
def test_rejects_cross_protocol_comparison():
    a=capture("a","meshcore",[])
    b=capture("b","meshtastic",[])
    with pytest.raises(ValueError,match="same protocol"): compare_received_captures(a,b)
