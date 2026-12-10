from datetime import datetime, timezone
import pytest

from notoryx_range.session_capture_link import SessionCaptureAssociation
from notoryx_range.session_capture_link_jsonl import associations_to_jsonl, iter_associations_jsonl

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def links():
    return [SessionCaptureAssociation("s1", "c1", "same-run", NOW), SessionCaptureAssociation("s2", "c2", "observer", NOW)]


def test_jsonl_round_trip_and_blank_lines():
    payload = associations_to_jsonl(links())
    restored = tuple(iter_associations_jsonl("\n" + payload + "\n"))
    assert restored == tuple(links())


def test_jsonl_reports_malformed_line_number():
    payload = associations_to_jsonl(links()).splitlines()
    payload.insert(1, "{")
    with pytest.raises(ValueError, match="line 2"):
        tuple(iter_associations_jsonl(payload))


def test_jsonl_empty_input_and_invalid_items():
    assert associations_to_jsonl([]) == ""
    with pytest.raises(ValueError, match="SessionCaptureAssociation"):
        associations_to_jsonl([object()])
