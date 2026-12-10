# NOTORYX RANGE

**Status:** Measurement foundation and comparative analysis in development  
**Role:** Repeatable field testing and RF/network performance measurement.

RANGE captures repeatable mesh link tests, preserves raw observations, and produces analysis that distinguishes measured values from unavailable telemetry.

## Current capabilities

- Validated sessions and observations, including failed attempts.
- Versioned stationary, mobile, and point-to-point profiles.
- Deterministic test plans and protocol-neutral collector contracts.
- MeshCore and Meshtastic collectors with acknowledgement tracking (not yet tested on radios; see [docs/collectors.md](docs/collectors.md)).
- JSON/CSV/Markdown session interchange and reporting.
- Direct session comparison when protocol and profile version match.

## Session comparison

Use `compare_sessions(baseline, candidate)` to compare delivery ratio and median latency. Delivery change is expressed in percentage points; latency change is candidate minus baseline in milliseconds. Protocol and profile version must match. Device IDs may differ, but the comparison notes that hardware differences can affect results. Missing latency remains unavailable.

Comparisons are descriptive, not statistical significance tests. Small sample warnings are included, and results should not be interpreted as universal range or device rankings.

## Measurement integrity

Plans are not transmissions. Software fixtures are not RF field tests. Missing RSSI, SNR, hop, latency, and GPS values are never imputed. Hardware validation requires real devices and documented test conditions.

## Roadmap

- [x] Measurement core, schemas, profiles, deterministic plans, collector contract, JSON import/export.
- [x] Session comparison with protocol/profile compatibility checks.
- [ ] Measurement quality and metadata completeness audits.
- [ ] Streaming archive import/export.
- [x] MeshCore and Meshtastic collectors with acknowledgement tracking (software only).
- [ ] Hardware validation of the collectors and field tests.
