from datetime import datetime, timezone
from notoryx_range.export import observations_csv
from notoryx_range.models import Observation, Session

def test_csv_export_keeps_failed_packets():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    session = Session("s", "meshtastic", now, "1", "node", (Observation(1, now, False),))
    result = observations_csv(session)
    assert "sequence,sent_at,received" in result
    assert ",False," in result
