"""Line-delimited JSON archives for streaming RANGE sessions."""
import json
from collections.abc import Iterable, Iterator
from .models import Session
from .serialize import session_from_json, session_to_dict


def iter_sessions_jsonl(source: str | Iterable[str]) -> Iterator[Session]:
    """Yield validated sessions from one JSON object per nonblank line.

    Accepts a complete text payload or an iterable of text lines. Errors include
    the source line number and do not silently skip malformed records.
    """
    if isinstance(source, str):
        lines = source.splitlines()
    else:
        try:
            lines = iter(source)
        except TypeError as exc:
            raise ValueError("source must be text or an iterable of text lines") from exc
    for line_number, line in enumerate(lines, start=1):
        if not isinstance(line, str):
            raise ValueError(f"line {line_number}: archive lines must be strings")
        if not line.strip():
            continue
        try:
            yield session_from_json(line)
        except ValueError as exc:
            raise ValueError(f"line {line_number}: {exc}") from exc


def sessions_to_jsonl(sessions: Iterable[Session]) -> str:
    """Serialize sessions as compact, deterministic one-record-per-line JSONL."""
    lines: list[str] = []
    for index, session in enumerate(sessions, start=1):
        if not isinstance(session, Session):
            raise ValueError(f"item {index} must be a Session")
        lines.append(json.dumps(
            session_to_dict(session), sort_keys=True, separators=(",", ":"), allow_nan=False
        ))
    return "\n".join(lines) + ("\n" if lines else "")
