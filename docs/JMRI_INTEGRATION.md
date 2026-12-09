# JMRI Integration

How z21-Terminal and JMRI relate: who owns what, and what still needs JMRI.

## What is already independent

- **Speed table CV67-94**: lives in the Postgres database (`locomotive_speed_table`), editable
  from the web UI.
- **Consist management CV19**: the Virtual/DCC Mode toggle writes CV19 on its own.
- **Locomotive metadata**: name, decoder, colour, CV profiles in the saved configuration.
- **Consist configuration**: lead and rear in the saved configuration; the operating mode
  lives in the `consist_state` table, which is the row the speed path reads.
- **Consist CRUD**: create, edit, delete from the web UI.
- **Terminal controller**: `scripts/z21_controller.py` reads locomotives, function labels
  and consists from the saved configuration, and the mode from `consist_state`. It never
  opens the JMRI files.

## What JMRI still does

- **Creating a new locomotive**: done in DecoderPro (DCC address, decoder, CVs), then
  `scripts/utils/import_single_locomotive.py` brings it into the saved configuration and the
  speed table. It is not a runtime read: after the script you reload the roster from the
  dashboard (`POST /api/reload-roster`).
- **Re-importing CV67-94**: `POST /api/speed-table/reimport/{consist_id}` reads the JMRI
  roster XML, so it is a Mac operation; on the PC the roster is not there and it returns 404
  with a message that explains why.

The function labels F0-F28 live in the saved configuration
(`locomotives[address]['functions']`): they are no longer read from the roster, neither by
the dashboard nor by the CLI.

JMRI is only needed for the initial setup of a locomotive, never during daily use.

## Coexistence

- The dashboard does not require JMRI to be on: the roster comes from the saved
  configuration, and the JMRI XMLs are only the fallback when that has no locomotives. The
  CLI has no fallback: without a database it stops, because the seed supplies wrong
  addresses.
- The two can run together: both talk to the Z21 over LAN (UDP 21105) and the last command
  sent wins.
- Any conflicts are settled by restarting Z21 or JMRI.
- **Polling**: with a browser connected the dashboard re-reads the functions from the Z21
  every 2 s, so a key pressed on JMRI or on the CLI shows up on its own within that time. It
  only runs if a client is there, it stops if the Z21 does not answer, and it does not start
  in the 1,5 s after a command sent by us. Current is already read every 500 ms.
- Speed and direction: better to command them from one place only, Python or JMRI, not from
  both at once.

## Complementarity

| Feature | JMRI | z21-Terminal |
|---|---|---|
| Decoder configuration (CV) | DecoderPro | speed table CV67-94 |
| Consist management (CV19) | DecoderPro | Virtual/DCC Mode toggle |
| Programming track | yes | no, future |
| Roster and consist management | yes | consist CRUD |
| Locomotive control | throttle UI | terminal controller + dashboard |
| Scripting | Jython | Python 3 |
| Functions F0-F28 | yes | yes |
| Function labels | roster XML | saved configuration |

## JMRI files

- roster: `/Users/<utente>/Library/Preferences/JMRI/<layout>.jmri/roster/`
- one XML per locomotive, with the configured CVs, file name `Nome_Locomotiva.xml`, backup
  `*.xml.bak`

Note: the layout folder changes from installation to installation, so the exact path must be
read from the JMRI configuration, not from this document.

## JMRI's HTTP API: why we do not use it

The JMRI REST API was tried: roster, roster entry, power, consist and system connections
answer on `http://localhost:12080/json/...`. But the throttle requires WebSocket and
reading and writing CVs is not exposed in a standard way, so it does not cover what we need.
Hence the choice to speak the Z21 LAN protocol directly, which is the path used and tested,
and to read the XMLs for the setup only.

The WiThrottle protocol (port 12090) remains untried: it is not needed today, the dashboard
already controls the Z21.

## Decisions and dead ends

- **Reading the XMLs instead of the HTTP API**: the XMLs are always there, even with JMRI
  off; the API is not.
- **Throttle via JMRI REST: rejected**. It requires WebSocket, so control goes directly
  through the Z21.
- **CV read/write via JMRI REST: rejected**. There is no standard endpoint, and the Z21
  protocol in POM already works (with the hardware limits, `docs/Z21_PROTOCOL.md`).
- **A new locomotive is still a DecoderPro operation**: automating it would require reading
  the CVs, which the Z21 White does not allow directly.
