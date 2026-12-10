from datetime import datetime, timezone
import json
import pytest

from notoryx_range.received_capture import ReceivedCapture
from notoryx_range.received_capture_catalog import CaptureCatalog
from notoryx_range.received_capture_catalog_manifest import catalog_manifest_to_dict
from notoryx_range.received_capture_manifest_verification import verify_catalog_manifest
from notoryx_range.received_packets import ReceivedPacket

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def catalog(payload=b"raw"):
    packet = ReceivedPacket("meshcore", NOW, payload)
    return CaptureCatalog.build([ReceivedCapture("c1", "meshcore", NOW, "usb", "14", (packet,))])


def test_manifest_verifies_exact_catalog_and_detects_changed_capture():
    manifest = catalog_manifest_to_dict(catalog())
    assert verify_catalog_manifest(manifest, catalog())
    assert not verify_catalog_manifest(manifest, catalog(b"changed"))


def test_manifest_rejects_unsupported_or_malformed_envelope():
    with pytest.raises(ValueError, match="unsupported"):
        verify_catalog_manifest({"schema_version": "2.0.0"}, catalog())
    with pytest.raises(ValueError, match="exactly"):
        verify_catalog_manifest({"schema_version": "1.0.0", "capture_count": 0, "captures": [], "extra": 1}, catalog())


def test_manifest_rejects_duplicate_capture_ids():
    manifest = catalog_manifest_to_dict(catalog())
    manifest["captures"].append(dict(manifest["captures"][0]))
    manifest["capture_count"] = 2
    with pytest.raises(ValueError, match="unique"):
        verify_catalog_manifest(manifest, catalog())


def test_manifest_rejects_wrong_entry_type():
    with pytest.raises(ValueError, match="object"):
        verify_catalog_manifest({"schema_version": "1.0.0", "capture_count": 1, "captures": [None]}, catalog())
