from datetime import datetime, timezone

from notoryx_range.analysis import summarize
from notoryx_range.models import Observation, Session


def make_session(observations):
    return Session(
        "analysis", "meshtastic", datetime(2026, 1, 1, tzinfo=timezone.utc),
        "1", "node-a", tuple(observations),
    )


def test_summary_reports_delivery_loss_and_latency_percentiles():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    session = make_session([
        Observation(1, start, True, 10, rssi_dbm=-90, snr_db=4, hops=1),
        Observation(2, start, False),
        Observation(3, start, True, 30, rssi_dbm=-80, snr_db=6, hops=3),
    ])
    result = summarize(session)
    assert result.sent == 3
    assert result.received == 2
    assert result.delivery_ratio == 2 / 3
    assert result.packet_loss_ratio == 1 / 3
    assert result.latency_median_ms == 20
    assert result.latency_p95_ms == 29
    assert result.rssi_median_dbm == -85
    assert result.snr_median_db == 5
    assert result.hops_median == 2


def test_empty_session_has_unavailable_metrics_not_fabricated_zeros():
    result = summarize(make_session([]))
    assert result.sent == 0
    assert result.delivery_ratio == 0
    assert result.packet_loss_ratio == 0
    assert result.latency_median_ms is None
    assert result.latency_p95_ms is None
    assert result.rssi_median_dbm is None
