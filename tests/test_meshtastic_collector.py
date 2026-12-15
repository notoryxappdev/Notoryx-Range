from datetime import datetime, timedelta, timezone
import threading
import pytest

from notoryx_range.collector_errors import CollectorDisconnected, CollectorError, CollectorProtocolError
from notoryx_range.collectors import Collector
from notoryx_range.meshtastic_collector import (
    LOST_TOPIC, RECEIVE_TOPIC, MeshtasticCollector, ReceiveBuffer,
)
from notoryx_range.plans import PlannedTransmission, TestPlan as RangePlan
from notoryx_range.runner import execute_plan

T0 = datetime(2026, 12, 1, tzinfo=timezone.utc)
LOCAL, DEST, OTHER = 0x1111, 0x2222, 0x3333


class Clock:
    def __init__(self):
        self.t = T0

    def now(self):
        return self.t

    def advance(self, seconds):
        self.t += timedelta(seconds=seconds)


class Bus:
    def __init__(self):
        self.handlers = {}

    def subscribe(self, handler, topic):
        self.handlers[topic] = handler

    def unsubscribe(self, handler, topic):
        self.handlers.pop(topic, None)


class FakeInterface:
    """Each sendData call runs a scripted reaction that publishes packets via the bus."""

    def __init__(self, bus, reactions):
        self.bus = bus
        self.reactions = list(reactions)
        self.sent = []
        self.next_id = 100

    def sendData(self, data, destinationId=None, portNum=None, wantAck=False, channelIndex=0):
        self.next_id += 1
        self.sent.append({"data": data, "dest": destinationId, "port": portNum, "wantAck": wantAck,
                          "channel": channelIndex, "id": self.next_id})
        reaction = self.reactions.pop(0) if self.reactions else None
        if reaction:
            reaction(self, self.next_id)
        return type("MeshPacket", (), {"id": self.next_id})()


def routing(request_id, sender, reason="NONE", **extra):
    packet = {"from": sender, "decoded": {"portnum": "ROUTING_APP", "requestId": request_id,
                                          "routing": {"errorReason": reason}}}
    packet.update(extra)
    return packet


def receive(*packets):
    def react(iface, packet_id):
        for packet in packets:
            iface.bus.handlers[RECEIVE_TOPIC](packet(packet_id) if callable(packet) else packet, iface)
    return react


class FastBuffer(ReceiveBuffer):
    """Advances the fake clock instead of blocking when empty."""

    def __init__(self, clock):
        super().__init__(64)
        self.clock = clock

    def get(self, timeout_s):
        item = super().get(0)
        if item is None:
            self.clock.advance(timeout_s)
        return item


def make(clock, reactions, **kwargs):
    bus = Bus()
    iface = FakeInterface(bus, reactions)
    collector = MeshtasticCollector(iface, destination=DEST, local_node_num=LOCAL, subscribe=bus.subscribe,
                                    unsubscribe=bus.unsubscribe, now=clock.now, sleep=clock.advance,
                                    ack_timeout_s=30, **kwargs)
    collector._buffer = FastBuffer(clock)
    return bus, iface, collector


def test_ack_from_destination_is_delivered_and_link_metrics_kept_as_metadata():
    clock = Clock()
    bus, iface, collector = make(clock, [receive(lambda pid: routing(pid, DEST, rxRssi=-97, rxSnr=6.5,
                                                                     hopStart=3, hopLimit=1))])
    assert isinstance(collector, Collector)
    collector.open(session_id="s1", metadata={})
    assert set(bus.handlers) == {RECEIVE_TOPIC, LOST_TOPIC}
    obs = collector.transmit(sequence=1, scheduled_at=clock.now())
    assert obs.received
    assert obs.rssi_dbm is None
    assert obs.metadata["ack_rx_rssi_dbm"] == -97 and obs.metadata["ack_hops"] == 2
    assert obs.metadata["latency_source"] == "host_clock"
    assert iface.sent[0]["wantAck"] is True and iface.sent[0]["dest"] == DEST
    assert iface.sent[0]["data"] == b"test 1"
    collector.close()
    assert bus.handlers == {}


def test_implicit_ack_from_own_radio_is_not_delivery():
    clock = Clock()
    _, _, collector = make(clock, [receive(lambda pid: routing(pid, LOCAL))])
    collector.open(session_id="s1", metadata={})
    obs = collector.transmit(sequence=1, scheduled_at=clock.now())
    assert not obs.received
    assert obs.metadata["ack_outcome"] == "timed_out" and obs.metadata["implicit_acks"] == 1


