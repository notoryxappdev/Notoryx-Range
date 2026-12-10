from datetime import datetime, timezone
import pytest
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_quality import audit_received_quality
NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
def test_audit_counts_missing_evidence_without_estimation():
    packets = [ReceivedPacket("meshcore", NOW, b"x", sender_id="a", packet_id=1, rssi_dbm=-100),
               ReceivedPacket("meshcore", NOW, b"", snr_db=2.0)]
    result = audit_received_quality(packets)
    assert result.total_packets == 2
    assert result.packets_without_sender == 1
    assert result.packets_without_packet_id == 1
    assert result.packets_without_identity == 1
    assert result.packets_without_rssi == 1
    assert result.packets_without_snr == 1
    assert result.packets_with_empty_payload == 1
def test_empty_input_and_invalid_record():
    assert audit_received_quality([]).total_packets == 0
    with pytest.raises(ValueError): audit_received_quality([None])
