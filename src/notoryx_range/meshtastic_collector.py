"""Meshtastic collector over the official Python API's interface object.

Each planned transmission is `sendData(..., wantAck=True)` to one node. The
radio reports outcomes as ROUTING_APP packets whose `requestId` is the sent
packet id:

- errorReason NONE from the destination node: acknowledged (delivered).
- errorReason NONE from our own radio: an implicit ACK, meaning a neighbour
  rebroadcast the packet. It proves nothing about delivery and is kept only as
  metadata.
- any other errorReason (for example MAX_RETRANSMIT): rejected.

Callbacks arrive on the library's reader thread and are buffered; all
classification happens on the caller's thread. Other received packets are
normalized into ReceivedPacket records. The collector does not own the
interface: the caller connects and closes it. Not yet validated against
physical radios.
"""
from collections import deque
from datetime import datetime, timezone
import threading
import time
from typing import Any, Callable

from .acknowledgments import AckDeadline, AckEvidence, AckResolution, AckTracker
from .collector_errors import CollectorDisconnected, CollectorError, CollectorProtocolError
from .collectors import CollectorCapabilities
from .meshtastic_packets import normalize_meshtastic_packet
from .models import Observation
from .received_packets import ReceivedPacket, from_meshtastic

PROTOCOL = "meshtastic"
RECEIVE_TOPIC = "meshtastic.receive"
LOST_TOPIC = "meshtastic.connection.lost"
BROADCAST_NUM = 0xFFFFFFFF
PRIVATE_APP = 256


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ReceiveBuffer:
    """Bounded, thread-safe FIFO; the oldest item is dropped when full."""

    def __init__(self, maxlen: int = 512) -> None:
        if isinstance(maxlen, bool) or not isinstance(maxlen, int) or maxlen < 1:
            raise ValueError("maxlen must be a positive integer")
        self._items: deque = deque()
        self._maxlen = maxlen
        self._cond = threading.Condition()
        self.dropped = 0

    def __len__(self) -> int:
        with self._cond:
            return len(self._items)

    def put(self, item: Any) -> None:
        with self._cond:
            if len(self._items) >= self._maxlen:
                self._items.popleft()
                self.dropped += 1
            self._items.append(item)
            self._cond.notify()

    def get(self, timeout_s: float) -> Any | None:
        with self._cond:
            if not self._items:
                self._cond.wait(max(0.0, timeout_s))
            return self._items.popleft() if self._items else None

    def clear(self) -> None:
        with self._cond:
            self._items.clear()


def _pubsub() -> tuple[Callable, Callable]:
    try:
        from pubsub import pub  # installed with the meshtastic package
    except ImportError as exc:  # pragma: no cover - depends on optional package
        raise CollectorError("pypubsub is required unless subscribe/unsubscribe are supplied",
                             protocol=PROTOCOL, code="missing_dependency") from exc
    return pub.subscribe, pub.unsubscribe


