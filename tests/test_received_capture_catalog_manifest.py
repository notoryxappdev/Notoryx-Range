import json
from datetime import datetime, timezone

from notoryx_range.received_capture import ReceivedCapture
from notoryx_range.received_capture_catalog import CaptureCatalog
from notoryx_range.received_capture_catalog_manifest import catalog_manifest_to_dict, catalog_manifest_to_json
from notoryx_range.received_packets import ReceivedPacket

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def test_manifest_is_deterministic_and_contains_capture_digests():
    packet = ReceivedPacket("meshcore", NOW, b"payload", sender_id="node-a")
    capture = ReceivedCapture("cap-1", "meshcore", NOW, "usb", "14", (packet,))
    catalog = CaptureCatalog.build([capture])
    first = catalog_manifest_to_json(catalog)
    assert first == catalog_manifest_to_json(catalog)
    value = json.loads(first)
    assert value["schema_version"] == "1.0.0"
    assert value["capture_count"] == 1
    assert value["captures"][0]["packet_count"] == 1
    assert len(value["captures"][0]["sha256"]) == 64


def test_empty_catalog_exports_empty_manifest():
    value = catalog_manifest_to_dict(CaptureCatalog(()))
    assert value == {"schema_version": "1.0.0", "capture_count": 0, "captures": []}
