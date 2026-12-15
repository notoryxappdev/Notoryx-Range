from datetime import datetime, timedelta, timezone
import pytest

from notoryx_range.collector_errors import CollectorDisconnected, CollectorError, CollectorTimeout
from notoryx_range.collectors import Collector
from notoryx_range.meshcore_collector import MeshCoreCollector, USBFrameTransport
from notoryx_range.meshcore_protocol import (
    parse_device_info, parse_message_sent, parse_self_info, parse_send_confirmed,
    send_text_message_command,
)
from notoryx_range.plans import PlannedTransmission, TestPlan as RangePlan
from notoryx_range.runner import execute_plan

T0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
PREFIX = bytes.fromhex("a1b2c3d4e5f6")
TAG = bytes.fromhex("0badc0de")


class Clock:
    def __init__(self):
        self.t = T0

    def now(self):
        return self.t

    def advance(self, seconds):
        self.t += timedelta(seconds=seconds)


def device_info(version=b"v1.12.0"):
    frame = bytearray(82)
    frame[0], frame[1] = 0x0D, 9
    frame[8:16] = b"1 Dec 26"
    frame[20:27] = b"Heltec\x00"
    frame[60:60 + len(version)] = version
    return bytes(frame)


def self_info():
    return bytes([0x05, 1, 22, 22]) + bytes(range(32)) + bytes(22) + b"node"


def sent(tag=TAG, flood=False, timeout_ms=3000):
    return bytes([0x06, 1 if flood else 0]) + tag + timeout_ms.to_bytes(4, "little")


def confirmed(tag=TAG, trip_ms=850):
    return bytes([0x82]) + tag + trip_ms.to_bytes(4, "little")


class FakeTransport:
    """Scripted radio: replies are queued per sent command; each entry is (delay_s, frame)."""

    def __init__(self, clock, script):
        self.clock = clock
        self.script = list(script)
        self.sent = []
        self.inbox = []
        self.lost = False

    def send_frame(self, frame):
        if self.lost:
            raise ConnectionError("gone")
        self.sent.append(frame)
        if self.script:
            self.inbox.extend(self.script.pop(0))

    def receive_frame(self, timeout_s):
        if self.lost:
            raise OSError("port closed")
        if not self.inbox:
            self.clock.advance(timeout_s)
            return None
        delay, frame = self.inbox[0]
        if frame == "LOST":
            self.lost = True
            raise OSError("port closed")
        if delay > timeout_s:
            self.inbox[0] = (delay - timeout_s, frame)
            self.clock.advance(timeout_s)
            return None
        self.inbox.pop(0)
        self.clock.advance(delay)
        return frame


HANDSHAKE = [[(0.01, device_info())], [(0.01, self_info())]]


def make(clock, script, **kwargs):
    transport = FakeTransport(clock, HANDSHAKE + script)
    collector = MeshCoreCollector(transport, recipient_prefix=PREFIX, now=clock.now,
                                  sleep=clock.advance, **kwargs)
    return transport, collector


def test_codecs_round_trip_documented_layouts():
    cmd = send_text_message_command(PREFIX, "test 1", timestamp=0x01020304)
    assert cmd == bytes([0x02, 0, 0, 4, 3, 2, 1]) + PREFIX + b"test 1"
    assert parse_message_sent(sent(flood=True)).flood is True
    assert parse_message_sent(sent()).suggested_timeout_ms == 3000
    assert parse_send_confirmed(confirmed()).round_trip_ms == 850
    info = parse_device_info(device_info())
    assert (info.firmware_version_code, info.firmware_version, info.model) == (9, "v1.12.0", "Heltec")
    assert parse_device_info(b"\x0d\x03").firmware_version is None
    assert parse_self_info(self_info()).public_key == bytes(range(32))
    with pytest.raises(ValueError, match="recipient_prefix"):
        send_text_message_command(b"abc", "x", timestamp=0)
    with pytest.raises(ValueError, match="text"):
        send_text_message_command(PREFIX, "x" * 141, timestamp=0)


def test_handshake_then_acknowledged_send():
    clock = Clock()
    transport, collector = make(clock, [[(0.05, sent()), (0.8, confirmed())]])
    assert isinstance(collector, Collector)
    collector.open(session_id="s1", metadata={})
    assert collector.ready and collector.capabilities.firmware_version == "v1.12.0"
    assert transport.sent[0] == b"\x16\x0e"
    assert transport.sent[1].startswith(b"\x01")
    obs = collector.transmit(sequence=1, scheduled_at=clock.now())
    assert obs.received and obs.latency_ms == 850.0
    assert obs.metadata["route"] == "direct" and obs.metadata["ack_tag"] == TAG.hex()
    assert transport.sent[2][7:13] == PREFIX and transport.sent[2].endswith(b"test 1")


def test_missing_ack_times_out_at_suggested_deadline():
    clock = Clock()
    _, collector = make(clock, [[(0.05, sent(timeout_ms=3000))]])
    collector.open(session_id="s1", metadata={})
    start = clock.now()
    obs = collector.transmit(sequence=1, scheduled_at=start)
    assert not obs.received and obs.metadata["ack_outcome"] == "timed_out"
    assert clock.now() - start >= timedelta(milliseconds=3000)


