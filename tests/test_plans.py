from datetime import datetime, timezone
import pytest
from notoryx_range.plans import build_test_plan
from notoryx_range.profiles import TestProfile, reference_profiles

START = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)

def test_stationary_profile_builds_deterministic_schedule():
    profile = reference_profiles()[0]
    metadata = {"device_id": "node-a", "antenna": "stock", "antenna_height_m": 2, "location": "site-a"}
    plan = build_test_plan(profile, metadata, START, "session-1")
    assert plan.target_packets == 120
    assert plan.transmissions[0].sequence == 1
    assert plan.transmissions[0].scheduled_at == START
    assert plan.transmissions[1].offset_seconds == 5
    assert plan.transmissions[-1].offset_seconds == 595
    assert plan.ends_at == START.replace(minute=10)
    assert plan.metadata == metadata

def test_mobile_plan_preserves_profile():
    profile = reference_profiles()[1]
    metadata = {"device_id": "node-a", "antenna": "whip", "route_id": "route-1"}
    plan = build_test_plan(profile, metadata, START, "mobile-1")
    assert plan.test_type == "mobile"
    assert plan.target_packets == 450
    assert profile.gps_sample_interval_seconds == 1.0

def test_plan_rejects_missing_metadata():
    with pytest.raises(ValueError, match="missing required"):
        build_test_plan(reference_profiles()[0], {}, START, "session-1")

def test_plan_rejects_naive_start_time():
    with pytest.raises(ValueError, match="timezone-aware"):
        build_test_plan(reference_profiles()[0], {}, datetime(2026, 1, 1), "session-1")

def test_plan_rejects_schedule_that_exceeds_duration():
    profile = TestProfile("short", "1", "stationary", 10, 5, 4)
    with pytest.raises(ValueError, match="exceed profile duration"):
        build_test_plan(profile, {}, START, "session-1")

def test_plan_requires_session_id():
    metadata = {"device_id": "node-a", "antenna": "stock", "antenna_height_m": 2, "location": "site-a"}
    with pytest.raises(ValueError, match="session_id"):
        build_test_plan(reference_profiles()[0], metadata, START, " ")
