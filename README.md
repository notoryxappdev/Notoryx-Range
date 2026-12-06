# NOTORYX RANGE

**Status:** Measurement core and repeatable profile foundation in development  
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
2. **Collectors:** protocol-specific data capture with timestamped raw records.
3. **Session metadata:** hardware, firmware, antenna, configuration, location precision, and environmental notes.
4. **Analysis:** delivery ratio, latency distributions, link stability, and comparative summaries.
5. **Reports:** reproducible outputs with methodology and limitations.

## Milestones

- [x] Establish the Python package, CI workflow, and initial session/observation records.
- [x] Add baseline validation for timestamps, sequence uniqueness, finite measurements, and JSON-safe metadata.
- [x] Define versioned JSON Schemas for sessions, observations, and test profiles.
- [x] Calculate delivery/loss ratios and latency/RSSI/SNR/hop summaries without imputing missing telemetry.
- [x] Preserve failed attempts and session/observation metadata in CSV and JSON exports.
- [x] Provide editable stationary, mobile, and point-to-point reference profiles with validation.
- [ ] Add profile-driven test execution and protocol-specific MeshCore/Meshtastic collectors.
- [ ] Add imported-data workflows and session comparison reports.
- [ ] Add route/GPS capture and mapping exports.
- [ ] Validate procedures across multiple devices and firmware versions.

## Repeatable profiles

RANGE includes editable starting profiles for stationary baseline, mobile route, and point-to-point testing. They define a test type, planned duration, packet interval, target packet count, required metadata, and (for mobile tests) a GPS sampling interval. These defaults are configurable templates, not regulatory standards or claims of universal best practice.

Before starting a test, callers can use `validate_profile_metadata` to identify missing required metadata. The function reports missing keys; it does not fabricate values. Mobile profiles require a GPS sample interval, but GPS availability and quality must still be recorded by the collector.

## Measurement principles

Record raw data wherever possible, including failed transmissions and missing observations. Document antenna orientation, height, obstructions, weather, and movement. Compare like with like; do not rank devices from uncontrolled tests.

The analysis layer only summarizes values present in the captured records. Missing RSSI, SNR, hop, and latency values remain unavailable; they are never silently replaced with estimates. A successful automated test proves software behavior, not real-world RF performance.

## Integration

RANGE is independently usable. It can later export georeferenced observations to NOTORYX ATLAS and use NOTORYX LAB hardware/firmware records through documented, versioned interfaces.

## Current state

The repository contains a working Python measurement foundation, validated reference profiles, and automated unit tests. Protocol hardware adapters, live RF collection, GPS route capture, and real-world field validation are not yet implemented. No device-performance or field-range claims are made.
