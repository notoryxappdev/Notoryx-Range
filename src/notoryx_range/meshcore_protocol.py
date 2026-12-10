"""Small, validated MeshCore Companion command and response codecs.

These helpers encode protocol payloads only. They do not open serial/BLE
transports or transmit radio packets.
"""
from dataclasses import dataclass


def app_start_command(application_name: str = "NOTORYX RANGE") -> bytes:
    if not isinstance(application_name, str):
        raise ValueError("application_name must be a string")
    encoded = application_name.encode("utf-8")
    return b"\x01" + bytes(7) + encoded


def device_query_command(protocol_version: int = 14) -> bytes:
    if isinstance(protocol_version, bool) or not isinstance(protocol_version, int) or not 0 <= protocol_version <= 255:
        raise ValueError("protocol_version must be an integer from 0 through 255")
    return bytes((0x16, protocol_version))


@dataclass(frozen=True)
class ChannelDataReceived:
    snr_db: float
    channel_index: int
    path_length: int
    data_type: int
    payload: bytes


def parse_channel_data_received(frame: bytes) -> ChannelDataReceived:
    """Parse RESP_CODE_CHANNEL_DATA_RECV (0x1B), preserving payload bytes."""
    if not isinstance(frame, bytes):
        raise ValueError("frame must be bytes")
    if len(frame) < 9:
        raise ValueError("channel data response is shorter than 9 bytes")
    if frame[0] != 0x1B:
        raise ValueError("unexpected MeshCore packet type")
    payload_length = frame[8]
    if len(frame) != 9 + payload_length:
        raise ValueError("channel data payload length does not match frame length")
    signed_snr = frame[1] if frame[1] < 128 else frame[1] - 256
    return ChannelDataReceived(
        snr_db=signed_snr / 4.0,
        channel_index=frame[4],
        path_length=frame[5],
        data_type=int.from_bytes(frame[6:8], "little"),
        payload=frame[9:],
    )


# Companion command, response, and push codes (companion_radio firmware).
CMD_SEND_TXT_MSG = 0x02
RESP_CODE_OK = 0x00
RESP_CODE_ERR = 0x01
RESP_CODE_SELF_INFO = 0x05
RESP_CODE_SENT = 0x06
RESP_CODE_DEVICE_INFO = 0x0D
PUSH_CODE_SEND_CONFIRMED = 0x82
PUSH_CODE_MSG_WAITING = 0x83
TXT_TYPE_PLAIN = 0
MAX_DIRECT_TEXT_BYTES = 140  # conservative; firmware rejects over-long text

ERROR_NAMES = {
    1: "unsupported_command",
    2: "not_found",
    3: "table_full",
    4: "bad_state",
    5: "file_io_error",
    6: "illegal_argument",
}


def send_text_message_command(recipient_prefix: bytes, text: str, *, timestamp: int,
                              attempt: int = 0, text_type: int = TXT_TYPE_PLAIN) -> bytes:
    """Encode CMD_SEND_TXT_MSG: a direct text message that the recipient acknowledges."""
    if not isinstance(recipient_prefix, bytes) or len(recipient_prefix) != 6:
        raise ValueError("recipient_prefix must be the first 6 bytes of the contact public key")
    if not isinstance(text, str) or not text:
        raise ValueError("text must be a non-empty string")
    encoded = text.encode("utf-8")
    if len(encoded) > MAX_DIRECT_TEXT_BYTES:
        raise ValueError(f"text must be at most {MAX_DIRECT_TEXT_BYTES} UTF-8 bytes")
    if isinstance(timestamp, bool) or not isinstance(timestamp, int) or not 0 <= timestamp <= 0xFFFFFFFF:
        raise ValueError("timestamp must be an unsigned 32-bit integer")
    if isinstance(attempt, bool) or not isinstance(attempt, int) or not 0 <= attempt <= 3:
        raise ValueError("attempt must be an integer from 0 through 3")
    if isinstance(text_type, bool) or not isinstance(text_type, int) or not 0 <= text_type <= 255:
        raise ValueError("text_type must be an integer from 0 through 255")
    return bytes((CMD_SEND_TXT_MSG, text_type, attempt)) + timestamp.to_bytes(4, "little") + recipient_prefix + encoded


@dataclass(frozen=True)
class MessageSent:
    flood: bool
    expected_ack: bytes
    suggested_timeout_ms: int


def parse_message_sent(frame: bytes) -> MessageSent:
    """Parse RESP_CODE_SENT (0x06): route flag, 4-byte expected ACK tag, timeout in ms."""
    if not isinstance(frame, bytes):
        raise ValueError("frame must be bytes")
    if len(frame) != 10 or frame[0] != RESP_CODE_SENT:
        raise ValueError("sent response must be 10 bytes starting with 0x06")
    return MessageSent(flood=frame[1] == 1, expected_ack=frame[2:6],
                       suggested_timeout_ms=int.from_bytes(frame[6:10], "little"))


@dataclass(frozen=True)
class SendConfirmed:
    ack_code: bytes
    round_trip_ms: int


def parse_send_confirmed(frame: bytes) -> SendConfirmed:
    """Parse PUSH_CODE_SEND_CONFIRMED (0x82): 4-byte ACK code and round trip in ms."""
    if not isinstance(frame, bytes):
        raise ValueError("frame must be bytes")
    if len(frame) != 9 or frame[0] != PUSH_CODE_SEND_CONFIRMED:
        raise ValueError("send confirmation must be 9 bytes starting with 0x82")
    return SendConfirmed(ack_code=frame[1:5], round_trip_ms=int.from_bytes(frame[5:9], "little"))


def parse_error(frame: bytes) -> tuple[int | None, str]:
    """Parse RESP_CODE_ERR (0x01) into (code, name); older firmware may omit the code."""
    if not isinstance(frame, bytes) or not frame or frame[0] != RESP_CODE_ERR:
        raise ValueError("error response must start with 0x01")
    if len(frame) < 2:
        return None, "error"
    return frame[1], ERROR_NAMES.get(frame[1], f"error_{frame[1]}")


def _fixed_text(raw: bytes) -> str | None:
    text = raw.split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip()
    return text or None


@dataclass(frozen=True)
class DeviceInfo:
    firmware_version_code: int
    firmware_build: str | None = None
    model: str | None = None
    firmware_version: str | None = None


def parse_device_info(frame: bytes) -> DeviceInfo:
    """Parse RESP_CODE_DEVICE_INFO (0x0D); text fields only when the frame carries them."""
    if not isinstance(frame, bytes):
        raise ValueError("frame must be bytes")
    if len(frame) < 2 or frame[0] != RESP_CODE_DEVICE_INFO:
        raise ValueError("device info response must start with 0x0D and carry a version byte")
    if len(frame) < 80:
        return DeviceInfo(firmware_version_code=frame[1])
    return DeviceInfo(frame[1], _fixed_text(frame[8:20]), _fixed_text(frame[20:60]), _fixed_text(frame[60:80]))


@dataclass(frozen=True)
class SelfInfo:
    public_key: bytes
    name: str | None


def parse_self_info(frame: bytes) -> SelfInfo:
    """Parse RESP_CODE_SELF_INFO (0x05), keeping the public key and node name only."""
    if not isinstance(frame, bytes):
        raise ValueError("frame must be bytes")
    if len(frame) < 36 or frame[0] != RESP_CODE_SELF_INFO:
        raise ValueError("self info response must start with 0x05 and carry a 32-byte public key")
    return SelfInfo(public_key=frame[4:36], name=_fixed_text(frame[58:]) if len(frame) > 58 else None)
