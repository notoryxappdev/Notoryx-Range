# MeshCore and Meshtastic collectors

Both collectors implement the `Collector` contract, so `execute_plan` can drive
them. Neither has been run against physical radios yet: treat their results as
unverified until a hardware test confirms them.

## Acknowledgement tracking (`acknowledgments`)

`AckTracker` records every send that expects an acknowledgement as an
`AckDeadline` and gives it exactly one final outcome:

| Outcome | Meaning | Counted as delivered |
|---|---|---|
| `acknowledged` | Matching ACK read before the deadline | Yes |
| `rejected` | Negative acknowledgement (for example `MAX_RETRANSMIT`) | No |
| `timed_out` | No matching ACK by the deadline | No |
| `disconnected` | The link dropped first; the real outcome is unknown | No |

ACKs that match nothing, arrive after their deadline, or repeat an earlier ACK
are kept (`unmatched`, `late`, `duplicates`) for audit and never counted.
Latency uses the radio's reported round trip when there is one, and otherwise
the host time from send to ACK; `latency_source` in the observation says which.

## MeshCore (`meshcore_collector`)

- `open` runs the Companion handshake: Device Query, then App Start. The
  firmware version from the Device Info reply becomes the collector's
  `firmware_version`.
- Each transmission is a direct text message (`CMD_SEND_TXT_MSG`) to one
  contact, given by the first 6 bytes of its public key. The radio replies
  `RESP_CODE_SENT` with a 4-byte expected-ACK tag and a suggested timeout in
  milliseconds; delivery is counted only when `PUSH_CODE_SEND_CONFIRMED`
  carries the same tag.
- The deadline is `ack_timeout_ms` if set, else the larger of the radio's
  suggested timeout and `min_ack_timeout_ms`.
- Channel messages are not used: MeshCore does not acknowledge them.
- `USBFrameTransport` wraps a pyserial-style port with the USB envelope. Any
  object with `send_frame`/`receive_frame` can be used instead (for example a
  BLE transport).

## Meshtastic (`meshtastic_collector`)

- Wraps an interface from the official `meshtastic` Python package. `open`
  subscribes to `meshtastic.receive` and `meshtastic.connection.lost`;
  callbacks are buffered in a bounded `ReceiveBuffer` and handled on the
  caller's thread.
- Each transmission is `sendData(..., wantAck=True)` to one unicast node.
  `ROUTING_APP` replies are matched by `requestId`:
  - `errorReason` `NONE` from the destination: acknowledged.
  - `NONE` from our own radio: an implicit ACK (a neighbour rebroadcast). It is
    counted in `implicit_acks` metadata only, never as delivery.
  - Any other reason: rejected.
- The ACK packet's RSSI, SNR, and hop count describe the return path, so they
  go into metadata (`ack_rx_rssi_dbm`, `ack_rx_snr_db`, `ack_hops`), not the
  observation's forward-link fields.
- Other packets heard during the run are kept as `ReceivedPacket` records.

## Not done yet

- Automatic reconnection and retry. Errors carry a recoverability hint, but an
  uncertain send is never retransmitted automatically.
- End-to-end tests with real radios and a hardware compatibility matrix.
