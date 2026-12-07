# Remote video: latency and plan

Phase 1 (a shared capture keeping only the newest frame) is in the code; phase 2 (WebRTC
passthrough) is planned. The measurements below record the problem phase 1 fixed.

## The problem

A loco light toggled in the UI appeared in the video about 30 s later. Measured 2026-11-05 from
outside the house, panel open and closed:

| Measurement | Panel open | Panel closed |
| --- | --- | --- |
| `tailscale ping` | 1.14 s | 0.46 s |
| `/api/status` | 2.0-2.3 s | 1.7 s |
| MJPEG stream | 0.40 fps, 594 kbit/s | 1.70 fps, 2.7 Mbit/s |
| Frame | 195 KB, 1280x720 | same |

The path carried ~2.7 Mbit/s. The feed offered 30 fps x 195 KB, about 47 Mbit/s,
and never dropped a frame. The generator read the RTSP stream in lockstep with
the HTTP response: when the client was slower, the `yield` blocked, the RTSP
buffer filled, and the stream fell behind at about 0.94 s per second. Thirty
seconds of lag after half a minute.

The stream also saturated the home uplink: the RTT halved when the panel was
closed, so the bufferbloat slowed the control WebSocket too.

## Architecture

- **Tracking daemon**: its own `cv2.VideoCapture`, `fps.active = 30`
  (`fps.idle = 1`), GPU inference. This is the recognition path and stays at
  full rate; nothing here touches it.
- **Video feed** (`backend/video_feed.py`, phase 1): one shared `VideoCapture`
  for every viewer, a reader thread keeping only the newest frame, viewer
  refcount. Each viewer gets its own generator, overlay drawing and JPEG encode,
  so its rate adapts independently.
- The "Frame Queue Sharing" that an older `COMPUTER_VISION.md` described is no longer in the
  code and must not come back: a queue between the two pipelines couples their rates, so a slow
  viewer could stall recognition.

RTSP connections: 2 (tracking + feed), whatever the number of viewers, plus one
while somebody listens to the audio. Before phase 1 it was 2 + (viewers - 1).

## Camera audio

Off by default: the `Audio` button on the video panel opens `/ws/audio`
(`backend/audio_feed.py`). With no listener there is no process and no camera
connection. One `ffmpeg` serves every listener and copies the camera's G.711
A-law (8 kHz mono, 64 kbit/s) without re-encoding; the browser decodes and
schedules it (`web/src/hooks/useCameraAudio.js`). `ffmpeg` must be on the `PATH`
of the backend host, and the microphone enabled in the camera's app: anyone who
can open the dashboard can then hear the room.

- **Audio takes the other stream.** TP-Link documents two concurrent connections
  per stream (`stream1`, `stream2`); tracking and video feed use both of the
  configured one. TP-Link also states a limit of three local viewers, so watching
  from the Tapo app on the home LAN while somebody listens may be refused.
- **Measured 2026-12-06**: with two `stream2` sessions open, a third worked on
  either stream; `stream1` carries 1.24 Mbit/s of video, discarded by `ffmpeg`,
  against 0.43 on `stream2`; audio arrives at 7999 B/s, no drift.
- **The camera sends nothing to an audio-only session**
  (`-allowed_media_types audio`), so the video is always downloaded.
- **Latency**: a whistle commanded to the Z21 was received from the camera about
  0.3 s later on the LAN (same date). Audio and MJPEG video are separate
  channels: nothing synchronises them.
- **No AudioWorklet**: the dashboard is also served over plain `http` on the LAN,
  which is not a secure context.
- **While audio plays, the tracking boxes move a little less smoothly** (seen by
  eye 2026-12-06 with the backend on the Mac and on the PC; cause not
  investigated). Turning audio off restores it.
- **Installing on the PC**: `winget install Gyan.FFmpeg`; `start-backend.ps1`
  re-reads the `PATH` from the registry, so the scheduled task finds it without a
  reboot.
- **The browser must not resample frame by frame.** Playing each 100 ms frame as
  an 8 kHz buffer clicked ten times a second on Chrome and Safari: every buffer is
  converted on its own and the joints do not match. The hook upsamples to the
  context's rate itself, continuously, and schedules whole frames.
