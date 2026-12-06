from datetime import datetime, timezone
import json
import pytest
from notoryx_range.archive import iter_sessions_jsonl, sessions_to_jsonl
from notoryx_range.models import Observation, Session

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

def sample(session_id):
    return Session(session_id, "meshcore", NOW, "1.0.0", "node-a", (
        Observation(1, NOW, True, latency_ms=9.5, rssi_dbm=-81),
        Observation(2, NOW, False),
    ), conditions={"antenna": "stock"})

def test_jsonl_round_trip_multiple_sessions():
    originals = [sample("s1"), sample("s2")]
    archive = sessions_to_jsonl(originals)
    restored = list(iter_sessions_jsonl(archive))
    assert restored == originals
    assert archive.endswith("\n")
    assert len(archive.splitlines()) == 2
    assert all(json.loads(line)["session_id"] for line in archive.splitlines())

def test_jsonl_accepts_iterable_lines_and_blank_lines():
    archive = sessions_to_jsonl([sample("s1")])
    assert list(iter_sessions_jsonl(["\n", archive, "  \n"])) == [sample("s1")]

def test_jsonl_reports_malformed_line_number():
    valid = sessions_to_jsonl([sample("s1")])
    with pytest.raises(ValueError, match="line 2"):
        list(iter_sessions_jsonl(valid + "{bad json}\n"))

def test_jsonl_rejects_non_string_lines():
    with pytest.raises(ValueError, match="line 1"):
        list(iter_sessions_jsonl([123]))

def test_jsonl_empty_archive_is_empty_string():
    assert sessions_to_jsonl([]) == ""
    assert list(iter_sessions_jsonl("")) == []

def test_jsonl_rejects_non_session_items():
    with pytest.raises(ValueError, match="item 1"):
        sessions_to_jsonl([{"session_id": "not-a-session"}])
