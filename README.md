# NOTORYX RANGE

**Status:** Measurement core, repeatable profiles, and deterministic planning in development  
**Role:** Repeatable field testing and RF/network performance measurement.

## Mission

Provide a consistent way to test mesh links and devices in the field, capture comparable measurements, and produce reports that explain real-world performance rather than advertised range.

## Design goals

- Define repeatable test procedures for MeshCore, Meshtastic, and applicable Reticulum transports.
- Record packet delivery, latency, hop behavior, RSSI/SNR when exposed, retries, and test conditions.
- Capture device, antenna, firmware, region, frequency, power, and environmental metadata.
- Support stationary, mobile, and point-to-point test profiles.
- Export raw observations as well as readable reports.
- Separate measured results from estimates; never treat one test as universal range.

## Initial architecture

1. **Test profiles:** versioned procedures and acceptance criteria.
2. **Plans:** deterministic schedules derived from validated profiles.
3. **Collectors:** protocol-specific data capture with timestamped raw records.
4. **Session metadata:** hardware, firmware, antenna, configuration, location precision, and environmental notes.
5. **Analysis:** delivery ratio, latency distributions, link stability, and comparative summaries.
6. **Reports:** reproducible outputs with methodology and limitations.

## Milestones

- [x] Establish the Python package, CI workflow, and initial session/observation records.
- [x] Add baseline validation for timestamps, sequence uniqueness, finite measurements, and JSON-safe metadata.
- [x] Define versioned JSON Schemas for sessions, observations, and test profiles.
- [x] Calculate delivery/loss ratios and latency/RSSI/SNR/hop summaries without imputing missing telemetry.
- [x] Preserve failed attempts and session/observation metadata in CSV and JSON exports.
- [x] Provide editable stationary, mobile, and point-to-point reference profiles with validation.
- [x] Generate deterministic transmission schedules from validated profiles.
- [ ] Add protocol-specific MeshCore/Meshtastic collectors and live capture.
- [ ] Add imported-data workflows and session comparison reports.
- [ ] Add route/GPS capture and mapping exports.
- [ ] Validate procedures across multiple devices and firmware versions.

## Repeatable profiles and plans

RANGE includes editable starting profiles for stationary baseline, mobile route, and point-to-point testing. They define a test type, planned duration, packet interval, target packet count, required metadata, and (for mobile tests) a GPS sampling interval. Defaults are configurable templates, not regulatory standards.

The build_test_plan function validates required metadata and creates an immutable schedule with sequence numbers, timezone-aware scheduled timestamps, and offsets. The schedule is intent only: it does not transmit packets, create observations, or imply successful delivery. A collector must record each actual attempt independently.

## Measurement principles

Record raw data wherever possible, including failed transmissions and missing observations. Document antenna orientation, height, obstructions, weather, and movement. Compare like with like; do not rank devices from uncontrolled tests.

The analysis layer only summarizes values present in captured records. Missing RSSI, SNR, hop, and latency values remain unavailable; they are never silently replaced with estimates. Automated tests prove software behavior, not real-world RF performance.

## Integration

RANGE is independently usable. It can later export georeferenced observations to NOTORYX ATLAS and use NOTORYX LAB hardware/firmware records through documented, versioned interfaces.

## Current state

The repository contains a working Python measurement foundation, validated reference profiles, deterministic plan generation, and automated unit tests. Protocol hardware adapters, live RF collection, GPS route capture, and real-world field validation are not yet implemented. No device-performance or field-range claims are made.
