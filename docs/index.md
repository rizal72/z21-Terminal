# Documentation index

The entry point to the project's docs: read this first, then the page that answers the question. Each
page holds how a part works, what was decided and why, the dead ends and the traps. What changed and
when is in [`../CHANGELOG.md`](../CHANGELOG.md), newest first. How the wiki is kept: the `llm-wiki`
skill.

## Hardware and Z21

- [Z21 LAN protocol](Z21_PROTOCOL.md): the Z21 commands as used here, their traps, and the hardware limits
- [Z21 telemetry](MOTOR_LOAD_MONITORING.md): what telemetry the Z21 gives, what the dashboard shows, and why per-loco load is impossible here
- [JMRI integration](JMRI_INTEGRATION.md): what the project still needs from JMRI, and why its HTTP API is not used
- [Camera PTZ](CAMERA_PTZ.md): how the camera is panned from the panel, and why ONVIF rather than the Tapo API

## Tracking and video

- [Computer vision and tracking](COMPUTER_VISION.md): how a loco is detected, how gates and Δt work and why, model formats and their traps
- [TensorRT, ONNX and CoreML](TENSORRT_OPTIMIZATION.md): which exported model the tracker loads, how to make one, and why an export can detect nothing
- [Remote video and audio](REMOTE_VIDEO.md): why the MJPEG lagged, how the newest-frame feed fixed it, how camera audio and WebRTC fit

## Consists

- [Consists](CONSISTS.md): what a consist is, lead/rear versus reference/adjust, gate timing, geometry, what the tracker can see
- [Virtual and DCC consist mode](VIRTUAL_CONSIST_MODE.md): how virtual mode differs from DCC, which code writes CV19, how speed compensation behaves
- [Consist Manager UI](CONSIST_MANAGER_UI.md): how the dashboard screen and its API list, create, edit and delete consists

## Speed tables and decoders

- [Speed Table Viewer](SPEED_TABLE_VIEWER.md): what the CV67-94 editor shows, how checkpoints and floats work, how a write reaches the decoder
- [Speed table recommendations](SPEED_TABLE_RECOMMENDATIONS.md): how Δt becomes weighted CV advice, and the tuning loop
- [Decoder speed table behaviour](SPEED_TABLE_DECODER_BEHAVIOR.md): ESU mfx versus NMRA rules, and the manual speed-matching method
- [Locomotives](LOCOMOTIVES.md): what failed or was repaired on locos 7 and 1, what stays unfixed and why, what to remember when reading their speed
- [Vendor manuals](MANUALS.md): which manual is on the Mac, what it covers and does not, where to download it again
- [CV3/CV4 editor](CV3_CV4_EDITOR.md): why momentum is edited from the dashboard, and the TEST-mode trap

## Analytics and database

- [The database](DATABASE_POSTGRES.md): where the single Postgres lives, how the configuration document is stored and seeded, backup and restore
- [Database schema](DATABASE_SCHEMA.md): which tables exist, what each event payload holds, the queries worth keeping
- [Analytics](ANALYTICS.md): what the tracker records per session, how downsampling keeps critical events, why the charts and reports are built this way

## Dashboard and backend

- [Web dashboard](WEB_DASHBOARD.md): how the dashboard is built, why the backend port stays 8000, the UI traps solved, how the optional assistant widget is configured and why its panel owns the keyboard
- [Locomotive pictures](LOCO_IMAGES.md): where loco pictures come from, how to regenerate them, how the picker works
- [Backend conventions](BACKEND.md): logging, ASCII output, import cycles, the missing-global bug

## Deployment

- [GPU deployment](GPU_DEPLOYMENT.md): how to run the backend on the Windows PC, and why it lives there

## Ideas

- [Future ideas](FUTURE_IDEAS.md): unbuilt ideas and the reasoning behind each

## Archive

[`archive/`](archive/) holds raw sources and history: executed plans, refactors, audits, abandoned hardware,
the changelog before the wiki. Never edited, with one exception: it was translated into English in place
and the January dates written as 2025 were corrected to 2026, nothing else changed (git history keeps the
Italian originals). A file enters only by moving, with the first line
`Historical, kept as a record. Not current.` Read it only when a page points there.

## Talks

[`../talks/README.md`](../talks/README.md): the tech talk and its deck. A separate area, outside the wiki
rules: no log entries, no lint.

## Outside the wiki

- [`../README.md`](../README.md): what the project is and how to run it
- [`../INSTALL.md`](../INSTALL.md): requirements and setup on macOS and the PC
- [`../README_CAMERA.md`](../README_CAMERA.md): camera credentials
- `manuals/`: vendor PDFs (Z21, decoders), raw reference. Local only, not in git (copyrighted); [Vendor manuals](MANUALS.md) lists them and where to download them again
