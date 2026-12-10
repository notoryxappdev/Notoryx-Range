"""MeshCore Companion collector: session start, direct sends, and ACK correlation.

Each planned transmission is a direct text message to one contact. The radio
answers with RESP_CODE_SENT carrying a 4-byte expected ACK tag; delivery is
counted only when a PUSH_CODE_SEND_CONFIRMED with the same tag arrives before
the deadline. Channel messages are never used for measurement because MeshCore
does not acknowledge them.

The collector does not own the transport: the caller opens and closes it.
Not yet validated against physical radios.
"""
from collections import deque
from datetime import datetime, timezone
import time
from typing import Any, Callable, Protocol, runtime_checkable

from .acknowledgments import AckDeadline, AckEvidence, AckResolution, AckTracker
from .collector_errors import CollectorDisconnected, CollectorError, CollectorProtocolError, CollectorTimeout
from .collectors import CollectorCapabilities
from .meshcore_protocol import (
    PUSH_CODE_MSG_WAITING, PUSH_CODE_SEND_CONFIRMED, RESP_CODE_DEVICE_INFO, RESP_CODE_ERR,
    RESP_CODE_SELF_INFO, RESP_CODE_SENT, DeviceInfo, SelfInfo, app_start_command,
    device_query_command, parse_device_info, parse_error, parse_message_sent,
    parse_self_info, parse_send_confirmed, send_text_message_command,
)
from .meshcore_usb import MeshCoreUSBStreamDecoder, encode_usb_command
from .models import Observation

PROTOCOL = "meshcore"


@runtime_checkable
class FrameTransport(Protocol):
    """Moves whole inner Companion frames.

    `receive_frame` returns None when nothing arrives within the timeout and
    raises ConnectionError or OSError when the link is gone.
    """

    def send_frame(self, frame: bytes) -> None: ...

    def receive_frame(self, timeout_s: float) -> bytes | None: ...


