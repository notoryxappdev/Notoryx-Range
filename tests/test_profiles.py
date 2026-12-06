import pytest

from notoryx_range.profiles import (
    TestProfile,
    profile_to_json,
    reference_profiles,
    validate_profile_metadata,
)


def test_reference_profiles_cover_all_test_types():
    profiles = reference_profiles()
    assert {profile.test_type for profile in profiles} == {
        "stationary", "mobile", "point_to_point"
    }
    assert len({profile.profile_id for profile in profiles}) == 3


def test_mobile_profile_requires_gps_interval():
    with pytest.raises(ValueError, match="GPS"):
        TestProfile("moving", "1.0.0", "mobile", 60, 2.0, 30)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"duration_seconds": 0},
        {"packet_interval_seconds": 0},
        {"packet_interval_seconds": float("nan")},
        {"target_packets": 0},
    ],
)
def test_profile_rejects_invalid_test_limits(kwargs):
    values = {
        "profile_id": "baseline",
        "version": "1.0.0",
        "test_type": "stationary",
        "duration_seconds": 60,
        "packet_interval_seconds": 2.0,
        "target_packets": 30,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        TestProfile(**values)


def test_metadata_validation_reports_missing_fields_only():
    profile = reference_profiles()[0]
    assert validate_profile_metadata(profile, {"device_id": "node-a"}) == (
        "antenna", "antenna_height_m", "location"
    )
    assert validate_profile_metadata(profile, {
        "device_id": "node-a",
        "antenna": "omni",
        "antenna_height_m": 2,
        "location": "test-site",
    }) == ()


def test_profile_json_is_stable_and_uses_array_for_required_metadata():
    value = profile_to_json(reference_profiles()[0])
    assert '"profile_id": "stationary-baseline"' in value
    assert '"required_metadata": [' in value
