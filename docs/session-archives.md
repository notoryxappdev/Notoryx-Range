# RANGE JSONL session archives

RANGE can store multiple complete session records as newline-delimited JSON (JSONL): one validated session object per nonblank line.

- `sessions_to_jsonl(sessions)` produces deterministic JSONL with a trailing newline when nonempty.
- `iter_sessions_jsonl(source)` streams validated sessions from a text payload or iterable of text lines.
- Blank lines are ignored.
- Malformed records raise a ValueError containing the one-based line number. Records are never silently skipped.
- Each session uses the existing versioned JSON representation and model validation.

JSONL is an archival/interchange format, not a live radio transport. Preserve the original archive alongside any transformed data when provenance matters.
