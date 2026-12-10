from datetime import datetime, timedelta, timezone
import pytest

from notoryx_range.received_capture import ReceivedCapture
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_capture_catalog import CaptureCatalog

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def capture(capture_id, offset=0, protocol="meshcore", source="usb"):
    started = NOW + timedelta(minutes=offset)
    packet = ReceivedPacket(protocol, started, b"evidence")
    return ReceivedCapture(capture_id, protocol, started, source, "1", (packet,))


def test_catalog_sorts_stably_and_looks_up_by_id():
    catalog = CaptureCatalog.build([capture("b", 2), capture("a"), capture("c", 2)])
    assert [item.capture_id for item in catalog.captures] == ["a", "b", "c"]
    assert catalog.by_id("b") == capture("b", 2)
    assert catalog.by_id("missing") is None


def test_catalog_filters_protocol_source_and_inclusive_time_bounds():
    catalog = CaptureCatalog.build([
        capture("a"), capture("b", 1), capture("c", 2, "meshtastic", "serial")
    ])
    found = catalog.filter(protocol="MESHCORE", source="usb", started_after=NOW, started_before=NOW + timedelta(minutes=1))
    assert [item.capture_id for item in found] == ["a", "b"]


def test_catalog_rejects_duplicate_capture_ids():
    with pytest.raises(ValueError, match="unique"):
        CaptureCatalog.build([capture("same"), capture("same", 1)])


def test_catalog_rejects_naive_bounds_and_reversed_range():
    catalog = CaptureCatalog.build([capture("a")])
    with pytest.raises(ValueError, match="timezone-aware"):
        catalog.filter(started_after=datetime(2026, 1, 1))
    with pytest.raises(ValueError, match="later"):
        catalog.filter(started_after=NOW + timedelta(days=1), started_before=NOW)


def test_catalog_rejects_non_capture_items():
    with pytest.raises(ValueError, match="ReceivedCapture"):
        CaptureCatalog((object(),))
