from datetime import datetime, timezone
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_report import received_markdown_report
NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)
def test_report_contains_evidence_boundaries():
    report = received_markdown_report([ReceivedPacket("meshcore", NOW, b"x", sender_id="a", packet_id=1, rssi_dbm=-100)])
    assert "Total receive records: 1" in report and "Median RSSI (dBm)" in report
    assert "not transmission attempts or delivery ratios" in report and "one-way latency" in report
def test_empty_report_is_explicit():
    report = received_markdown_report([])
    assert "Total receive records: 0" in report and "| n/a | 0 |" in report
