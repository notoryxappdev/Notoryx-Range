from datetime import datetime, timedelta, timezone
import pytest

from notoryx_range.acknowledgments import AckDeadline, AckEvidence, AckOutcome, AckTracker

T0 = datetime(2026, 12, 1, tzinfo=timezone.utc)


def at(ms):
    return T0 + timedelta(milliseconds=ms)


def tracker_with(*deadlines):
    tracker = AckTracker()
    for deadline in deadlines:
        tracker.register(deadline)
    return tracker


def test_ack_before_deadline_is_acknowledged_with_host_latency():
    tracker = tracker_with(AckDeadline(1, b"\x01\x02\x03\x04", T0, 1000))
    resolution = tracker.record(AckEvidence(b"\x01\x02\x03\x04", at(250)))
    assert resolution.outcome is AckOutcome.ACKNOWLEDGED
    assert resolution.latency_ms == 250.0
    assert tracker.pending == ()
    obs = resolution.to_observation(snr_db=4.5)
    assert obs.received and obs.latency_ms == 250.0 and obs.snr_db == 4.5
    assert obs.metadata["latency_source"] == "host_clock"


def test_radio_round_trip_is_preferred_over_host_clock():
    tracker = tracker_with(AckDeadline(1, 7, T0, 1000))
    resolution = tracker.record(AckEvidence(7, at(400), round_trip_ms=310))
    assert resolution.latency_ms == 310.0
    assert resolution.to_observation().metadata["latency_source"] == "radio_round_trip"


def test_negative_ack_is_rejected_not_delivered():
    tracker = tracker_with(AckDeadline(1, 7, T0, 1000))
    resolution = tracker.record(AckEvidence(7, at(100), negative=True, detail="MAX_RETRANSMIT"))
    assert resolution.outcome is AckOutcome.REJECTED
    obs = resolution.to_observation(rssi_dbm=-90)
    assert not obs.received and obs.latency_ms is None and obs.rssi_dbm is None
    assert obs.metadata["ack_detail"] == "MAX_RETRANSMIT"


def test_expire_times_out_only_due_deadlines():
    tracker = tracker_with(AckDeadline(1, 1, T0, 500), AckDeadline(2, 2, T0, 2000))
    expired = tracker.expire(at(500))
    assert [r.sequence for r in expired] == [1]
    assert expired[0].outcome is AckOutcome.TIMED_OUT
    assert expired[0].resolved_at == at(500)
    assert [d.sequence for d in tracker.pending] == [2]


def test_ack_received_after_deadline_is_late_and_times_out():
    tracker = tracker_with(AckDeadline(1, 1, T0, 500))
    resolution = tracker.record(AckEvidence(1, at(501)))
    assert resolution.outcome is AckOutcome.TIMED_OUT
    assert len(tracker.late) == 1
    assert not resolution.to_observation().received


def test_ack_after_expiry_is_late_evidence_only():
    tracker = tracker_with(AckDeadline(1, 1, T0, 500))
    tracker.expire(at(600))
    assert tracker.record(AckEvidence(1, at(700))) is None
    assert len(tracker.late) == 1
    assert tracker.resolution(1).outcome is AckOutcome.TIMED_OUT


def test_duplicate_and_unknown_acks_are_never_counted():
    tracker = tracker_with(AckDeadline(1, 1, T0, 500))
    tracker.record(AckEvidence(1, at(100)))
    assert tracker.record(AckEvidence(1, at(150))) is None
    assert tracker.record(AckEvidence(99, at(150))) is None
    assert len(tracker.duplicates) == 1 and len(tracker.unmatched) == 1


def test_disconnect_classifies_pending_as_disconnected():
    tracker = tracker_with(AckDeadline(1, 1, T0, 500), AckDeadline(2, 2, T0, 500))
    tracker.record(AckEvidence(1, at(10)))
    resolutions = tracker.disconnect(at(20))
    assert [(r.sequence, r.outcome) for r in resolutions] == [(2, AckOutcome.DISCONNECTED)]
    assert resolutions[0].to_observation().metadata["ack_outcome"] == "disconnected"


def test_register_rejects_duplicate_keys_and_sequences():
    tracker = tracker_with(AckDeadline(1, 1, T0, 500))
    with pytest.raises(ValueError, match="ack_key"):
        tracker.register(AckDeadline(2, 1, T0, 500))
    with pytest.raises(ValueError, match="sequence"):
        tracker.register(AckDeadline(1, 2, T0, 500))


@pytest.mark.parametrize("kwargs, match", [
    ({"sequence": 0}, "sequence"),
    ({"ack_key": True}, "ack_key"),
    ({"ack_key": b""}, "ack_key"),
    ({"timeout_ms": 0}, "timeout_ms"),
    ({"timeout_ms": float("inf")}, "timeout_ms"),
    ({"sent_at": datetime(2026, 12, 1)}, "sent_at"),
])
def test_deadline_validation(kwargs, match):
    values = {"sequence": 1, "ack_key": 1, "sent_at": T0, "timeout_ms": 100}
    values.update(kwargs)
    with pytest.raises(ValueError, match=match):
        AckDeadline(**values)


def test_evidence_validation():
    with pytest.raises(ValueError, match="round_trip_ms"):
        AckEvidence(1, T0, round_trip_ms=-1)
    with pytest.raises(ValueError, match="received_at"):
        AckEvidence(1, datetime(2026, 12, 1))