- **The camera mutes what it takes for background noise**, to digital zero, before
  the audio leaves it: sound comes and goes, and nothing downstream can restore it.
  Measured here 2026-12-06 with a locomotive running and sounding. On the TP-Link
  community (2026) owners report no app setting to disable the suppression, and
  that beta firmware reducing it was provided for some models only.

## Phase 1: latest frame, automatic rate

- `_LatestFrame` in `video_feed.py`: one `VideoCapture`, a daemon reader thread
  doing `read()` continuously, latest frame under a lock, opened by the first
  viewer and closed by the last (the reader notices the stop between two reads;
  a hung read can delay the close beyond the RTSP timeout the capture asks for);
  reconnect with a 2 s backoff.
- `generate_video_frames`: copies the latest frame, draws gates/delta-t/debug
  boxes, encodes JPEG at quality 65, yields; sleeps only when the send took
  less than `1/fps.video_feed`. That value is a **ceiling**, not a target, so
  the stream adapts by itself: high on the LAN, low remotely, always live.
- No resize: the gate editor maps clicks against the image's native size
  (1280x720). A scaled stream would break stored gate coordinates.
- Before the first frame the feed sends `Connecting to camera...`; `Video stream
  unavailable` only if no frame arrives within 5 s. The RTSP handshake on the
  PC takes about 3 s, which is what the old text reported as a failure. The
  error frame uses the camera resolution, so the panel does not change shape.
- After the first frame a stalled capture **repeats the last frame once per
  second** as a keepalive: no black error frame lands on a running video, and a
  real camera outage looks like a frozen image. The reader logs a `frame gap` of
  more than 2 s, which is how a camera stall is diagnosed. It cannot see a
  stalled **event loop**: the reader thread keeps reading while no chunk is
  sent, because each chunk is sent from the loop. Any blocking call on the loop
  (a Z21 request waiting for a reply, a synchronous query) freezes every viewer
  for its duration and drops the frames in between. Diagnose it from outside:
  timestamp each frame of `/api/video_feed` and probe an async endpoint such as
  `/api/debug-status` every 50 ms; the 1 s freeze at every delta-t was found
  this way (`docs/COMPUTER_VISION.md`, "The one-second freeze, and how it was found"). Still on the loop: the
  tracking daemon opens and reads its own capture there; the deferred fix is in
  `docs/FUTURE_IDEAS.md`, "Camera I/O off the event loop".
- The frontend reloads the MJPEG source after 2 s on error, with a cache-buster,
  because the browser does not reopen a dropped MJPEG connection by itself.
- No manual switch when leaving or entering the house: nothing to configure.

Quality 65 keeps each frame small enough for a home uplink, where bandwidth
bounds the rate; on the LAN the ceiling of 30 applies.

Acceptance tests, passed from an external network:

1. Panel open: fps and bitrate acceptable, and the RTT stays close to the closed
   value; if it climbs back, the uplink is still saturated.
2. End to end: the light change reaches the video within the 2 s target.
3. The tracking log still shows 30 fps active / 1 idle; gates and delta-t work;
   the debug boxes are aligned with the image.
4. Two viewers: both live, neither slowing the other.

Deploy: backend only, `git pull` + `z21-restart` on the PC, no frontend rebuild.

## Phase 2: WebRTC passthrough

Phase 1 fixes the lag, but the remote frame rate stays bounded by the JPEG size
over the uplink: about 3 fps at 720p. Real remote video needs the camera's
H.264, not a re-encoded JPEG.

Surveyed 2026-11-05; versions and facts from the projects' own docs:

- **MediaMTX 1.21.3** (25 Oct 2026): single `mediamtx.exe`, WebRTC/WHEP,
  LL-HLS, RTSP; ships `reader.js` to embed a WHEP stream in our own page;
  internal users / HTTP / JWT auth; Windows service via WinSW.
- **go2rtc 1.9.15** (25 Oct 2026): single Windows binary, RTSP->WebRTC/MSE/HLS,
  better codec auto-negotiation, but no built-in auth and no Windows service
  recipe.
