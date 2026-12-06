import pytest

from notoryx_range.collector_errors import (
    CollectorDisconnected, CollectorError, CollectorProtocolError, CollectorTimeout,
)


@pytest.mark.parametrize("error_type", [
    CollectorError, CollectorTimeout, CollectorDisconnected, CollectorProtocolError,
])
def test_errors_expose_structured_context(error_type):
    error = error_type("device did not respond", protocol="meshcore", recoverable=True, code="timeout")
    assert str(error) == "device did not respond"
    assert error.protocol == "meshcore"
    assert error.recoverable is True
    assert error.code == "timeout"


def test_error_context_is_validated():
    with pytest.raises(ValueError, match="protocol"):
        CollectorTimeout("timeout", protocol=" ")
    with pytest.raises(ValueError, match="recoverable"):
        CollectorError("failed", protocol="fixture", recoverable=1)
