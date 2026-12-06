import csv
import io
from .models import Session

def observations_csv(session: Session) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["sequence", "sent_at", "received", "latency_ms", "rssi_dbm", "snr_db", "hops"])
    writer.writeheader()
    for item in session.observations:
        writer.writerow({
            "sequence": item.sequence,
            "sent_at": item.sent_at.isoformat(),
            "received": item.received,
            "latency_ms": item.latency_ms,
            "rssi_dbm": item.rssi_dbm,
            "snr_db": item.snr_db,
            "hops": item.hops,
        })
    return output.getvalue()
