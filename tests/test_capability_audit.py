from datetime import datetime, timezone
import pytest

from notoryx_range.capability_audit import validate_capability_observation
from notoryx_range.collectors import CollectorCapabilities
from notoryx_range.models import Observation

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def test_supported_telemetry_is_accepted():
    caps = CollectorCapabilities("fixture", supports_rssi=True, supports_snr=True, supports_hops=True)
    item = Observation(1, NOW, True, rssi_dbm=-91, snr_db=4.5, hops=2)
    assert validate_capability_observation(item, caps) is item


def test_missing_telemetry_is_allowed_even_when_supported():
    caps = CollectorCapabilities("fixture", supports_rssi=True, supports_snr=True)
    item = Observation(1, NOW, False)
    assert validate_capability_observation(item, caps) is item


@pytest.mark.parametrize("field_name,kwargs", [
    ("rssi_dbm", {"rssi_dbm": -90}),
    ("snr_db", {"snr_db": 3.0}),
    ("hops", {"hops": 1}),
])
def test_undeclared_telemetry_is_rejected(field_name, kwargs):
    item = Observation(1, NOW, True, **kwargs)
    with pytest.raises(ValueError, match=field_name):
        validate_capability_observation(item, CollectorCapabilities("fixture"))


def test_capabilities_argument_is_validated():
    with pytest.raises(ValueError, match="CollectorCapabilities"):
        validate_capability_observation(Observation(1, NOW, False), None)
