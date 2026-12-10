from datetime import datetime, timezone
import pytest
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_csv import received_packets_from_csv, received_packets_to_csv
NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
def test_csv_round_trip_preserves_typed_ids_payload_and_metadata():
    source = (ReceivedPacket("meshtastic", NOW, bytes([0,255,44]), sender_id="!node", packet_id=42, rssi_dbm=-111.5, portnum=3, metadata={"note":'comma, quote "x"'}),)
    assert received_packets_from_csv(received_packets_to_csv(source)) == source
def test_missing_values_round_trip():
    p = ReceivedPacket("meshcore", NOW, b"")
    assert received_packets_from_csv(received_packets_to_csv([p])) == (p,)
def test_wrong_header_rejected():
    with pytest.raises(ValueError, match="header"): received_packets_from_csv("wrong\\n")
