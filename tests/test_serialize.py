from datetime import datetime, timezone
from notoryx_range.models import Observation, Session
from notoryx_range.serialize import session_to_json

def test_session_json_is_deterministic():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    session = Session("s", "meshcore", now, "1", "node", (Observation(1, now, True),))
    payload = session_to_json(session)
    assert '"session_id": "s"' in payload
    assert '"started_at": "2026-01-01T00:00:00+00:00"' in payload
