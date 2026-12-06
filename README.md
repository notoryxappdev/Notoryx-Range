# NOTORYX RANGE

**Status:** Measurement core, repeatable profiles, deterministic planning, and collector contracts in development  
**Role:** Repeatable field testing and RF/network performance measurement.

## Mission

Provide a consistent way to test mesh links and devices in the field, capture comparable measurements, and produce reports that explain real-world performance rather than advertised range.

## Architecture

1. **Profiles and plans:** versioned procedures and deterministic schedules.
2. **Collectors:** protocol adapters implement a shared transport-neutral contract.
3. **Session metadata:** hardware, firmware, antenna, configuration, location precision, and environmental notes.
4. **Analysis and reports:** summaries derived only from captured observations.

## Milestones

- [x] Establish the Python measurement core, validation, schemas, exports, and CI.
- [x] Add stationary, mobile, and point-to-point reference profiles.
- [x] Generate deterministic transmission schedules from validated profiles.
- [x] Define a protocol-neutral collector contract and validate adapter observations.
- [ ] Implement real MeshCore and Meshtastic collectors with documented telemetry mapping.
- [ ] Add imported-data workflows, session comparisons, and route/GPS mapping.
- [ ] Validate procedures across multiple devices and firmware versions.

## Collector contract

Future adapters implement the Collector protocol: expose declared capabilities, open a session, transmit a planned sequence, return a validated Observation, and close cleanly. CollectorCapabilities explicitly declares whether RSSI, SNR, hop count, and GPS are available. Unsupported measurements remain absent; adapters must not infer them.

The contract is not a live adapter. No radio is opened and no RF transmission occurs in this package today. The example collector in tests is a software fixture only, not evidence of protocol or hardware compatibility.

## Measurement integrity

Preserve failed attempts and raw metadata. Keep planned events distinct from attempted transmissions and received packets. Missing RSSI, SNR, hop, latency, and GPS values remain unavailable. Automated tests establish software behavior, not field performance.

## Integration

RANGE is independently usable. Future versioned exports may connect georeferenced observations to NOTORYX ATLAS and hardware/firmware records to NOTORYX LAB.

## Current state

RANGE has validated session and observation models, repeatable profiles, deterministic planning, protocol-neutral collector contracts, analysis, and exports. Real protocol adapters, live RF collection, GPS route capture, and field validation remain unimplemented. No device-performance claims are made.
