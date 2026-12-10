from datetime import datetime, timedelta, timezone
import pytest
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_capture import ReceivedCapture, received_capture_from_json, received_capture_to_json
NOW=datetime(2026,12,6,tzinfo=timezone.utc)
def test_capture_json_round_trip_preserves_packet_evidence():
    packet=ReceivedPacket("meshcore",NOW,b"\\x00\\xff",sender_id="node-a",packet_id=7)
    capture=ReceivedCapture("cap-1","meshcore",NOW,"usb-companion","14",(packet,),{"site":"test-range"})
    assert received_capture_from_json(received_capture_to_json(capture)) == capture
def test_capture_rejects_protocol_mismatch_and_early_packet():
    packet=ReceivedPacket("meshtastic",NOW,b"x")
    with pytest.raises(ValueError,match="protocol"):
        ReceivedCapture("cap-1","meshcore",NOW,"adapter","1",(packet,))
    early=ReceivedPacket("meshcore",NOW-timedelta(seconds=1),b"x")
    with pytest.raises(ValueError,match="precede"):
        ReceivedCapture("cap-1","meshcore",NOW,"adapter","1",(early,))
def test_capture_rejects_unknown_schema_version():
    packet=ReceivedPacket("meshcore",NOW,b"x")
    capture=ReceivedCapture("cap-1","meshcore",NOW,"adapter","1",(packet,))
    import json
    value=json.loads(received_capture_to_json(capture)); value["schema_version"]="2.0.0"
    with pytest.raises(ValueError,match="unsupported"):
        received_capture_from_json(json.dumps(value))
