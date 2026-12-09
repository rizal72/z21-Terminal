# Future Ideas

Unplanned ideas, not on the roadmap. None of them has been decided: they are here so that the
reasoning holds if one becomes useful again. What has been built or discarded lives in
the page that owns it, not here.

## Notifications

### Telegram or email

Remote notifications for critical events:

- no gate crossing for X minutes (consist stopped or derailed)
- |Δt| beyond 2,0 s for more than 30 s (speed matching failed)
- backend crash, or unexpected power off from the Z21

Config: bot token and chat id for Telegram, or SMTP. UI: on/off per event type and a
test button. Optional and disabled by default. The credentials go in
`config.local.json`, which is gitignored.

### Push notifications on the PWA

Browser Push API with a service worker, so the notification arrives even with the dashboard in
the background. Useful when you are away from the layout.

## Data and sessions

### Session replay

Review a past session as if it were live: time slider, play/pause, speed
1x/2x/5x, with the Δt panel and the positions overlaid. It helps to understand what happened
when the Δt jumped, to show how Virtual Mode works, to compare before and after
a calibration.

### CSV/JSON export of sessions

The `events` table is already structured, so it is more a UI job than a data job.

### Sync speed table from database to JMRI roster

`sync_speed_table_to_jmri.py`, to run on the Mac that holds the roster: it reads CV67-94 from
the database, writes them into the locomotive XML (`<CVvalue name="N" value="V" />`), with a backup
of the file first. It removes the programming track for the Hornby TXS, which cannot be read in POM, and
keeps the roster consistent with the reimport.

Against: JMRI must be closed during the write, or it may overwrite the file. It requires SSH to
the PC, and the PC venv for the query.

## Control

### Autopilot

Gradual ramp instead of the 0-60 jump: progressive acceleration and deceleration, profiles
"aggressive", "soft", "realistic". Less mechanical stress and more credible operations.

### Virtual stations and scheduled stops

A gate becomes a station: "consist 11, stop at gate 1 for 10 s, then continue". Automatic
stop, countdown, resume at the previous speed, with a route builder that orders the
gates.

### Speed limit zones

Interval between two gates with a speed cap, applied automatically from the YOLO
position. Useful for tight curves, tunnels, problematic sections.

### Locking a consist

One consist, one controller: whoever takes it locks it, the others see it read-only, with
release after 5 minutes of inactivity and a forced unlock. Today two devices can
command the same consist and the last command wins.

### Session sharing with QR code

The host shows a QR, the guest scans it and opens the same synchronized dashboard, with
temporary tokens and an optional password.

### Spectator mode

Read-only dashboard for visitors: video, Δt, positions, no controls. Useful for
a stream or to show the layout without the risk of accidental commands.

## Maintenance and diagnostics

### Decoder health

Periodic read of CV2, CV5, CV19, CV29 and comparison with a saved baseline: a value that
changes is a suspected reset or a corruption. "restore from baseline" button. It only makes sense
for decoders that can be read in POM, so not for the Hornby.

### Function test mode

Cycle F0-F28 with 1 s on and 1 s off, and the operator marks which functions do not respond.
It produces a report per locomotive.

### Backup and restore of all CVs

"Backup all CVs" into a JSON file per locomotive, with a list of backups, comparison between two and
restore. A safety net before experimenting on CVs, and disaster recovery after an accidental
decoder reset.

## Technical improvements deferred

### Camera I/O off the event loop (tracking daemon)

No camera read on the FastAPI event loop, so a slow or missing camera does not
delay the dashboard commands.

Context measured 2026-12-03: the tracking daemon is an asyncio task on the same loop that
serves WebSocket, HTTP and the MJPEG chunks. It opens the camera (`setup_rtsp_stream`), reopens it after
an error (`reconnect_rtsp_stream`) and reads every frame synchronously. With a healthy camera
the opening blocks the loop for about 2,3 s at every daemon start (dashboard opening, change
of gate or consist, model change from Settings) and the video stops. With a slow or
missing camera every opening, reconnection or read can block up to the RTSP timeout (5 s), and
while the loop is stuck the commands wait too, stop included.

Minimal proposal: `await asyncio.to_thread(setup_rtsp_stream, ...)` and the same for the
reconnection; it removes the block at startup, not the one on reading. Complete: the daemon
reads the camera from its own thread that keeps the last frame, as the video feed
already does (`_LatestFrame` in `video_feed.py`).

Against: the complete version touches the heart of tracking (frame timing, idle at
1 FPS, reconnection, watchdog) and must be tested by disconnecting the camera with the trains moving.
Deferred so as not to take risks before a demo.

## Order of magnitude

- **Fast**: Telegram notifications, autopilot, function test mode (they use commands and events that
  already exist).
- **Medium**: session replay, consist locking, decoder health, session export.
- **Large**: stations and routes, spectator mode with authentication.
- **Blocked by hardware**: per-locomotive telemetry, which requires a Z21 Black or Pro
  (`docs/MOTOR_LOAD_MONITORING.md`).
