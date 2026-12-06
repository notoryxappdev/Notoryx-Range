from datetime import datetime, timezone
import pytest

from notoryx_range.models import Observation, Session


NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_observation_rejects_naive_timestamp():
    with pytest.raises(ValueError, match="timezone-aware"):
        Observation(1, datetime(2026, 1, 1), True)


def test_observation_rejects_latency_for_failed_delivery():
    with pytest.raises(ValueError, match="unsuccessful"):
        Observation(1, NOW, False, latency_ms=10)


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf")])
def test_observation_rejects_invalid_latency(value):
    with pytest.raises(ValueError):
        Observation(1, NOW, True, latency_ms=value)


def test_session_rejects_duplicate_sequence_numbers():
    item = Observation(1, NOW, False)
    with pytest.raises(ValueError, match="unique"):
        Session("s", "meshcore", NOW, "1", "node", (item, item))


def test_session_rejects_observation_before_session_start():
    earlier = Observation(1, datetime(2025, 12, 31, tzinfo=timezone.utc), False)
    with pytest.raises(ValueError, match="precede"):
        Session("s", "meshcore", NOW, "1", "node", (earlier,))


def test_session_rejects_non_json_metadata():
    with pytest.raises(ValueError, match="JSON-compatible"):
        Observation(1, NOW, True, metadata={"bad": object()})
