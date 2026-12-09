# Z21 LAN Protocol

The Z21 LAN protocol (UDP) as we use it here. The library is `scripts/z21.py`.

The Z21 IP address and port are not fixed in this document: they live in the saved
configuration (`z21.host`, `z21.port`), editable from the dashboard, with
`192.168.1.111:21105` as fallback in the code. Default port 21105/UDP.

The notes below were measured on a **Z21 White** (hardware type `0x0203`); that
version's limitations are flagged where they matter.

## Hardware behaviour

### Track power at power-on

The Z21 always reports **track power ON** when it powers up, whatever the state was before.
The application handles it without surprises: the backend detects the real state with the
health check, badge and button reflect it, and the locomotives do not start again because
the speed in the backend stays 0. It is the manufacturer's safe default.

### Health check

The backend probes the Z21 every 5 seconds. A single missed reply does not mean offline:
it takes **two consecutive failures** before declaring it offline, otherwise an isolated
timeout made the badge blink (and the grace period avoids reopening the connection for
a lost packet). A success resets the counter. The detection time is therefore double
the interval.

## Packet format

- length and header in little endian
- header `0x0040` for the X-Bus tunnel (XpressNet commands)
- XOR as checksum for XpressNet commands

## Timeouts

- info commands: immediate reply
- movement commands: no reply (fire and forget)
- default timeout 2 s; after that it is a per-call parameter: 1 s for a command, 0,25 s for
  polling, where a slow read must not stop the cycle

## Implemented LAN commands

1. `LAN_GET_SERIAL_NUMBER` (0x10): serial number
2. `LAN_GET_HWINFO` (0x1A): hardware and firmware
3. `LAN_GET_STATUS` (0x85): system status and telemetry (see `docs/MOTOR_LOAD_MONITORING.md`)
4. `LAN_X_GET_LOCO_INFO` (X-Bus 0xE3 0xF0): full state of a locomotive
5. `LAN_X_SET_LOCO_DRIVE` (X-Bus 0xE4 0x13): movement
6. `LAN_X_SET_LOCO_FUNCTION` (X-Bus 0xE4 0x20-0x28): functions F0-F28
7. `LAN_X_SET_STOP` (X-Bus 0x80 0x80): emergency stop
8. `LAN_X_SET_TRACK_POWER` (X-Bus 0x21 0x80/0x81): power on/off

## Reading the state of a locomotive (0xE3 0xF0)

Request:

```
[0xE3] [0xF0] [MSB addr] [LSB addr] [XOR]
```

Reply (measured: address 5, speed 0, forward):

```
ef 00 05 04 80 00 00 00 00 00 00 00 00 00 00 00 6e
[0xEF] [addr MSB] [addr LSB] [0x04] [speed/dir] [F0-F4] [F5-F12] [F13-F20] [F21-F28] ... [XOR]
```

The parsing is bit by bit over all 29 functions and is the basis of the controller state
synchronisation.

Two traps, both already solved in the library:

- **The address must be compared** with the requested one (`[1] & 0x3F` high, `[2]` low). A
  reply that arrives after a timeout belongs to the previous request, and without the
  comparison it is read as if it were of this locomotive.
- **The socket must be emptied before every send** (`_send_packet` calls `_drain_socket`),
  otherwise an expired reply is taken for the one of another call, including by the
  current check.

`_receive_packet` puts the timeout back as it was after every read, so a caller does not
inherit the previous one's timeout.

## Movement control (0xE4 0x13)

```
[0xE4] [0x13] [MSB] [LSB] [speed/dir] [XOR]
```

Bit 7 of the speed byte = direction (1 forward, 0 reverse), bits 0-6 = speed 0-126.

## Function control (0xE4 0x20-0x28)

| Group | Functions | Subheader |
|---|---|---|
| 1 | F0-F4 | 0x20 |
| 2 | F5-F8 | 0x21 |
| 3 | F9-F12 | 0x22 |
| 4 | F13-F20 | 0x23 |
| 5 | F21-F28 | 0x28 |

The Z21 does not answer with an ACK: the command is fire and forget.

**Trap**: every command sends the full state of the group, not the single bit. A byte
built from an old memory turns off the other functions of the same group, so before
sending, the state must be read from the station (`z21_manager._current_functions`). Without
that, an F1 turned on from another throttle (CLI, JMRI) goes off when pressing F0 on the dashboard.

## Emergency stop and track power

- `0x80 0x80` stops all locomotives
- `0x21 0x80` power off, `0x21 0x81` power on

## Behaviour of locomotives in a consist

- A locomotive in a consist **does not answer** commands to its individual address: it is
  standard DCC behaviour, not a fault.
- A consist **answers** to its virtual address and moves together the locomotives that
  are part of it.

Which consist contains which locomotives is a setting, not a fact of the protocol:
it lives in the saved configuration (`consists`), editable from the dashboard. Here only
the mechanism matters.

## Coexistence with JMRI

JMRI and the direct Z21 control can run together: both talk to the Z21 over UDP
on the same port. If two throttles drive the same locomotive the last command sent
wins. In case of strange interference, restarting Z21 or JMRI makes it disappear.

## Operations mode (POM)

**CV write** (0xE6 0x30):

```
[0xE6] [0x30] [addr] [EC|cv_msb] [cv_lsb] [value] [xor]
```

The Z21 does not send an ACK for success, only the error `0x61`: wait 500 ms and
silence counts as success. It works on ESU decoders and on Hornby TXS.

**CV read** (0xE6 0x30 with the verify trick):

```
[0xE6] [0x30] [addr] [E4|cv_msb] [cv_lsb] [0x00] [xor]
```

Reply: `[0x64] [0x14] [addr_msb] [addr_lsb] [VALUE] [xor]`.

Two hardware limits:

- It works only on ESU decoders, not on Hornby TXS.
- **The Z21 White does not support standard CV reading**, only this verify trick: the
  protocol offers no direct read. On the PC this means that a reimport of the
  speed table from the JMRI roster (`POST /api/speed-table/reimport/{consist_id}`) is
  an operation to do from the Mac.

The same hardware limit closes the road to per-locomotive telemetry: the Z21 White does not
expose RailCom Plus over LAN (`docs/MOTOR_LOAD_MONITORING.md`).

## Decisions and dead ends

- **A single UDP connection to the Z21**: the library is synchronous, one command at a time with its
  timeouts; state reading, telemetry and commands share the same socket.
- **Function polling starts only with a browser connected**: without a client there is no
  one to update and the traffic to the Z21 is useless.
- **RailCom Plus over LAN on the Z21 White: it does not exist**. Verified empirically with RailCom
  enabled on the decoder (CV29, CV106) and monitoring for 60 s: zero `0x0088` packets.
  It would take a Z21 Black or Pro.
