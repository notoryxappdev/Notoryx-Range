"""Portable metadata manifest for a received capture catalog."""
import json
from typing import Any

from .received_capture import ReceivedCapture
from .received_capture_catalog import CaptureCatalog
from .received_capture_integrity import received_capture_sha256


def catalog_manifest_to_dict(catalog: CaptureCatalog) -> dict[str, Any]:
    if not isinstance(catalog, CaptureCatalog):
        raise ValueError("catalog must be a CaptureCatalog")
    entries = []
    for capture in catalog.captures:
        entries.append({
            "capture_id": capture.capture_id,
            "protocol": capture.protocol,
            "started_at": capture.started_at.isoformat(),
            "source": capture.source,
            "adapter_version": capture.adapter_version,
            "schema_version": capture.schema_version,
            "packet_count": len(capture.packets),
            "sha256": received_capture_sha256(capture),
        })
    return {"schema_version": "1.0.0", "capture_count": len(entries), "captures": entries}


def catalog_manifest_to_json(catalog: CaptureCatalog) -> str:
    return json.dumps(catalog_manifest_to_dict(catalog), sort_keys=True, indent=2, allow_nan=False) + "\n"
