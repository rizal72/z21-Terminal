# Z21 Telemetry and Motor Load

What the Z21 exposes about the layout, what the dashboard shows, and the one thing that
cannot be built on this hardware.

## Track-level telemetry

`LAN_GET_STATUS` (0x85) is answered by `LAN_STATUS_CHANGED` (0x84) with 13 bytes:

| Offset | Field | Size | Meaning |
|---|---|---|---|
| 0-1 | MainCurrent | u16 | track current, mA |
| 2-3 | ProgCurrent | u16 | programming track current, mA |
| 4-5 | FilteredMainCurrent | u16 | filtered track current, mA |
| 6-7 | Temperature | u16 | Z21 internal temperature, °C |
| 8-9 | SupplyVoltage | u16 | input voltage, mV |
| 10-11 | VCCVoltage | u16 | logic voltage, mV |
| 12 | CentralState | u8 | status bits (power, estop, short circuit, programming) |

`z21.py::get_status()` parses all of it: the status bits from byte 12 and the telemetry
from bytes 0-11, returned under `telemetry`. (An earlier version read only byte 12 and
threw the rest away; that is fixed.)

Two unit traps:

- the two voltages arrive in millivolts and are divided by 1000 in the parser;
- the temperature is taken as whole °C, not divided. If a reading ever looks ten times too
  large, that line is the suspect.

## Endpoint

`GET /api/z21/telemetry` (`backend/routers/status.py`) returns the telemetry, the power and
emergency state, and a `quality_checks` block with human-readable `warnings`:

- supply voltage outside 14.0-18.0 V (DCC range)
- track current above 2000 mA (possible short circuit)
- Z21 temperature above 60 °C critical, 50-60 °C elevated

The failed call is the only case that answers `status: error`, and the frontend treats it
as "no data", not as a fault of the Z21.

## Frontend

Two popovers in the header, both polling the endpoint every 2 s:

- `TrackTelemetryPopover.jsx` on the power badge: track current, supply voltage, filtered
  current, power state, and the warnings.
- `Z21HealthPopover.jsx` on the health badge: temperature, VCC voltage, and the hardware and
  firmware identity of the Z21.

Desktop opens them on hover, mobile on tap with a backdrop. Both disable themselves when the
Z21 is offline, so the badge is not a dead end.

## What it is good for

- **Power quality**: a supply voltage drifting down means dirty track or a bad connection;
  a current spike means a short or too much load.
- **Preventive maintenance**: a voltage trend that falls over time is the cue to clean, and
  the Z21 temperature tells whether it is being worked hard.
- **Troubleshooting**: a derailment usually shows as a current spike followed by a drop to
  zero.

## Per-locomotive telemetry: not feasible on this hardware

The goal would be motor current, decoder voltage, decoder temperature and actual versus
commanded speed for each locomotive. ESU LokPilot and LokSound decoders support RailCom Plus
for exactly that, and most of the fleet has ESU decoders (the Hornby TXS has no RailCom at
all, the Zimo has RailCom but not RailCom Plus).

The Z21 White does not expose it. Tested with RailCom enabled on the decoder (CV29 bit 3 and
CV106) and a 60 s listen on subscription flag `0x00000008`: zero `0x0088` packets. RailCom
works internally (POM read and write work), it just never reaches the LAN. Per-locomotive
telemetry needs a Z21 Black or Pro.

The two scripts used for the test, `enable_railcom_plus.py` and `test_railcom_listener.py`, were removed
with the utils cleanup; git history keeps them.

### Not built, and why

A background listener with a `railcom_manager`, an address-keyed telemetry cache and
`/api/railcom/telemetry/{address}` plus a locomotive panel was designed but never written:
the hardware test above closed it before any code. Track-level telemetry covers the
"is the layout healthy" question and is what ships.

## Decisions and dead ends

- **Track-level telemetry only**: the Z21 gives it for free, parsing is a few lines, and it
  answers the maintenance questions that matter.
- **RailCom Plus per locomotive: dead end on Z21 White**. Reopen only with a Z21 Black or
  Pro on the desk; do not retry it on the current hardware.
- **Warnings computed in the backend, not the frontend**: one set of thresholds, and the
  same answer for the browser and for a script that calls the endpoint.
- **Polling every 2 s**: the Z21 answers instantly, and the poll doubles as a heartbeat;
  the telemetry GET is filtered out of the access log so it does not drown the output.
