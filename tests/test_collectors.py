from datetime import datetime, timezone
import pytest
from notoryx_range.collectors import Collector, CollectorCapabilities, validate_collector_observation
from notoryx_range.models import Observation

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)

class ExampleCollector:
    capabilities = CollectorCapabilities("example", supports_rssi=True, supports_snr=True)
    def open(self, *, session_id, metadata): self.opened = (session_id, metadata)
    def transmit(self, *, sequence, scheduled_at): return Observation(sequence, scheduled_at, True, latency_ms=12.0, rssi_dbm=-80)
    def close(self): self.closed = True

def test_protocol_contract_accepts_structural_implementation():
    collector = ExampleCollector()
    assert isinstance(collector, Collector)
    collector.open(session_id="s1", metadata={})
    item = collector.transmit(sequence=1, scheduled_at=NOW)
    assert validate_collector_observation(item, expected_sequence=1, scheduled_at=NOW) is item
    collector.close()
    assert collector.closed

def test_capabilities_validate_protocol_and_flags():
    with pytest.raises(ValueError, match="protocol"):
        CollectorCapabilities(" ")
    with pytest.raises(ValueError, match="supports_rssi"):
        CollectorCapabilities("example", supports_rssi=1)

def test_adapter_result_must_match_planned_sequence():
    item = Observation(2, NOW, False)
    with pytest.raises(ValueError, match="sequence"):
        validate_collector_observation(item, expected_sequence=1, scheduled_at=NOW)

def test_adapter_result_cannot_precede_schedule():
    earlier = datetime(2026, 11, 30, tzinfo=timezone.utc)
    item = Observation(1, earlier, False)
    with pytest.raises(ValueError, match="precedes"):
        validate_collector_observation(item, expected_sequence=1, scheduled_at=NOW)

def test_adapter_must_return_observation():
    with pytest.raises(ValueError, match="Observation"):
        validate_collector_observation({"sequence": 1}, expected_sequence=1, scheduled_at=NOW)
