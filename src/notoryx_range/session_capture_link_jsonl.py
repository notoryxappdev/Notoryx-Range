"""JSONL interchange for explicit session/capture provenance associations."""
import json
from collections.abc import Iterable, Iterator

from .session_capture_link import SessionCaptureAssociation
from .session_capture_link_archive import association_from_json, association_to_dict


def iter_associations_jsonl(source: str | Iterable[str]) -> Iterator[SessionCaptureAssociation]:
    """Yield validated associations and report malformed input with line numbers."""
    lines = source.splitlines() if isinstance(source, str) else iter(source)
    for number, line in enumerate(lines, start=1):
        if not isinstance(line, str):
            raise ValueError(f"line {number}: archive lines must be strings")
        if not line.strip():
            continue
        try:
            yield association_from_json(line)
        except ValueError as exc:
            raise ValueError(f"line {number}: {exc}") from exc


def associations_to_jsonl(links: Iterable[SessionCaptureAssociation]) -> str:
    """Serialize one compact JSON object per line (never pretty-printed JSON)."""
    lines = []
    for number, link in enumerate(links, start=1):
        if not isinstance(link, SessionCaptureAssociation):
            raise ValueError(f"item {number} must be a SessionCaptureAssociation")
        lines.append(json.dumps(association_to_dict(link), sort_keys=True, separators=(",", ":"), allow_nan=False))
    return "\n".join(lines) + ("\n" if lines else "")
