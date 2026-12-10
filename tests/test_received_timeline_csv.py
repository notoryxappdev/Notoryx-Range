from datetime import datetime, timedelta, timezone
import pytest
from notoryx_range.received_timeline import ReceiveBucket
from notoryx_range.received_timeline_csv import receive_timeline_to_csv
NOW=datetime(2026,12,6,tzinfo=timezone.utc)
def test_timeline_csv_has_stable_columns_and_empty_missing_values():
    csv=receive_timeline_to_csv([ReceiveBucket(0,NOW,NOW+timedelta(seconds=10),2,1,-100.0,None)])
    lines=csv.splitlines()
    assert lines[0] == "bucket_index,starts_at,ends_at,packets,identified_packets,median_rssi_dbm,median_snr_db"
    assert lines[1].endswith("-100.0,")
def test_empty_timeline_exports_header_only():
    assert len(receive_timeline_to_csv([]).splitlines()) == 1
def test_invalid_bucket_rejected():
    with pytest.raises(ValueError,match="ReceiveBucket"): receive_timeline_to_csv([None])
