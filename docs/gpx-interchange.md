# GPX 1.1 route interchange

RANGE supports GPX 1.1 import and export for timestamped route tracks.

- Export writes the route ID, latitude, longitude, optional elevation, and recorded timestamp.
- Import reads the first track and first track segment, preserving timestamped fixes and optional elevation.
- Untimed points, invalid coordinates, and malformed XML are rejected.
- GPX does not carry RANGE packet observations, radio metrics, GPS accuracy in this implementation, or proof of packet-to-position correlation.

Keep the original GPX file when provenance or third-party editing history matters.
