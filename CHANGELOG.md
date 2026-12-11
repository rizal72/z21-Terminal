# Changelog

Project log, newest first. One entry per change worth knowing, with the why.
Format: `## [YYYY-MM-DD] type | title`, where type is one of feature, fix, decision, removal.
The period up to January 2026, in raw detail, lives in
[docs/archive/CHANGELOG_ARCHIVE.md](docs/archive/CHANGELOG_ARCHIVE.md).

## [2026-12-11] fix | The sound list of loco 7 is the E656 one

The list on the Mac was of class E645 and E646. Hornby publishes one for E656: whistles and horns carry
the same names and numbers, the other functions do not all match.

## [2026-12-11] feature | An assistant inside the dashboard, off unless configured

A chat panel answers questions about CVs, decoders, manuals and locomotive notes from the search
project, with sources, read only. It exists only when `VITE_CHAT_URL` is set in an ignored file, so the
public repository and a clone without the assistant look as before, and the dashboard never holds a
model key. While the panel is open no dashboard shortcut fires, because a sentence typed into it
would otherwise toggle test mode or drive trains, and Escape closes the panel instead of cutting the
track power. Making Escape the emergency stop from the chat was tried and rejected: people press it to
close a window.

## [2026-12-10] decision | The manuals of the decoders in use are on the Mac

An answer about a CV has to cite a manual, and three decoders in the roster had none here. The ESU
ones come under a personal-use licence with no public performance, one more reason they stay out of git.

## [2026-12-09] decision | Locomotive faults and repairs get a page of their own

The capacitor fault of loco 7 sat in a paragraph of the consist page, and the loco 1 repair was not
written anywhere; a cause that is not written down cannot be cited. Both now live in one page, per
locomotive, and the consist page only points to it. Current values stay in the database.

## [2026-12-09] decision | The documentation is in English, the archive included

Pages, READMEs, test and script docs were partly Italian, which would mix two languages in a search
index built over them; they are English now, and the talks stay Italian. The archive was translated in
place, content unchanged, and its January dates written as 2025 became 2026 (the repository starts in
December 2025); git history keeps the originals. Leaving it Italian or out of the index was rejected.
Emoji went from the live docs and stay in the archive, a record of how it was written.

## [2026-12-09] decision | Vendor manuals are listed on a page

With the PDFs out of git, a page says what each one covers, what it does not, and the vendor download
page to fetch it again, so the files can be rebuilt on any machine and the search index can cite them.

## [2026-12-09] decision | Vendor manuals leave git

The repository is public and the PDFs are copyrighted, so `docs/manuals/` is ignored and no longer tracked;
the files stay on disk and are read in place. What is already on GitHub stays: history was not rewritten.
Tracking them "for now" was rejected, since nothing but the Mac reads them.

## [2026-12-07] decision | One camera connection for everything, weighed and dropped

A relay (MediaMTX, go2rtc) or a single reader in the backend would cut the three camera connections to
one. Dropped: it adds a process to start on every host, or couples recognition to video and audio,
and the camera traffic stays on the home LAN, so the upload does not improve. Remote video stays
bounded by the JPEG over the uplink.

## [2026-12-07] fix | Changing the reference locomotive from the Consist Manager took effect only after a restart

The pair was saved but the speed compensation and the tracker kept the one read at startup, so
after a swap the correction would have gone to the old adjust locomotive and the delta-t sign
would have disagreed with it. A real change now updates the compensation and restarts the
tracker; a save that leaves the pair as it was does nothing new. An offline check covers it.

## [2026-12-06] fix | A gate passage keeps its first timestamp

A detection dropped for a few frames inside a gate counted as an exit, so the reappearance
registered a second, later passage and the delta-t used it when the other loco had not passed yet.
The gate now re-arms only when the loco is seen outside; an offline check covers it.

## [2026-12-06] fix | Switching virtual or DCC mode from the Consist Manager reached the decoders only

The form wrote CV19 and the configuration, but the runtime mode that speed commands follow kept the
old value, also after a restart, so the train ignored the throttle. It now takes the same path as
the controller's toggle; an offline check covers both directions.