class USBFrameTransport:
    """Frame transport over a pyserial-style port (`write`, `read`, `timeout`)."""

    def __init__(self, port: Any, *, poll_interval_s: float = 0.05,
                 monotonic: Callable[[], float] = time.monotonic) -> None:
        if poll_interval_s <= 0:
            raise ValueError("poll_interval_s must be positive")
        self._port = port
        self._poll = poll_interval_s
        self._monotonic = monotonic
        self._decoder = MeshCoreUSBStreamDecoder()
        self._frames: deque[bytes] = deque()

    def send_frame(self, frame: bytes) -> None:
        self._port.write(encode_usb_command(frame))
        flush = getattr(self._port, "flush", None)
        if callable(flush):
            flush()

    def receive_frame(self, timeout_s: float) -> bytes | None:
        deadline = self._monotonic() + max(0.0, timeout_s)
        while not self._frames:
            remaining = deadline - self._monotonic()
            if remaining <= 0:
                return None
            self._port.timeout = min(self._poll, remaining)
            waiting = getattr(self._port, "in_waiting", 0) or 1
            chunk = self._port.read(waiting)
            if chunk:
                try:
                    self._frames.extend(self._decoder.feed(bytes(chunk)))
                except ValueError as exc:
                    raise CollectorProtocolError(str(exc), protocol=PROTOCOL, recoverable=True,
                                                 code="usb_framing") from exc
        return self._frames.popleft()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MeshCoreCollector:
    """Collector that measures acknowledged direct-message delivery to one contact."""

    def __init__(self, transport: FrameTransport, *, recipient_prefix: bytes,
                 text_template: str = "test {sequence}", ack_timeout_ms: float | None = None,
                 min_ack_timeout_ms: float = 1000.0, response_timeout_s: float = 5.0,
                 app_name: str = "Range Test", app_protocol_version: int = 14,
                 now: Callable[[], datetime] = _utc_now,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        if not isinstance(transport, FrameTransport):
            raise ValueError("transport must provide send_frame and receive_frame")
        if not isinstance(recipient_prefix, bytes) or len(recipient_prefix) != 6:
            raise ValueError("recipient_prefix must be the first 6 bytes of the contact public key")
        if not isinstance(text_template, str) or "{sequence}" not in text_template:
            raise ValueError("text_template must contain {sequence}")
        if ack_timeout_ms is not None and ack_timeout_ms <= 0:
            raise ValueError("ack_timeout_ms must be positive or None")
        if min_ack_timeout_ms <= 0 or response_timeout_s <= 0:
            raise ValueError("timeouts must be positive")
        self._transport = transport
        self._recipient = recipient_prefix
        self._template = text_template
        self._ack_timeout_ms = ack_timeout_ms
        self._min_ack_timeout_ms = float(min_ack_timeout_ms)
        self._response_timeout_s = float(response_timeout_s)
        self._app_name = app_name
        self._app_version = app_protocol_version
        self._now = now
        self._sleep = sleep
        self._tracker = AckTracker()
        self._resolutions: list[AckResolution] = []
        self.device_info: DeviceInfo | None = None
        self.self_info: SelfInfo | None = None
        self.messages_waiting = 0
        self.unhandled_frames: deque[bytes] = deque(maxlen=256)
        self.ready = False

    @property
    def capabilities(self) -> CollectorCapabilities:
        version = self.device_info.firmware_version if self.device_info else None
        return CollectorCapabilities(PROTOCOL, firmware_version=version)

    @property
    def tracker(self) -> AckTracker:
        return self._tracker

    @property
    def resolutions(self) -> tuple[AckResolution, ...]:
        return tuple(self._resolutions)

    def open(self, *, session_id: str, metadata: dict[str, Any]) -> None:
        """Run the Companion handshake: Device Query then App Start."""
        self.ready = False
        self._send(device_query_command(self._app_version))
        self.device_info = parse_device_info(self._await({RESP_CODE_DEVICE_INFO}, "device query"))
        self._send(app_start_command(self._app_name))
        self.self_info = parse_self_info(self._await({RESP_CODE_SELF_INFO}, "app start"))
        self.ready = True

    def transmit(self, *, sequence: int, scheduled_at: datetime) -> Observation:
        if not self.ready:
            raise CollectorError("collector is not open", protocol=PROTOCOL, code="not_ready")
        self._wait_until(scheduled_at)
        text = self._template.format(sequence=sequence)
        sent_at = self._now()
        command = send_text_message_command(self._recipient, text, timestamp=int(sent_at.timestamp()))
        self._send(command)
        sent = parse_message_sent(self._await({RESP_CODE_SENT}, "send", recoverable=False))
        timeout_ms = self._ack_timeout_ms or max(self._min_ack_timeout_ms, float(sent.suggested_timeout_ms))
        deadline = AckDeadline(sequence, sent.expected_ack, sent_at, timeout_ms)
        self._tracker.register(deadline)
        resolution = self._await_ack(deadline)
        self._resolutions.append(resolution)
        return resolution.to_observation(metadata={
            "route": "flood" if sent.flood else "direct",
            "ack_tag": sent.expected_ack.hex(),
            "suggested_timeout_ms": sent.suggested_timeout_ms,
        })

    def close(self) -> None:
        self.ready = False

    # internals

    def _wait_until(self, scheduled_at: datetime) -> None:
        while True:
            delay = (scheduled_at - self._now()).total_seconds()
            if delay <= 0:
                return
            self._sleep(delay)

    def _send(self, frame: bytes) -> None:
        try:
            self._transport.send_frame(frame)
        except (ConnectionError, OSError) as exc:
            self._disconnected(exc)

    def _receive(self, timeout_s: float) -> bytes | None:
        try:
            return self._transport.receive_frame(timeout_s)
        except (ConnectionError, OSError) as exc:
            self._disconnected(exc)

    def _disconnected(self, exc: BaseException) -> None:
        self.ready = False
        self._resolutions.extend(self._tracker.disconnect(self._now()))
        raise CollectorDisconnected("MeshCore transport disconnected", protocol=PROTOCOL,
                                    recoverable=False, code="transport_lost") from exc

    def _await(self, codes: set[int], operation: str, *, recoverable: bool = True) -> bytes:
        """Read frames until one of `codes` arrives, dispatching anything else."""
        end = self._now().timestamp() + self._response_timeout_s
        while True:
            remaining = end - self._now().timestamp()
            if remaining <= 0:
                raise CollectorTimeout(f"no response to {operation}", protocol=PROTOCOL,
                                       recoverable=recoverable, code="response_timeout")
            frame = self._receive(remaining)
            if frame is None:
                continue
            if frame[0] in codes:
                return frame
            if frame[0] == RESP_CODE_ERR:
                _, name = parse_error(frame)
                raise CollectorError(f"radio rejected {operation}: {name}", protocol=PROTOCOL,
                                     recoverable=False, code=name)
            self._dispatch(frame)

    def _await_ack(self, deadline: AckDeadline) -> AckResolution:
        while True:
            remaining = (deadline.expires_at - self._now()).total_seconds()
            if remaining <= 0:
                self._tracker.expire(self._now())
                return self._tracker.resolution(deadline.sequence)
            frame = self._receive(remaining)
            if frame is not None:
                self._dispatch(frame)
            resolution = self._tracker.resolution(deadline.sequence)
            if resolution is not None:
                return resolution

    def _dispatch(self, frame: bytes) -> None:
        if not frame:
            return
        if frame[0] == PUSH_CODE_SEND_CONFIRMED:
            try:
                confirmed = parse_send_confirmed(frame)
            except ValueError:
                self.unhandled_frames.append(frame)
                return
            self._tracker.record(AckEvidence(confirmed.ack_code, self._now(),
                                             round_trip_ms=float(confirmed.round_trip_ms)))
        elif frame[0] == PUSH_CODE_MSG_WAITING:
            self.messages_waiting += 1
        else:
            self.unhandled_frames.append(frame)
