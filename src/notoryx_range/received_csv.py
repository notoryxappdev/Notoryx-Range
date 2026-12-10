"""CSV interchange for receive-side packet evidence."""
import base64, csv, json
from io import StringIO
from collections.abc import Iterable
from datetime import datetime
from .received_packets import ReceivedPacket
_FIELDS = ("protocol", "received_at", "sender_id_json", "packet_id_json", "channel", "portnum_json", "data_type", "rssi_dbm", "snr_db", "path_length", "payload_base64", "metadata_json")
def received_packets_to_csv(packets: Iterable[ReceivedPacket]) -> str:
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=_FIELDS, lineterminator="\n")
    writer.writeheader()
    for i, p in enumerate(packets):
        if not isinstance(p, ReceivedPacket): raise ValueError(f"item {i} must be a ReceivedPacket")
        writer.writerow({"protocol":p.protocol,"received_at":p.received_at.isoformat(),"sender_id_json":json.dumps(p.sender_id),"packet_id_json":json.dumps(p.packet_id),"channel":"" if p.channel is None else p.channel,"portnum_json":json.dumps(p.portnum),"data_type":"" if p.data_type is None else p.data_type,"rssi_dbm":"" if p.rssi_dbm is None else p.rssi_dbm,"snr_db":"" if p.snr_db is None else p.snr_db,"path_length":"" if p.path_length is None else p.path_length,"payload_base64":base64.b64encode(p.payload).decode("ascii"),"metadata_json":json.dumps(p.metadata,sort_keys=True,separators=(",",":"),allow_nan=False)})
    return stream.getvalue()
def received_packets_from_csv(payload: str) -> tuple[ReceivedPacket, ...]:
    if not isinstance(payload, str): raise ValueError("payload must be a CSV string")
    reader = csv.DictReader(StringIO(payload, newline=""))
    if reader.fieldnames != list(_FIELDS): raise ValueError("CSV header does not match the received-packet format")
    packets = []
    for line, row in enumerate(reader, start=2):
        try:
            packets.append(ReceivedPacket(protocol=row["protocol"],received_at=datetime.fromisoformat(row["received_at"].replace("Z","+00:00")),payload=base64.b64decode(row["payload_base64"],validate=True),sender_id=json.loads(row["sender_id_json"]),packet_id=json.loads(row["packet_id_json"]),channel=int(row["channel"]) if row["channel"] else None,portnum=json.loads(row["portnum_json"]),data_type=int(row["data_type"]) if row["data_type"] else None,rssi_dbm=float(row["rssi_dbm"]) if row["rssi_dbm"] else None,snr_db=float(row["snr_db"]) if row["snr_db"] else None,path_length=int(row["path_length"]) if row["path_length"] else None,metadata=json.loads(row["metadata_json"])))
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc: raise ValueError(f"line {line}: invalid received-packet CSV row: {exc}") from exc
    return tuple(packets)