- **Audio is free**: the camera's PCM A-law (G.711) passes through WebRTC
  untouched in both (MediaMTX lists G711 PCMA/PCMU; go2rtc accepts PCMA and
  only resamples when the rate differs). No transcode, no FFmpeg.
- **Network**: `tailscale serve` proxies HTTP to localhost and forwards TCP only,
  so it cannot carry the WebRTC UDP port (8189 in MediaMTX). Connect to the
  Tailscale IP directly: no proxy, no STUN/TURN. Open the Windows firewall for
  UDP 8189 and set `webrtcAdditionalHosts` to the tailnet address if the ICE
  candidate picks the LAN IP.
- **Browsers**: WebRTC on Chrome, Firefox, Safari 14+ (iPhone Safari 17.1+);
  MSE not on iPhone, so keep LL-HLS as the iOS fallback. Serve page and WHEP
  over the same scheme (HTTPS page, HTTPS WHEP).
- **Not worth it now**: WebTransport became Baseline in March 2026 and WebCodecs
  in Safari 26.0, but no off-the-shelf camera product uses them; MoQ is still a
  draft. Revisit when an embeddable player exists.
- **The real cost**: gates, delta-t panel and debug boxes are drawn by the
  backend into the JPEG today. With H.264 they must be drawn client-side:
  `<video>` plus an `<svg viewBox="0 0 1280 720">` absolutely positioned over
  it, sized from `video.videoWidth/videoHeight` once metadata is available, and
  a canvas redrawn in `requestVideoFrameCallback` for the boxes. That is the
  bulk of the work, not the transport.

Steps, on the PC at home:

1. Install MediaMTX (or go2rtc) on the PC, point it at `stream2`, credentials in
   `config.local.json`.
2. Open UDP 8189 (or go2rtc's 8555) in the Windows firewall and connect over
   the tailnet IP; verify WebRTC and audio from outside.
3. Prototype the client-side overlay: gates, delta-t text, debug boxes, using
   the tracking data already arriving on the WebSocket.
4. Keep the MJPEG endpoint as a fallback; the gate editor keeps using it.
5. Rebuild and deploy the frontend, then update this page and the changelog.

## Hosting modes

Three modes, not one. The code is the same; what changes is which machine holds
the camera and the Z21 on its own LAN. The configuration and the events are one
set, in the Postgres database on the always-on host, whichever host runs the
backend; only one backend writes at a time (`docs/DATABASE_POSTGRES.md`).

- **Remote, primary: the PC at home.** Fixed, always on, GPU with TensorRT,
  camera and Z21 on its LAN. Backend and sidecar live here. This is the host for
  demos and for watching from outside, and the one the phase 2 sidecar is
  installed on first.
- **At home: the Mac.** Tests and demos for friends without powering the PC at
  all. The Mac is on the home LAN, so camera and Z21 are local. Same code, same
  sidecar if wanted, same database. Never run both backends at once on the same
  layout.
- **Future, to evaluate: the Mac left on at home as a server,** watched from a
  phone while away. Technically the same as the second mode, since the Mac is on
  the home LAN, but it needs the backend and the sidecar as launchd agents rather
  than a tmux session, the Mac kept awake with the lid closed (energy settings or
  `caffeinate`), and Tailscale up. Decide later, on power draw and reliability.

In every mode the host is the machine with the camera on its own LAN. A machine
reaching the camera over Tailscale can stream but not do recognition well: the
Mac in the office measured 2.1 fps from the camera against the LAN's 30.

## Not doing

- Merging the viewer capture with the tracking capture.
- Resizing the MJPEG stream while the gate editor depends on native coordinates.
- Lowering `fps.active` to save bandwidth: recognition stays at full rate.
- **A relay between the camera and everything else (MediaMTX, go2rtc), or one reader in the backend
  feeding tracking, video and audio**: weighed and dropped. The relay is one more process to start and
  keep alive on every host, and the single reader ties recognition to video and audio, which fail
  separately today. The gain is not felt: the camera connections stay on the home LAN, so fewer of
  them frees no upload, and the remote frame rate is bounded by the JPEG over the uplink, which only
  phase 2 (H.264 to the browser) changes. If audio ever makes the boxes too jerky, investigate that
  alone (the load of `ffmpeg`, the third connection) instead of restructuring the capture.
