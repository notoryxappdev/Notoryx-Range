import json
from pathlib import Path

def test_received_packet_schema_is_versioned_and_strict():
    schema = json.loads(Path("schemas/received-packet.schema.json").read_text())
    assert schema["$schema"].endswith("2020-12/schema")
    assert schema["$id"].endswith("received-packet-1.0.0.schema.json")
    assert schema["required"] == ["protocol", "received_at", "payload_base64"]
    assert schema["additionalProperties"] is False

def test_schema_preserves_unknown_telemetry_as_nullable():
    schema = json.loads(Path("schemas/received-packet.schema.json").read_text())
    assert schema["properties"]["rssi_dbm"]["type"] == ["number", "null"]
    assert schema["properties"]["snr_db"]["type"] == ["number", "null"]
    assert schema["properties"]["payload_base64"]["contentEncoding"] == "base64"
