"""Verification helpers for portable received-capture catalog manifests."""
from typing import Any

from .received_capture_catalog import CaptureCatalog
from .received_capture_catalog_manifest import catalog_manifest_to_dict


def verify_catalog_manifest(manifest: dict[str, Any], catalog: CaptureCatalog) -> bool:
    """Return whether a manifest exactly describes the supplied capture catalog.

    Malformed or unsupported manifest envelopes raise ValueError. Content
    differences, including changed packet data or metadata digests, return False.
    """
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be a dictionary")
    if manifest.get("schema_version") != "1.0.0":
        raise ValueError("unsupported catalog manifest schema version")
    if set(manifest) != {"schema_version", "capture_count", "captures"}:
        raise ValueError("manifest must contain exactly the versioned manifest fields")
    if not isinstance(manifest["capture_count"], int) or isinstance(manifest["capture_count"], bool):
        raise ValueError("capture_count must be an integer")
    if not isinstance(manifest["captures"], list):
        raise ValueError("captures must be an array")
    if any(not isinstance(item, dict) for item in manifest["captures"]):
        raise ValueError("each capture manifest entry must be an object")
    ids = [item.get("capture_id") for item in manifest["captures"]]
    if len(ids) != len(set(ids)):
        raise ValueError("capture manifest IDs must be unique")
    expected = catalog_manifest_to_dict(catalog)
    return manifest == expected