## [2026-12-06] decision | The repository is public: docs clone over HTTPS

The repository was private at first and is now public, so the docs can point at a plain HTTPS clone.
The developer remote stays SSH.

## [2026-12-06] decision | Docs reorganised as an LLM wiki

The documentation follows the LLM wiki pattern: docs/index.md is the entry point, this file is the
log, and docs/archive/ holds raw sources that are read but not edited. The Jetson deployment guide was
archived because that hardware is not used.

## [2026-12-06] feature | Camera audio on demand

A new Audio button on the video panel, off by default, plays the camera's microphone through
/ws/audio. Nothing runs and no camera connection is opened while nobody listens. It needs ffmpeg on
the backend host, and start-backend.ps1 re-reads PATH so the scheduled task on the PC finds it.
Details and limits in docs/REMOTE_VIDEO.md.

## [2026-12-06] fix | Terminal controller: r reverses, as in the dashboard

The direction key is now r (was d), matching the dashboard where d toggles debug. Lowercase only,
Shift+R remains F17. The compact legend spells out r=reverse, joins the number keys into
1-0=10-100%, and reads Shift+A-Z=functions; the comma, dot and hyphen keys still drive F26-F28 and
show in the function list.

## [2026-12-05] removal | The stored configuration no longer carries comment keys

Every notes key is gone from the stored document and from config.seed.json: 16 plain notes keys plus
tracking.notes_yolo and tracking.notes_idle_timeout. They were comments in a JSON document, a
leftover of the years when the configuration was a file edited by hand; nothing read them and the
dashboard neither showed nor wrote them, so they could only drift from the values next to them. The
settings endpoint and consist creation no longer write notes, and the startup fallback no longer
inserts one, so the field cannot come back. What the notes explained lives in docs/CONSISTS.md and in
the code that owns the behaviour.

## [2026-12-05] fix | Consist 10 set back to its original pair

Lead 1 Gr.675 017 and rear 5 D645 014 (reference 5 at gate 3, adjust 1 at gate 4, threshold 5) in the
seed and the documentation, now that loco 1 is back from repair. The stored document follows when the
consist is saved from the dashboard, since a loco in a consist loses speed and direction there.

## [2026-12-03] fix | The video feed no longer freezes at every delta-t

Every speed command to a virtual consist froze the feed for about 1.1 s and dropped the frames in
between: every critical or synced delta-t with auto-compensation, and every start or stop from the
dashboard. set_loco_speed waited 0.5 s for a reply the Z21 never sends to a drive command, twice per
consist, on the event loop that also sends the MJPEG chunks; it now returns after sending. Measured
with an external MJPEG reader: before, 9 gaps of 1.0-1.15 s each matching a loop stall and a speed
command; after, at most 0.13 s around the same events. The panels drawn into the frame were not
involved.

The YOLO model is loaded once per backend process, at startup, on a worker thread, and shared by every
tracking daemon: ultralytics loads CoreML and TensorRT models lazily on the first predict, which ran
on the event loop and froze the feed about 1.2 s at the first movement after every daemon start.
Inference is a stateless predict, so successive daemons can share one model; cost, it stays resident
while the backend runs. Deferred: the daemon still opens and reads the camera on the event loop (about
2.3 s freeze at every daemon start), with the plan in docs/FUTURE_IDEAS.md.

## [2026-12-01] fix | The dashboard follows a function change made elsewhere

The dashboard read the function states only when a browser connected, so a function turned on from the
CLI or from JMRI stayed invisible until a reload. Worse, XpressNet sends a whole function group, so
pressing F0 from the dashboard switched off an F1 another throttle had turned on, because the byte was
built from memory: set_function now builds it from the station, read for the locomotive it is about to
address, and falls back to memory only when the station does not answer and inside the 1.5 s after a
function command of ours. poll_function_states keeps the dashboard current with a 2 s cycle while a
browser is connected, deduplicating addresses and broadcasting only the ones that changed; a failed
read doubles the gap up to 10 s. A dead peer is reported as "no reply" rather than raised, because on
Windows an unreachable UDP peer comes back as a socket error and used to lose the WebSocket.

