"""Stable in-memory index for received-packet capture bundles."""
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from .received_capture import ReceivedCapture


@dataclass(frozen=True)
class CaptureCatalog:
    """Validated catalog; captures remain immutable and are never rewritten."""

    captures: tuple[ReceivedCapture, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.captures, tuple):
            raise ValueError("captures must be an immutable tuple")
        if any(not isinstance(item, ReceivedCapture) for item in self.captures):
            raise ValueError("captures must contain only ReceivedCapture records")
        ids = [item.capture_id for item in self.captures]
        if len(ids) != len(set(ids)):
            raise ValueError("capture_id values must be unique within a catalog")

    @classmethod
    def build(cls, captures: Iterable[ReceivedCapture]) -> "CaptureCatalog":
        """Build a deterministic catalog ordered by start time then capture ID."""
        try:
            items = tuple(captures)
        except TypeError as exc:
            raise ValueError("captures must be iterable") from exc
        return cls(tuple(sorted(items, key=lambda item: (item.started_at, item.capture_id))))

    def by_id(self, capture_id: str) -> ReceivedCapture | None:
        return next((item for item in self.captures if item.capture_id == capture_id), None)

    def filter(
        self,
        *,
        protocol: str | None = None,
        started_after: datetime | None = None,
        started_before: datetime | None = None,
        source: str | None = None,
    ) -> tuple[ReceivedCapture, ...]:
        """Filter on recorded capture metadata; bounds are inclusive."""
        for name, value in (("started_after", started_after), ("started_before", started_before)):
            if value is not None and (
                not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None
            ):
                raise ValueError(f"{name} must be timezone-aware")
        if started_after is not None and started_before is not None and started_after > started_before:
            raise ValueError("started_after cannot be later than started_before")
        if protocol is not None and (not isinstance(protocol, str) or not protocol.strip()):
            raise ValueError("protocol must be a non-empty string or None")
        if source is not None and (not isinstance(source, str) or not source.strip()):
            raise ValueError("source must be a non-empty string or None")
        return tuple(
            item for item in self.captures
            if (protocol is None or item.protocol.casefold() == protocol.casefold())
            and (source is None or item.source == source)
            and (started_after is None or item.started_at >= started_after)
            and (started_before is None or item.started_at <= started_before)
        )
