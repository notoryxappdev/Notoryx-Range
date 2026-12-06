from datetime import datetime, timezone
import pytest

from notoryx_range.collectors import CollectorCapabilities
from notoryx_range.models import Observation
from notoryx_range.plans import PlannedTransmission, TestPlan
from notoryx_range.runner import execute_plan

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def plan(count=2):
    return TestPlan("session-1", "fixture", "1.0", "stationary", NOW,
                    NOW, tuple(PlannedTransmission(i, NOW, 0.0) for i in range(1, count + 1)), {})


class FakeCollector:
    capabilities = CollectorCapabilities("fixture")
    def __init__(self, fail_at=None, bad_sequence=False):
        self.calls = []
        self.fail_at = fail_at
        self.bad_sequence = bad_sequence
    def open(self, *, session_id, metadata):
        self.calls.append(("open", session_id, metadata))
    def transmit(self, *, sequence, scheduled_at):
        self.calls.append(("transmit", sequence))
        if sequence == self.fail_at:
            raise OSError("transport failed")
        return Observation(sequence + (1 if self.bad_sequence else 0), scheduled_at, False)
    def close(self):
        self.calls.append(("close",))


def test_executes_schedule_and_closes_collector():
    collector = FakeCollector()
    results = execute_plan(collector, plan())
    assert [item.sequence for item in results] == [1, 2]
    assert collector.calls[-1] == ("close",)


def test_transmit_error_propagates_and_collector_closes():
    collector = FakeCollector(fail_at=2)
    with pytest.raises(OSError, match="transport failed"):
        execute_plan(collector, plan())
    assert collector.calls[-1] == ("close",)


def test_invalid_adapter_observation_is_rejected_and_closed():
    collector = FakeCollector(bad_sequence=True)
    with pytest.raises(ValueError, match="sequence"):
        execute_plan(collector, plan(1))
    assert collector.calls[-1] == ("close",)


def test_open_failure_does_not_call_close():
    class OpenFailure(FakeCollector):
        def open(self, *, session_id, metadata):
            raise OSError("open failed")
    collector = OpenFailure()
    with pytest.raises(OSError, match="open failed"):
        execute_plan(collector, plan(1))
    assert collector.calls == []
