"""Transport-neutral error types for protocol collector implementations."""


class CollectorError(Exception):
    """Base class for adapter failures with machine-readable context."""

    def __init__(self, message: str, *, protocol: str, recoverable: bool = False, code: str | None = None):
        if not isinstance(message, str) or not message.strip():
            raise ValueError("message must be a non-empty string")
        if not isinstance(protocol, str) or not protocol.strip():
            raise ValueError("protocol must be a non-empty string")
        if not isinstance(recoverable, bool):
            raise ValueError("recoverable must be a boolean")
        if code is not None and (not isinstance(code, str) or not code.strip()):
            raise ValueError("code must be a non-empty string or None")
        super().__init__(message)
        self.protocol = protocol
        self.recoverable = recoverable
        self.code = code


class CollectorTimeout(CollectorError):
    """A transport operation exceeded its configured deadline."""


class CollectorDisconnected(CollectorError):
    """The transport disconnected before the operation completed."""


class CollectorProtocolError(CollectorError):
    """A received frame or response violated the adapter's protocol contract."""