## [2026-12-01] feature | The terminal controller reads the database

The CLI no longer opens the JMRI roster or consist.xml: locomotives, function labels and consists come
from the stored configuration, the same document the dashboard edits, so a loco added in the UI
appears in the CLI without touching JMRI. The virtual or DCC mode comes from the consist_state table,
the row the backend branches on, so the two cannot disagree. No fallback: an unreachable database, or
one holding no document yet, stops the CLI instead of quietly serving a seed whose addresses are not
the layout's. The function output uses monochrome symbols with colour instead of emoji, and the
unused interactive function menu is gone.

## [2026-11-26] decision | Configuration moved to the database

The configuration is one document in the config table: gates, consists, locomotives, functions,
thresholds. The dashboard edits it there, so a gate moved on one machine is already moved on the other
and a deploy's git reset --hard cannot destroy it. config.seed.json is the seed for an empty database,
never written at runtime; a hand edit counts after scripts/db/load_config.py, which refuses when a
document is stored. config.local.json keeps what is per machine, camera credentials and debug.enabled,
merged on top and never stored. The merged document is cached in memory, and a write by a script is
picked up by a roster reload. The video feed re-reads the gates without a page reload, and a save that
cannot reach the database returns 503 with the reason instead of a 200 the UI announced as success.

## [2026-11-26] decision | Database moved to Postgres on the pi4

One Postgres 17 database replaces the per-host SQLite file: Mac and PC connect to the same instance and
the manual copy between machines is gone. events.data and previous_values are jsonb, events.id keeps
its numbers. The writer takes an advisory lock at startup, and a second backend serves reads and does
not create, close or delete sessions. An unreachable database costs no events: the logger keeps up to
1000 queued and retries every 10 s, and train control does not depend on it. Backups dump only when the
data has been quiet for 15 minutes, five archives on the USB disk, restore tested. Details in
docs/DATABASE_POSTGRES.md.

## [2026-11-14] fix | Enter during IME composition

The three numeric inputs in the speed table viewer (bar value, CV2 Vstart, CV5 Vhigh) return early on
e.isComposing, so the keystroke that confirms a composed character no longer writes a CV.

## [2026-11-14] decision | The custom scrollbar stays, scrollbar-color is not used

The standard scrollbar-color and scrollbar-width replace the custom 8 px bar with the macOS overlay one,
so the project keeps its own.

## [2026-11-06] fix | Escape closes what is open

The picker, the Consist Manager and the Settings modal consume Escape in the capture phase, so the
global emergency stop needs a second press; with nothing open, Escape still toggles track power. The
global handler skips keys a component already handled, because Escape inside an open picker used to
stop the layout. The scrollbar is kept in flow, so a modal no longer shifts the page sideways;
scrollbar-gutter: stable was measured on this layout and did nothing.

## [2026-11-06] feature | Locomotive pictures in the roster picker

One picker with pictures replaced the native select: a button shows the locomotive (lead and rear for
a consist) and opens a list where every entry carries its picture, name and address. A full screen
sheet on mobile, a 420 px panel on desktop, used in the controller header and the consist form, with
arrows, Enter and Escape. The pictures are 480 px JPEGs committed so the PC needs no JMRI.

## [2026-11-05] feature | Remote video: newest frame, constant lag

One shared capture with a reader thread keeps only the newest frame, opened by the first viewer and
closed by the last; each MJPEG generator sends that frame at most fps.video_feed times per second, a
ceiling instead of a target, so a slow client skips frames and latency stays constant. JPEG quality
went from 80 to 65 (frame 195 KB to 101 KB), the viewer retries a dropped stream after 2 s, and a
stalled capture repeats the last frame instead of flashing a black error frame. Measured before, 30
fps offered about 47 Mbit/s over a 2.7 Mbit/s link and lag grew about 0.94 s per second. The tracking
daemon keeps its own capture, no frame queue between the two pipelines. Details in
docs/REMOTE_VIDEO.md.

## [2026-11-05] feature | Camera PTZ from the video panel

