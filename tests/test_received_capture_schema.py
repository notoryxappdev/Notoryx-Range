import json
from pathlib import Path

def test_received_capture_schema_is_versioned_and_strict():
    schema=json.loads(Path("schemas/received-capture.schema.json").read_text())
    assert schema["$id"].endswith("received-capture-1.0.0.schema.json")
    assert schema["properties"]["schema_version"]["const"] == "1.0.0"
    assert schema["additionalProperties"] is False
    assert schema["properties"]["packets"]["items"]["$ref"].endswith("received-packet-1.0.0.schema.json")