def test_nak_is_rejected():
    clock = Clock()
    _, _, collector = make(clock, [receive(lambda pid: routing(pid, LOCAL, "MAX_RETRANSMIT"))])
    collector.open(session_id="s1", metadata={})
    obs = collector.transmit(sequence=1, scheduled_at=clock.now())
    assert not obs.received
    assert obs.metadata["ack_outcome"] == "rejected" and obs.metadata["ack_detail"] == "MAX_RETRANSMIT"


def test_ack_for_other_packet_is_unmatched_and_other_traffic_is_captured():
    clock = Clock()
    text = {"id": 5, "from": OTHER, "rxSnr": 3.0, "decoded": {"portnum": "TEXT_MESSAGE_APP", "payload": b"hello"}}
    _, _, collector = make(clock, [receive(routing(999, DEST), text, lambda pid: routing(pid, DEST))])
    collector.open(session_id="s1", metadata={})
    assert collector.transmit(sequence=1, scheduled_at=clock.now()).received
    assert len(collector.tracker.unmatched) == 1
    assert [p.payload for p in collector.received_packets] == [b"hello"]


def test_connection_lost_raises_and_classifies_pending():
    clock = Clock()
    lost = lambda iface, pid: iface.bus.handlers[LOST_TOPIC](iface)
    _, _, collector = make(clock, [lost])
    collector.open(session_id="s1", metadata={})
    with pytest.raises(CollectorDisconnected):
        collector.transmit(sequence=1, scheduled_at=clock.now())
    assert collector.resolutions[-1].outcome.value == "disconnected" and not collector.ready


def test_events_from_another_interface_are_ignored():
    clock = Clock()
    _, _, collector = make(clock, [])
    collector.open(session_id="s1", metadata={})
    collector.on_receive({"from": DEST}, interface=object())
    assert len(collector.buffer) == 0


def test_missing_packet_id_is_protocol_error():
    clock = Clock()
    _, iface, collector = make(clock, [])
    iface.sendData = lambda *a, **k: object()
    collector.open(session_id="s1", metadata={})
    with pytest.raises(CollectorProtocolError):
        collector.transmit(sequence=1, scheduled_at=clock.now())


def test_runner_integration_with_timeout_and_delivery():
    clock = Clock()
    _, _, collector = make(clock, [receive(lambda pid: routing(pid, DEST)), None])
    plan = RangePlan("s1", "p1", "1.0.0", "stationary", clock.now(), clock.now() + timedelta(minutes=5),
                     tuple(PlannedTransmission(i + 1, clock.now() + timedelta(seconds=10 * i), 10 * i)
                           for i in range(2)), {})
    observations = execute_plan(collector, plan)
    assert [o.received for o in observations] == [True, False]


def test_open_requires_local_node_and_rejects_self_destination():
    clock = Clock()
    bus = Bus()
    iface = FakeInterface(bus, [])
    collector = MeshtasticCollector(iface, destination=DEST, subscribe=bus.subscribe, unsubscribe=bus.unsubscribe)
    with pytest.raises(CollectorError, match="local node"):
        collector.open(session_id="s1", metadata={})
    iface.myInfo = type("MyInfo", (), {"my_node_num": DEST})()
    with pytest.raises(ValueError, match="differ"):
        collector.open(session_id="s1", metadata={})


@pytest.mark.parametrize("kwargs, match", [
    ({"destination": 0xFFFFFFFF}, "unicast"),
    ({"destination": True}, "unicast"),
    ({"channel_index": 8}, "channel_index"),
    ({"payload_template": "x"}, "sequence"),
    ({"subscribe": lambda *a: None}, "together"),
])
def test_constructor_validation(kwargs, match):
    values = {"destination": DEST}
    values.update(kwargs)
    with pytest.raises(ValueError, match=match):
        MeshtasticCollector(FakeInterface(Bus(), []), **values)


def test_receive_buffer_is_bounded_and_thread_safe():
    buffer = ReceiveBuffer(3)
    for i in range(5):
        buffer.put(i)
    assert buffer.dropped == 2 and [buffer.get(0) for _ in range(3)] == [2, 3, 4]
    assert buffer.get(0) is None
    threading.Timer(0.05, buffer.put, args=("late",)).start()
    assert buffer.get(2.0) == "late"
