# RANGE measurement quality audit

The quality audit reports completeness warnings; it does not assign a radio-performance grade or modify observations.

- Packet-count warnings use a configurable attempt minimum.
- RSSI, SNR, latency, and hop-count coverage are calculated over successfully received observations.
- Missing recommended conditions are listed, not invented or silently filled.
- Sequence gaps and non-chronological observation timestamps are surfaced.
- If no packets were received, per-packet telemetry coverage is unavailable rather than zero.

Recommended condition fields are antenna, antenna height, frequency, transmit power, regulatory region, and environment. These are documentation prompts, not mandatory model fields. Adjust the audit thresholds to the test protocol and report the chosen thresholds alongside results.
