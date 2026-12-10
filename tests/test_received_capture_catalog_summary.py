from datetime import datetime, timezone

from notoryx_range.received_capture import ReceivedCapture
from notoryx_range.received_capture_catalog import CaptureCatalog
from notoryx_range.received_capture_catalog_summary import summarize_capture_catalog
from notoryx_range.received_packets import ReceivedPacket

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def test_summary_counts_captures_packets_sources_and_available_telemetry():
    first = ReceivedPacket("meshcore", NOW, b"a", sender_id="node-a", packet_id=1, rssi_dbm=-80)
    second = ReceivedPacket("meshcore", NOW, b"b", snr_db=4.5)
    a = ReceivedCapture("a", "meshcore", NOW, "usb", "14", (first, second))
    b = ReceivedCapture("b", "meshtastic", NOW, "serial", "2", ())
    summary = summarize_capture_catalog(CaptureCatalog.build([a, b]))
    assert summary.capture_count == 2
    assert summary.packet_count == 2
    assert summary.empty_capture_count == 1
    assert summary.protocol_counts == (("meshcore", 1), ("meshtastic", 1))
    assert summary.source_counts == (("serial", 1), ("usb", 1))
    assert summary.packets_with_rssi == 1
    assert summary.packets_with_snr == 1
    assert summary.packets_with_sender_id == 1
    assert summary.packets_with_packet_id == 1


def test_empty_catalog_summary_is_zeroed():
    summary = summarize_capture_catalog(CaptureCatalog(()))
    assert summary.capture_count == 0
    assert summary.packet_count == 0
    assert summary.protocol_counts == ()
    assert summary.packets_with_rssi == 0