Four arrows in the video panel, one step per click, hidden on mobile. ONVIF rather than the Tapo JSON
API: this firmware needs the TP-Link cloud password and a UDP discovery pytapo does not implement,
and failed logins suspend the camera for 30 minutes. ONVIF uses the camera account already present for
RTSP; RelativeMove is refused, so each click does GetStatus plus an AbsoluteMove of 0.01 normalized
units. Details in docs/CAMERA_PTZ.md.

## [2026-11-04] decision | Consist 10 stays phantom while loco 1 is repaired

Lead 1 plus rear 4 (2048 010-9, a loco not on the layout) stays the deliberate phantom pair. Running
it on 5 and 6 was reverted: both would be flagged in_consist and lose speed and direction in the UI,
while the tracker skips the consist anyway because loco 6 has no YOLO class. How to drive 5 and 6
individually and how to restore the original 1 + 5 mapping is recorded in docs/CONSISTS.md.

## [2026-09-11] decision | PC tooling resilience, single source of truth

start-backend.ps1 runs an idempotent pip install before uvicorn, a fast no-op when satisfied and a
warning that lets the backend start offline, so every start path is covered and a requirements change
installs itself. All the z21-* PowerShell functions moved from the PC user profile into a tracked repo
file, so a fresh machine needs a clone plus one dot-source line and the profile is only a backup.

## [2026-09-11] fix | Audit-driven fix batch, backend hardening

DataDB.set_auto_compensation called a nonexistent method, an AttributeError in the "no YOLO model"
graceful-degradation path, and yolo_obb was never assigned when an explicit model_path was given.
JMRI roster XML parsing is hardened with defusedxml against XXE, which adds a requirement, so a pip
install on the PC venv must precede a restart because the deploy aliases do not run pip. Pyright venv
configs made the baseline readable, and one project-wide rule was disabled for int() and float() in
inference hot loops while the real gaps stayed on the audit backlog. A read-only review found no
blocker, and pyright backend/ stayed at the documented 12-error baseline, zero in every touched file.

## [2026-09-11] decision | Consolidated code audit

One code-audit document became the single source of truth for code quality, replacing the older pyright
analysis. The January 2026 pyright backlog was confirmed still open. New findings covered backend
security (a CORS wildcard, XXE in the roster loader, an SSRF pattern, SQL string building), frontend
quality (109 warnings on 27 files) and a structural view of hubs, cycles and complexity. A prioritized
10-item backlog was added, and a project-wide TDI baseline measured 37.1/100 on 80 files, with debt
concentrated in a few files.

## [2026-09-10] feature | CoreML loader for Mac ANE inference

The model selection chain is now .engine (TensorRT), then .mlpackage (CoreML), then .onnx, then .pt,
each branch passing an explicit task because CoreML does not preserve task metadata, like TensorRT and
ONNX. On the Mac the CoreML package now wins over ONNX because the ANE beats ONNX; the PC is unchanged
because no package exists there. Exported model bundles are gitignored as regenerable, the same policy
as the ONNX and engine exports, while .pt weights stay tracked.

## [2026-09-10] decision | z21-start documented for the first launch

z21-start is the idempotent backend start: it checks whether the Task Scheduler task is already running
and starts it only if not, for the first launch of a session, for example after a remote wake.
z21-restart is only for a stop and start cycle on a backend already running.

## [2026-09-10] fix | The Mac uses tailscale serve for the HTTPS dashboard

The deployment doc claimed otherwise; the Mac does use tailscale serve (443 to Vite 5173, optional
:8000 API), which is why the Vite config allowlists the Mac *.ts.net hostname only when Vite is
reached through it.

## [2026-08-27] fix | Reference compensation notification no longer silent

When the reference is reduced because the adjust is already at 126, the notification "Loco X (ref):
speed -Y%" now appears; it was silent before.

## [2026-08-27] fix | Video pipeline hardened after phase 1

RTSP over TCP with a socket timeout, a None-frame guard, reconnection backoff, a daemon watchdog and
faulthandler took decode errors from 108 to 0 and disconnections from 106 to 4.

## [2026-08-27] fix | Consist edits update the UI live

