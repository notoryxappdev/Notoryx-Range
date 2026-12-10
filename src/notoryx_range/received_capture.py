"""Versioned capture bundle for a coherent set of received-packet records."""
from dataclasses import dataclass, field
from datetime import datetime
import json
from typing import Any
from .received_packets import ReceivedPacket
from .received_archive import received_packet_to_dict, received_packet_from_dict

@dataclass(frozen=True)
class ReceivedCapture:
    capture_id: str
    protocol: str
    started_at: datetime
    source: str
    adapter_version: str
    packets: tuple[ReceivedPacket, ...]
    metadata: dict[str, Any] = field(default_factory=dict)
    schema_version: str = "1.0.0"
    def __post_init__(self):
        for name in ("capture_id","protocol","source","adapter_version","schema_version"):
            value = getattr(self,name)
            if not isinstance(value,str) or not value.strip(): raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.started_at,datetime) or self.started_at.tzinfo is None or self.started_at.utcoffset() is None:
            raise ValueError("started_at must be timezone-aware")
        if not isinstance(self.packets,tuple) or any(not isinstance(p,ReceivedPacket) for p in self.packets):
            raise ValueError("packets must be a tuple of ReceivedPacket records")
        if any(p.protocol != self.protocol for p in self.packets):
            raise ValueError("all packets must match the capture protocol")
        if any(p.received_at < self.started_at for p in self.packets):
            raise ValueError("packet receive time cannot precede capture start")
        if not isinstance(self.metadata,dict): raise ValueError("metadata must be a dictionary")
        try: json.dumps(self.metadata,allow_nan=False)
        except (TypeError,ValueError) as exc: raise ValueError("metadata must contain finite JSON-compatible values") from exc

def received_capture_to_dict(capture: ReceivedCapture) -> dict[str,Any]:
    if not isinstance(capture,ReceivedCapture): raise ValueError("capture must be a ReceivedCapture")
    return {"schema_version":capture.schema_version,"capture_id":capture.capture_id,"protocol":capture.protocol,
            "started_at":capture.started_at.isoformat(),"source":capture.source,"adapter_version":capture.adapter_version,
            "metadata":capture.metadata,"packets":[received_packet_to_dict(p) for p in capture.packets]}

def received_capture_from_dict(value: dict[str,Any]) -> ReceivedCapture:
    required={"schema_version","capture_id","protocol","started_at","source","adapter_version","metadata","packets"}
    if not isinstance(value,dict) or value.keys()!=required: raise ValueError("capture object must contain exactly the versioned capture fields")
    if value["schema_version"] != "1.0.0": raise ValueError("unsupported received-capture schema version")
    if not isinstance(value["started_at"],str): raise ValueError("started_at must be an ISO-8601 string")
    try: started_at=datetime.fromisoformat(value["started_at"].replace("Z","+00:00"))
    except ValueError as exc: raise ValueError("started_at must be a valid ISO-8601 timestamp") from exc
    if not isinstance(value["packets"],list): raise ValueError("packets must be a JSON array")
    packets=tuple(received_packet_from_dict(p) for p in value["packets"])
    return ReceivedCapture(value["capture_id"],value["protocol"],started_at,value["source"],value["adapter_version"],packets,value["metadata"],value["schema_version"])

def received_capture_to_json(capture: ReceivedCapture) -> str:
    return json.dumps(received_capture_to_dict(capture),sort_keys=True,indent=2,allow_nan=False)+"\n"

def received_capture_from_json(payload: str) -> ReceivedCapture:
    if not isinstance(payload,str): raise ValueError("payload must be a JSON string")
    try: value=json.loads(payload)
    except json.JSONDecodeError as exc: raise ValueError("payload must contain valid JSON") from exc
    return received_capture_from_dict(value)
