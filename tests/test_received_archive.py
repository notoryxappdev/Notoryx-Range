from datetime import datetime, timezone
import json
import pytest

from notoryx_range.received_archive import (
    iter_received_packets_jsonl, received_packet_from_json,
    received_packet_to_json, received_packets_to_jsonl,
)
from notoryx_range.received_packets import ReceivedPacket

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def sample(payload=b"\x00\xffradio"):
    return ReceivedPacket(
        protocol="meshcore", received_at=NOW, payload=payload,
        sender_id="node-a", packet_id=9, channel=2, data_type=0xFFFF,
        snr_db=-2.0, path_length=255, metadata={"source": "fixture"},
    )


def test_packet_json_round_trip_preserves_arbitrary_bytes():
    packet = sample()
    encoded = received_packet_to_json(packet)
    restored = received_packet_from_json(encoded)
    assert restored == packet
    assert json.loads(encoded)["payload_base64"] == "AP9yYWRpbw=="


def test_packet_jsonl_round_trip_and_blank_lines():
    packets = [sample(), sample(b"second")]
    archive = received_packets_to_jsonl(packets)
    assert list(iter_received_packets_jsonl(archive)) == packets
    assert list(iter_received_packets_jsonl(["\n", *archive.splitlines(keepends=True), "  \n"])) == packets


def test_jsonl_reports_bad_line_number():
    archive = received_packets_to_jsonl([sample()])
    with pytest.raises(ValueError, match="line 2"):
        list(iter_received_packets_jsonl(archive + "{bad}\n"))


def test_json_rejects_unknown_fields_and_invalid_base64():
    payload = json.loads(received_packet_to_json(sample()))
    payload["unexpected"] = True
    with pytest.raises(ValueError, match="unsupported"):
        received_packet_from_json(json.dumps(payload))
    payload.pop("unexpected")
    payload["payload_base64"] = "not base64!"
    with pytest.raises(ValueError, match="base64"):
        received_packet_from_json(json.dumps(payload))


def test_jsonl_empty_and_non_packet_input():
    assert received_packets_to_jsonl([]) == ""
    assert list(iter_received_packets_jsonl("")) == []
    with pytest.raises(ValueError, match="item 1"):
        received_packets_to_jsonl([object()])


def test_jsonl_rejects_non_string_lines():
    with pytest.raises(ValueError, match="line 1"):
        list(iter_received_packets_jsonl([b"bytes"]))
