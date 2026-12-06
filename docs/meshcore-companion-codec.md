# MeshCore Companion protocol helpers

The optional `meshcore_protocol` module contains pure byte codecs for a small
subset of the Companion protocol:

- `app_start_command` creates the App Start payload.
- `device_query_command` creates a Device Query payload with an explicit
  protocol-version byte (default 14).
- `parse_channel_data_received` validates and parses response type `0x1B`,
  including signed SNR scaled by four, little-endian data type, and opaque
  payload bytes.

These functions do not implement USB serial framing, BLE fragmentation,
connection management, command sequencing, or radio transmission. The
protocol's path-length field is preserved as metadata; it is not interpreted
as a route or hop count. See the
[MeshCore Companion Protocol](https://docs.meshcore.io/companion_protocol/)
for the upstream packet definitions.
