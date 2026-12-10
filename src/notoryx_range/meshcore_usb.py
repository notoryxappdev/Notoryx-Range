"""Legacy MeshCore Companion USB stream framing helpers.

The byte-stream envelope is separate from the inner Companion packet codecs.
"""
from dataclasses import dataclass, field


USB_HOST_TO_RADIO = 0x3C  # '<'
USB_RADIO_TO_HOST = 0x3E  # '>'


def encode_usb_command(frame: bytes) -> bytes:
    """Wrap one inner Companion command in the documented host-to-radio envelope."""
    if not isinstance(frame, bytes):
        raise ValueError("frame must be bytes")
    if not frame:
        raise ValueError("frame must not be empty")
    if len(frame) > 0xFFFF:
        raise ValueError("frame exceeds the USB envelope's 16-bit length")
    return bytes((USB_HOST_TO_RADIO,)) + len(frame).to_bytes(2, "little") + frame


@dataclass
class MeshCoreUSBStreamDecoder:
    """Incrementally decode radio-to-host frames from arbitrary USB chunks.

    Noise before a start marker is discarded. Incomplete headers and payloads
    are retained until the next call. Invalid zero/oversized lengths clear the
    pending buffer and raise ValueError rather than guessing a frame boundary.
    """

    max_frame_size: int = 4096
    _buffer: bytearray = field(default_factory=bytearray, init=False, repr=False)

    def __post_init__(self) -> None:
        if isinstance(self.max_frame_size, bool) or not isinstance(self.max_frame_size, int) or not 1 <= self.max_frame_size <= 0xFFFF:
            raise ValueError("max_frame_size must be an integer from 1 through 65535")

    @property
    def pending_bytes(self) -> int:
        """Number of buffered bytes awaiting a complete frame."""
        return len(self._buffer)

    def reset(self) -> None:
        """Discard buffered partial input."""
        self._buffer.clear()

    def feed(self, chunk: bytes) -> list[bytes]:
        """Return all complete inner frames found in this byte-stream chunk."""
        if not isinstance(chunk, bytes):
            raise ValueError("chunk must be bytes")
        self._buffer.extend(chunk)
        frames: list[bytes] = []
        while True:
            try:
                marker = self._buffer.index(USB_RADIO_TO_HOST)
            except ValueError:
                self._buffer.clear()
                break
            if marker:
                del self._buffer[:marker]
            if len(self._buffer) < 3:
                break
            length = int.from_bytes(self._buffer[1:3], "little")
            if length == 0 or length > self.max_frame_size:
                self._buffer.clear()
                raise ValueError("invalid MeshCore USB frame length")
            total = 3 + length
            if len(self._buffer) < total:
                break
            frames.append(bytes(self._buffer[3:total]))
            del self._buffer[:total]
        return frames
