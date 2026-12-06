# NOTORYX RANGE

**Status:** Measurement core, repeatable profiles, deterministic planning, collector contracts, and session JSON interchange in development  
**Role:** Repeatable field testing and RF/network performance measurement.

## Mission

Provide a consistent way to test mesh links and devices in the field, capture comparable measurements, and produce reports that explain real-world performance rather than advertised range.

## Capabilities

- Validated session and observation records with raw metadata and failed attempts preserved.
- Versioned stationary, mobile, and point-to-point test profiles.
- Deterministic transmission schedules separated from real transport activity.
- Protocol-neutral collector contracts for future adapters.
- Analysis and JSON/CSV/Markdown exports based only on captured observations.
- Validated JSON session import for round-trip archival and exchange.

## Milestones

- [x] Establish the Python measurement core, validation, schemas, exports, and CI.
- [x] Add stationary, mobile, and point-to-point reference profiles.
- [x] Generate deterministic transmission schedules from validated profiles.
- [x] Define protocol-neutral collector contracts and validate adapter observations.
- [x] Add validated JSON session import and round-trip preservation.
- [ ] Implement real MeshCore and Meshtastic collectors.
- [ ] Add session comparison and route/GPS mapping.
- [ ] Validate procedures across multiple devices and firmware versions.

## JSON session interchange

Use session_to_json to serialize a validated session and session_from_json (or session_from_dict) to import it. Import reconstructs Observation and Session objects, then runs the same model validation used for newly created records. Unknown fields are rejected rather than silently discarded, timestamps must include timezone information, and failed packet attempts remain present.

## Measurement integrity

Plans are not transmissions. A collector result is not proof of delivery unless the adapter records a received event. Missing RSSI, SNR, hop, latency, and GPS values remain unavailable. Test fixtures are software-only and do not establish RF performance.

## Current state

RANGE has a validated measurement core, repeatable profiles, deterministic planning, collector contracts, analysis, exports, and validated JSON session import. Concrete radio adapters, live RF collection, GPS route capture, and field validation remain unimplemented.
