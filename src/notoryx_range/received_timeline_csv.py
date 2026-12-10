"""CSV export for fixed-window receive timeline summaries."""
import csv
from io import StringIO
from collections.abc import Iterable
from .received_timeline import ReceiveBucket

_FIELDS=("bucket_index","starts_at","ends_at","packets","identified_packets","median_rssi_dbm","median_snr_db")
def receive_timeline_to_csv(buckets: Iterable[ReceiveBucket]) -> str:
    """Serialize timeline buckets with stable columns and explicit missing values."""
    stream=StringIO(newline="")
    writer=csv.DictWriter(stream,fieldnames=_FIELDS,lineterminator="\n")
    writer.writeheader()
    for i,bucket in enumerate(buckets):
        if not isinstance(bucket,ReceiveBucket): raise ValueError(f"item {i} must be a ReceiveBucket")
        writer.writerow({"bucket_index":bucket.index,"starts_at":bucket.starts_at.isoformat(),"ends_at":bucket.ends_at.isoformat(),
            "packets":bucket.packets,"identified_packets":bucket.identified_packets,
            "median_rssi_dbm":"" if bucket.median_rssi_dbm is None else bucket.median_rssi_dbm,
            "median_snr_db":"" if bucket.median_snr_db is None else bucket.median_snr_db})
    return stream.getvalue()