In-place mutation of a shared dict across broadcast, WebSocket and main, plus a reconciliation in the
Z21 manager, made the UI update without a backend restart.

## [2026-08-27] fix | Delta-t Panel button shows its active state

The video panel toolbar button now shows the pressed state, mirroring the Debug and Edit buttons,
instead of static styling that never reflected the open panel.

## [2026-08-27] fix | TensorRT engine and Mac venv restored

The TensorRT OBB engine had been lost, untracked and not regenerated, so the model ran on ONNX with an
FPS drop; re-exporting on the PC made TensorRT active again. The Mac venv was rebuilt on Python 3.11.16
after its symlink pointed at a missing interpreter.

## [2026-08-27] fix | Loco 6 speed table synced from JMRI into the database

CV changes made in DecoderPro reach the decoder and the Mac roster only, so they were written into the
database, which the UI reads.

## [2026-02-18] fix | Gates recalibrated, backend log quietened

Gate coordinates re-measured after the camera moved, and the web server's access log dropped to
warnings because it buried the project's own lines.

## [2026-01-28] decision | Docker considered as a distribution path

A distribution strategy and an all-in-one reference architecture, so a second install would not need
the PC's hand-built environment. Written, never implemented.

## [2026-01-23] feature | Analytics became usable, and one UI idea was thrown away

Click-to-delete on the delta-t chart, per-CV timestamps, weighted per-consist thresholds. A
three-state WebSocket badge was reverted: polling the session state caused duplicate calls on tab
switches and bought nothing.

## [2026-01-17] feature | The roster, the functions and the speed tables leave JMRI

Functions, locomotive metadata and CV67-94 moved to the project's own storage, and CVs are written
straight to decoders by POM. Verified by renaming the JMRI roster folder away: the backend kept running.

## [2026-01-15] feature | Speed tuning from recorded delta-t, and a silent async bug

Speed is logged with every crossing so recommendations come from data. The first version wrote nothing
to the database: an un-awaited async logger prints its line and returns.

## [2026-01-11] feature | TensorRT on the GPU, with a silent OBB trap

The compiled engine cut inference and the box lag with it, but an exported model loses its task
metadata: loading it without the OBB task yields zero detections and no error.

## [2026-01-09] decision | The production backend is a scheduled task

A hidden process started from SSH dies with the session, so the backend kept vanishing. Scheduled tasks
survive SSH, logout and reboot; PowerShell 7 stays for SSH only, because the task console cannot draw
its colours.

## [2026-01-08] decision | Logging: one prefix-to-colour map, ASCII only

Colours were duplicated across nine files and unicode symbols arrived garbled on the PC. One map, one
log function, text markers instead of ticks; the same rule covers the video overlay, whose font has no
unicode glyphs.

## [2026-01-03] feature | Consists managed from the web UI, reference kept apart from lead and rear

Create, edit and delete with automatic CV19 handling; reference (never touched) and adjust (compensated)
are roles, not positions, because the steadier decoder should be the one never corrected.

## [2026-01-03] feature | Backend moved to the GPU PC, configuration became one file

Scheduled task to survive SSH, Tailscale for HTTPS, and the gate file reshaped into a single
configuration file with no backward-compatibility path.

## [2026-01-01] fix | The video froze whenever a train crossed a gate

Two captures fought over one camera stream and a second tracking daemon doubled the load. One daemon,
one capture and a frame handoff removed the stall; the handoff was later replaced by "newest frame only"
for remote viewers.

## [2025-12-29] decision | Motion detection abandoned for a custom-trained YOLO model

Background subtraction was blind to lighting changes and could not tell a locomotive from its wagons.
Rule born here: the class name carries the DCC address, so CV1 is frozen after training.

## [2025-12-24] feature | Web dashboard in one day

A React and FastAPI dashboard over WebSocket replaced CLI-only control. Tailwind 4 was unusable and was
pinned back to 3.4; F0 goes to lead and rear, F1-F28 to the lead.

## [2025-12-18] decision | A controller of its own, with JMRI optional

Z21 LAN protocol implemented and a CLI controller built; JMRI and direct Z21 control coexist, so JMRI
became an optional tool rather than a dependency.
