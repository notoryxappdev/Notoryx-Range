"""Lossless tabular export of session observations."""
import csv
import io
import json
from .models import Session


FIELDNAMES = [
    "session_id", "schema_version", "protocol", "profile_version", "device_id",
    "sequence", "sent_at", "received", "latency_ms", "rssi_dbm", "snr_db",
    "hops", "observation_metadata_json", "session_conditions_json",
]


def observations_csv(session: Session) -> str:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=FIELDNAMES, lineterminator="\n")
    writer.writeheader()
    for item in session.observations:
        writer.writerow({
            "session_id": session.session_id,
            "schema_version": session.schema_version,
            "protocol": session.protocol,
            "profile_version": session.profile_version,
            "device_id": session.device_id,
            "sequence": item.sequence,
            "sent_at": item.sent_at.isoformat(),
            "received": item.received,
            "latency_ms": item.latency_ms,
            "rssi_dbm": item.rssi_dbm,
            "snr_db": item.snr_db,
            "hops": item.hops,
            "observation_metadata_json": json.dumps(item.metadata, sort_keys=True, separators=(",", ":")),
            "session_conditions_json": json.dumps(session.conditions, sort_keys=True, separators=(",", ":")),
        })
    return output.getvalue()
