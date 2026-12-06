# Meshtastic packet normalization

`normalize_meshtastic_packet` converts a received packet dictionary from the
official Meshtastic Python API into an immutable, typed record. The caller
supplies an aware `received_at` timestamp captured when the callback receives
the packet. Raw `decoded.data.payload` bytes are preserved without decoding
or rewriting.

The normalizer copies packet ID, sender ID, port number, channel, RSSI, and SNR
when present. Missing telemetry remains `None`. It does not infer transmit
time, latency, delivery acknowledgment, or hop count. It does not open a
Meshtastic interface or send packets.

The official Python API documents `meshtastic.receive` and
`meshtastic.receive.data` callback packet dictionaries and the raw
`decoded.data.payload` field:
https://python.meshtastic.org/
