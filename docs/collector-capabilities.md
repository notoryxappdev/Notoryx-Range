# Collector capability conformance

A collector's `CollectorCapabilities` declaration describes which telemetry
fields its adapter can actually populate. The
`validate_capability_observation` helper rejects RSSI, SNR, or hop values when
the collector declared that field unsupported.

A declared capability does not require a value on every observation. Missing
telemetry remains missing and must not be replaced with zero, a default, or an
estimate. GPS capability is reserved in the collector contract; GPS track data
continues to use the separate route-track model.
