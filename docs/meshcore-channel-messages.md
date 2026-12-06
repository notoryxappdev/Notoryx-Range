# MeshCore channel-message parsing

`parse_channel_message` handles Companion notification types `0x08`
(standard) and `0x11` (V3). It validates the minimum header, decodes the
little-endian Unix timestamp as UTC, validates UTF-8 message text, and for V3
decodes signed SNR in quarter-dB units.

The path-length value is preserved as received and is not interpreted as a hop
count. This parser handles channel messages only; contact messages and binary
channel datagrams have separate formats. No transport or radio I/O is included.

Packet layouts are documented in the
[MeshCore Companion Protocol](https://docs.meshcore.io/companion_protocol/).
