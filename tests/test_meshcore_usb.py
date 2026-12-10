import pytest

from notoryx_range.meshcore_usb import (
    MeshCoreUSBStreamDecoder, USB_HOST_TO_RADIO, USB_RADIO_TO_HOST,
    encode_usb_command,
)


def test_encode_host_to_radio_frame():
    assert encode_usb_command(b"\x16\x0e") == b"\x3c\x02\x00\x16\x0e"


def test_encode_rejects_invalid_frames():
    for value in (b"", "text"):
        with pytest.raises(ValueError):
            encode_usb_command(value)


def test_decoder_handles_split_header_and_payload():
    decoder = MeshCoreUSBStreamDecoder()
    assert decoder.feed(b"noise" + bytes([USB_RADIO_TO_HOST])) == []
    assert decoder.feed(b"\x03") == []
    assert decoder.pending_bytes == 2
    assert decoder.feed(b"\x00abc") == [b"abc"]
    assert decoder.pending_bytes == 0


def test_decoder_returns_multiple_frames_from_one_chunk():
    decoder = MeshCoreUSBStreamDecoder()
    stream = b"".join(bytes([USB_RADIO_TO_HOST]) + len(frame).to_bytes(2, "little") + frame
                      for frame in (b"\x05", b"\x0d\x01"))
    assert decoder.feed(stream) == [b"\x05", b"\x0d\x01"]


def test_decoder_discards_noise_between_frames():
    decoder = MeshCoreUSBStreamDecoder()
    first = bytes([USB_RADIO_TO_HOST, 1, 0, 0x05])
    second = bytes([USB_RADIO_TO_HOST, 1, 0, 0x06])
    assert decoder.feed(first + b"noise" + second) == [b"\x05", b"\x06"]


@pytest.mark.parametrize("header", [b"\x3e\x00\x00", b"\x3e\x05\x00"])
def test_decoder_rejects_invalid_lengths(header):
    decoder = MeshCoreUSBStreamDecoder(max_frame_size=4)
    with pytest.raises(ValueError, match="length"):
        decoder.feed(header)
    assert decoder.pending_bytes == 0


def test_decoder_validates_configuration_and_chunk_type():
    with pytest.raises(ValueError):
        MeshCoreUSBStreamDecoder(max_frame_size=0)
    with pytest.raises(ValueError):
        MeshCoreUSBStreamDecoder().feed(bytearray(b"x"))
