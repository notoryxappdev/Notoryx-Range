"""Content digests for received capture bundles."""
import hashlib
import hmac
import re

from .received_capture import ReceivedCapture, received_capture_to_json

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def received_capture_sha256(capture: ReceivedCapture) -> str:
    """Return a deterministic SHA-256 digest of the complete serialized capture."""
    if not isinstance(capture, ReceivedCapture):
        raise ValueError("capture must be a ReceivedCapture")
    payload = received_capture_to_json(capture).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def verify_received_capture_sha256(capture: ReceivedCapture, expected_digest: str) -> bool:
    """Verify a lowercase SHA-256 hex digest; malformed digests are rejected."""
    if not isinstance(expected_digest, str) or not _SHA256.fullmatch(expected_digest):
        raise ValueError("expected_digest must be a lowercase 64-character SHA-256 hex digest")
    actual = received_capture_sha256(capture)
    return hmac.compare_digest(actual, expected_digest)
