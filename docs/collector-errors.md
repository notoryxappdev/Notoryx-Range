# Collector error contract

Protocol adapters should translate library- and transport-specific exceptions
into RANGE's transport-neutral error hierarchy:

- `CollectorTimeout`: an operation exceeded its configured deadline.
- `CollectorDisconnected`: the connection ended before completion.
- `CollectorProtocolError`: a response or frame violated protocol rules.
- `CollectorError`: other adapter failures.

Every error carries a protocol identifier, a recoverability hint, and an
optional protocol/library code. The recoverability flag is descriptive; the
runner does not retry automatically. Adapters must not mark an operation
recoverable unless retrying is safe for that operation. In particular, an
uncertain send outcome must not be blindly retransmitted.