def test_ack_timeout_override_and_minimum():
    clock = Clock()
    _, collector = make(clock, [[(0.05, sent(timeout_ms=10)), (0.5, confirmed())]], min_ack_timeout_ms=1000)
    collector.open(session_id="s1", metadata={})
    obs = collector.transmit(sequence=1, scheduled_at=clock.now())
    assert obs.received and obs.metadata["ack_timeout_ms"] == 1000.0


def test_other_tags_are_not_counted_and_unsolicited_frames_are_kept():
    clock = Clock()
    other = bytes.fromhex("deadbeef")
    _, collector = make(clock, [[(0.05, b"\x83"), (0.05, sent()), (0.1, confirmed(other)),
                                 (0.1, b"\x1b\x00"), (0.1, confirmed())]])
    collector.open(session_id="s1", metadata={})
    obs = collector.transmit(sequence=1, scheduled_at=clock.now())
    assert obs.received
    assert collector.messages_waiting == 1
    assert len(collector.tracker.unmatched) == 1
    assert list(collector.unhandled_frames) == [b"\x1b\x00"]


def test_radio_error_on_send_is_not_recoverable():
    clock = Clock()
    _, collector = make(clock, [[(0.05, b"\x01\x02")]])
    collector.open(session_id="s1", metadata={})
    with pytest.raises(CollectorError) as info:
        collector.transmit(sequence=1, scheduled_at=clock.now())
    assert info.value.code == "not_found" and info.value.recoverable is False


def test_handshake_timeout():
    clock = Clock()
    transport = FakeTransport(clock, [])
    collector = MeshCoreCollector(transport, recipient_prefix=PREFIX, now=clock.now, sleep=clock.advance,
                                  response_timeout_s=2)
    with pytest.raises(CollectorTimeout, match="device query"):
        collector.open(session_id="s1", metadata={})
    assert not collector.ready


def test_disconnect_while_awaiting_ack_classifies_and_raises():
    clock = Clock()
    _, collector = make(clock, [[(0.05, sent()), (0.2, "LOST")]])
    collector.open(session_id="s1", metadata={})
    with pytest.raises(CollectorDisconnected):
        collector.transmit(sequence=1, scheduled_at=clock.now())
    assert not collector.ready
    assert collector.resolutions[-1].outcome.value == "disconnected"


def test_transmit_waits_for_schedule_and_requires_open():
    clock = Clock()
    _, collector = make(clock, [[(0.05, sent()), (0.1, confirmed())]])
    with pytest.raises(CollectorError, match="not open"):
        collector.transmit(sequence=1, scheduled_at=clock.now())
    collector.open(session_id="s1", metadata={})
    later = clock.now() + timedelta(seconds=30)
    obs = collector.transmit(sequence=1, scheduled_at=later)
    assert obs.sent_at >= later


def plan(clock, count, interval_s=10):
    transmissions = tuple(PlannedTransmission(i + 1, clock.now() + timedelta(seconds=i * interval_s), i * interval_s)
                          for i in range(count))
    return RangePlan("s1", "p1", "1.0.0", "stationary", clock.now(), clock.now() + timedelta(minutes=5),
                    transmissions, {})


def test_runs_through_plan_runner_with_mixed_outcomes():
    clock = Clock()
    first, second = bytes([1, 0, 0, 1]), bytes([2, 0, 0, 1])
    _, collector = make(clock, [[(0.05, sent(first)), (0.3, confirmed(first))], [(0.05, sent(second))]])
    observations = execute_plan(collector, plan(clock, 2))
    assert [o.received for o in observations] == [True, False]
    assert not collector.ready


def test_constructor_validation():
    clock = Clock()
    transport = FakeTransport(clock, [])
    with pytest.raises(ValueError, match="recipient_prefix"):
        MeshCoreCollector(transport, recipient_prefix=b"short")
    with pytest.raises(ValueError, match="sequence"):
        MeshCoreCollector(transport, recipient_prefix=PREFIX, text_template="no seq")
    with pytest.raises(ValueError, match="transport"):
        MeshCoreCollector(object(), recipient_prefix=PREFIX)


class FakePort:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.written = b""
        self.timeout = None

    def write(self, data):
        self.written += data

    def read(self, size):
        return self.chunks.pop(0) if self.chunks else b""


def test_usb_frame_transport_frames_and_deframes():
    ticks = iter(i * 0.01 for i in range(1000))
    port = FakePort([b"noise>\x02", b"\x00\x06", b"\x00>\x01\x00\x83"])
    transport = USBFrameTransport(port, monotonic=lambda: next(ticks))
    transport.send_frame(b"\x16\x0e")
    assert port.written == b"<\x02\x00\x16\x0e"
    assert transport.receive_frame(1.0) == b"\x06\x00"
    assert transport.receive_frame(1.0) == b"\x83"
    assert transport.receive_frame(0.05) is None
