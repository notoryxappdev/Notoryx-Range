# NOTORYX RANGE

**Status:** Project foundation / research  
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

- [ ] Define a minimum common test record and protocol-specific extensions.
- [ ] Publish controlled stationary and mobile test procedures.
- [ ] Create a CSV/JSON schema and sample dataset.
- [ ] Build a first report generator from imported data.
- [ ] Add repeat-session comparisons and route/terrain annotations.
- [ ] Validate procedures across multiple devices and firmware versions.

## Measurement principles

Record raw data wherever possible, including failed transmissions and missing observations. Document antenna orientation, height, obstructions, weather, and movement. Compare like with like; do not rank devices from uncontrolled tests.

## Integration

RANGE can export georeferenced observations to NOTORYX ATLAS and use NOTORYX LAB hardware/firmware records to describe test configurations.

## Current state

This repository is a newly created project foundation. No test harness, field results, or device-performance claims are present yet.