def _node_num(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.startswith("!"):
        try:
            return int(value[1:], 16)
        except ValueError:
            return None
    return None


class MeshtasticCollector:
    """Collector that measures acknowledged unicast delivery to one node."""

    def __init__(self, interface: Any, *, destination: int, local_node_num: int | None = None,
                 port_num: int | str = PRIVATE_APP, channel_index: int = 0,
                 payload_template: str = "test {sequence}", ack_timeout_s: float = 60.0,
                 subscribe: Callable | None = None, unsubscribe: Callable | None = None,
                 buffer_size: int = 512, max_received: int = 10000,
                 now: Callable[[], datetime] = _utc_now,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        if not callable(getattr(interface, "sendData", None)):
            raise ValueError("interface must provide sendData")
        if isinstance(destination, bool) or not isinstance(destination, int) or not 0 < destination < BROADCAST_NUM:
            raise ValueError("destination must be a unicast node number; broadcasts are never acknowledged")
        if isinstance(channel_index, bool) or not isinstance(channel_index, int) or not 0 <= channel_index <= 7:
            raise ValueError("channel_index must be an integer from 0 through 7")
        if not isinstance(payload_template, str) or "{sequence}" not in payload_template:
            raise ValueError("payload_template must contain {sequence}")
        if ack_timeout_s <= 0:
            raise ValueError("ack_timeout_s must be positive")
        if (subscribe is None) != (unsubscribe is None):
            raise ValueError("subscribe and unsubscribe must be supplied together")
        self._interface = interface
        self._destination = destination
        self._local = local_node_num
        self._port = port_num
        self._channel = channel_index
        self._template = payload_template
        self._ack_timeout_ms = float(ack_timeout_s) * 1000.0
        self._subscribe = subscribe
        self._unsubscribe = unsubscribe
        self._now = now
        self._sleep = sleep
        self._buffer = ReceiveBuffer(buffer_size)
        self._tracker = AckTracker()
        self._resolutions: list[AckResolution] = []
        self._implicit: dict[Any, int] = {}
        self._subscribed = False
        self.received_packets: deque[ReceivedPacket] = deque(maxlen=max_received)
        self.malformed_packets = 0
        self.ready = False

    # library callbacks (reader thread)

    def on_receive(self, packet: Any = None, interface: Any = None) -> None:
        if interface is not None and interface is not self._interface:
            return
        self._buffer.put(("packet", packet, self._now()))

    def on_connection_lost(self, interface: Any = None) -> None:
        if interface is not None and interface is not self._interface:
            return
        self._buffer.put(("lost", None, self._now()))

    # collector contract

    @property
    def capabilities(self) -> CollectorCapabilities:
        metadata = getattr(self._interface, "metadata", None)
        version = getattr(metadata, "firmware_version", None)
        return CollectorCapabilities(PROTOCOL, firmware_version=version if isinstance(version, str) and version else None)

    @property
    def tracker(self) -> AckTracker:
        return self._tracker

    @property
    def resolutions(self) -> tuple[AckResolution, ...]:
        return tuple(self._resolutions)

    @property
    def buffer(self) -> ReceiveBuffer:
        return self._buffer

    def open(self, *, session_id: str, metadata: dict[str, Any]) -> None:
        if self._local is None:
            my_info = getattr(self._interface, "myInfo", None)
            self._local = _node_num(getattr(my_info, "my_node_num", None))
        if self._local is None:
            raise CollectorError("local node number is unknown; pass local_node_num", protocol=PROTOCOL,
                                 code="not_ready")
        if self._local == self._destination:
            raise ValueError("destination must differ from the local node")
        if self._subscribe is None:
            self._subscribe, self._unsubscribe = _pubsub()
        self._subscribe(self.on_receive, RECEIVE_TOPIC)
        self._subscribe(self.on_connection_lost, LOST_TOPIC)
        self._subscribed = True
        self.ready = True

    def transmit(self, *, sequence: int, scheduled_at: datetime) -> Observation:
        if not self.ready:
            raise CollectorError("collector is not open", protocol=PROTOCOL, code="not_ready")
        self._wait_until(scheduled_at)
        self._drain()
        payload = self._template.format(sequence=sequence).encode("utf-8")
        sent_at = self._now()
        try:
            sent = self._interface.sendData(payload, destinationId=self._destination, portNum=self._port,
                                            wantAck=True, channelIndex=self._channel)
        except (ConnectionError, OSError) as exc:
            self._disconnected(exc)
        packet_id = getattr(sent, "id", None)
        if packet_id is None and isinstance(sent, dict):
            packet_id = sent.get("id")
        if isinstance(packet_id, bool) or not isinstance(packet_id, int) or packet_id == 0:
            raise CollectorProtocolError("sendData did not return a packet id", protocol=PROTOCOL,
                                         code="missing_packet_id")
        deadline = AckDeadline(sequence, packet_id, sent_at, self._ack_timeout_ms)
        self._tracker.register(deadline)
        resolution = self._await_ack(deadline)
        self._resolutions.append(resolution)
        return resolution.to_observation(metadata={
            "packet_id": packet_id,
            "implicit_acks": self._implicit.get(packet_id, 0),
        })

    def close(self) -> None:
        self.ready = False
        if self._subscribed and self._unsubscribe is not None:
            for handler, topic in ((self.on_receive, RECEIVE_TOPIC), (self.on_connection_lost, LOST_TOPIC)):
                try:
                    self._unsubscribe(handler, topic)
                except Exception:  # unsubscribe must not mask the run's own outcome
                    pass
            self._subscribed = False

    # internals

    def _wait_until(self, scheduled_at: datetime) -> None:
        while True:
            delay = (scheduled_at - self._now()).total_seconds()
            if delay <= 0:
                return
            self._sleep(delay)

    def _disconnected(self, exc: BaseException | None = None) -> None:
        self.ready = False
        self._resolutions.extend(self._tracker.disconnect(self._now()))
        raise CollectorDisconnected("Meshtastic connection lost", protocol=PROTOCOL,
                                    recoverable=False, code="connection_lost") from exc

    def _drain(self) -> None:
        """Process anything buffered before a new send so stale events are not misattributed."""
        while True:
            item = self._buffer.get(0)
            if item is None:
                return
            self._handle(item)

    def _await_ack(self, deadline: AckDeadline) -> AckResolution:
        while True:
            resolution = self._tracker.resolution(deadline.sequence)
            if resolution is not None:
                return resolution
            remaining = (deadline.expires_at - self._now()).total_seconds()
            if remaining <= 0:
                self._tracker.expire(self._now())
                continue
            item = self._buffer.get(remaining)
            if item is not None:
                self._handle(item)

    def _handle(self, item: tuple) -> None:
        kind, packet, received_at = item
        if kind == "lost":
            self._disconnected()
        if not isinstance(packet, dict):
            self.malformed_packets += 1
            return
        decoded = packet.get("decoded") or {}
        request_id = decoded.get("requestId") if isinstance(decoded, dict) else None
        if isinstance(decoded, dict) and decoded.get("portnum") in ("ROUTING_APP", 5) and request_id:
            self._handle_routing(packet, decoded, request_id, received_at)
            return
        try:
            self.received_packets.append(from_meshtastic(normalize_meshtastic_packet(packet, received_at=received_at)))
        except ValueError:
            self.malformed_packets += 1

    def _handle_routing(self, packet: dict, decoded: dict, request_id: Any, received_at: datetime) -> None:
        routing = decoded.get("routing") or {}
        reason = routing.get("errorReason", "NONE") if isinstance(routing, dict) else "NONE"
        sender = _node_num(packet.get("from", packet.get("fromId")))
        metadata: dict[str, Any] = {"ack_from": sender}
        for source, name in (("rxRssi", "ack_rx_rssi_dbm"), ("rxSnr", "ack_rx_snr_db")):
            value = packet.get(source)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                metadata[name] = value
        hop_start, hop_limit = packet.get("hopStart"), packet.get("hopLimit")
        if isinstance(hop_start, int) and isinstance(hop_limit, int) and hop_start >= hop_limit >= 0:
            metadata["ack_hops"] = hop_start - hop_limit
        if reason not in ("NONE", 0, None):
            self._tracker.record(AckEvidence(request_id, received_at, negative=True, detail=str(reason),
                                             metadata=metadata))
        elif sender == self._destination:
            self._tracker.record(AckEvidence(request_id, received_at, metadata=metadata))
        else:
            # Our own radio heard a rebroadcast (or an unknown node answered): not delivery.
            self._implicit[request_id] = self._implicit.get(request_id, 0) + 1
