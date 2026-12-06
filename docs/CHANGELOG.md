# Changelog

Active changelog for recent changes. Entries older than ~30 days are moved to
[archive/CHANGELOG_ARCHIVE.md](archive/CHANGELOG_ARCHIVE.md).

---

## 2026-12-06 — Camera audio on demand

- New `Audio` button on the video panel, off by default: it plays the camera's microphone
  through `/ws/audio`. Nothing runs and no camera connection is opened while nobody listens.
- Needs `ffmpeg` on the backend host; `start-backend.ps1` re-reads the `PATH` so that the
  scheduled task on the PC finds it. Details and limits: `docs/REMOTE_VIDEO.md`,
  "Camera audio".

## 2026-12-06 — Terminal controller: `r` reverses, as in the dashboard

- In `scripts/z21_controller.py` the direction key is now `r` (was `d`), matching the dashboard,
  where `d` toggles debug. Lowercase only: Shift+R remains F17.
- The compact legend spells out `r=reverse`, joins the number keys into `1-0=10-100%`, and reads
  `Shift+A-Z=functions`. The `,` `.` `-` keys still drive F26-F28 and show in the function list.

## 2026-12-05 — The stored configuration no longer carries comment keys

### Configuration

- Every `notes` key is gone from the stored document and from `config.seed.json`: 16 plain
  `notes` keys across `z21`, `debug`, `camera`, `video`, `consists`, `tracking`, `analytics` and
  `locomotives`, plus `tracking.notes_yolo` and `tracking.notes_idle_timeout`. They were
  comments in a JSON document, a leftover of the years when the configuration was a file edited
  by hand; nothing ever read them, and the dashboard neither shows nor writes them, so they
  could only drift from the values next to them.
- The settings endpoint and the consist creation no longer write `notes`, and the startup
  fallback for consists no longer inserts one, so the field cannot come back.
- What the notes explained lives in `docs/CONSISTS.md` (figure-8 pairing, which locomotives the
  tracker can see) and in the code that owns the behaviour.
- Consist 10 was set back to its original pair, lead 1 Gr.675 017 and rear 5 D645 014 (reference
  5 at gate 3, adjust 1 at gate 4, threshold 5) in the seed and in the documentation, now that
  loco 1 is back from repair. The stored document follows when the consist is saved from the
  dashboard, since a loco in a consist loses speed and direction there.

## 2026-12-03 — The video feed no longer freezes at every delta-t

### Backend

- Every speed command to a virtual consist froze the video feed for about 1.1 s and dropped
  the frames in between: every CRITICAL or SYNCED delta-t with auto-compensation, and every
  start or stop from the dashboard. `set_loco_speed` waited 0.5 s for a reply the Z21 never
  sends to a drive command, twice per consist, on the event loop that also sends the MJPEG
  chunks. It now returns after sending.
- Measured with an external MJPEG reader and a 50 ms probe of an async endpoint: before, 9
  gaps of 1.0-1.15 s, each matching a 1.0 s loop stall and a speed command; after, at most
  0.13 s around the same events. The panels drawn into the frame were not involved, so moving
  them out of the frame would not have helped. Details: `docs/COMPUTER_VISION.md`, Task 4.1.
- The YOLO model is loaded once per backend process, at startup, on a worker thread, and
  shared by every tracking daemon. ultralytics loads CoreML and TensorRT models lazily on the
  first predict, which ran on the event loop and froze the feed about 1.2 s at the first
  movement after every daemon start: backend start, dashboard reopen, gate or consist edit.
  Inference is a stateless predict, so successive daemons can share one model object. Cost:
  the model stays resident while the backend runs. Warm-up measured on the Mac (CoreML):
  1.17 s, then 0 s for the next tracker.
- Deferred: the tracking daemon still opens and reads the camera on the event loop (about
  2.3 s freeze at every daemon start; with a slow camera, commands including stop can wait up
  to the RTSP timeout). Plan and reasons in `docs/FUTURE_IDEAS.md`, "Camera I/O off the event
  loop".

---

## 2026-12-01 — The dashboard follows a function change made elsewhere

### Backend

- The dashboard read the function states from the Z21 only when a browser connected, so a
  function turned on from the CLI or from JMRI stayed invisible until a reload. Worse than
  wrong on screen: XpressNet sends the whole function group (F0-F4, F5-F8, ...), so pressing
  F0 from the dashboard switched off an F1 that another throttle had turned on, because the
  byte was built from memory.
- `set_function` builds that byte from the station, read for the locomotive it is about to
  address, and falls back to memory only when the station does not answer. Inside the 1.5 s
  after a function command of ours it uses memory instead: the station may not have applied
  that command yet, and reading it back would return the old value. Only a function command
  marks that window; a speed command does not, because it never touches a function bit and
  the tracking would otherwise keep the poll waiting at every gate crossing.
- `poll_function_states` keeps the dashboard current. It runs a 0.5 s tick, does a cycle only
  every 2 s, and only while a browser is connected, the station is online and the track is
  powered. A cycle reads each physical address once, deduplicated, and broadcasts only the
  addresses whose functions changed. It never reads in the 1.5 s after a command, and a
  failed read doubles the gap up to 10 s, back to 2 s as soon as a cycle succeeds. Measured on
  this layout: 29 to 35 ms per cycle.
- `sync_changed_functions_from_z21` reads the whole roster before touching any state: a cycle
  interrupted by a timeout returns with the memory untouched, so the change is reported on
  the next good cycle instead of being lost. `sync_all_functions_from_z21` now delegates to
  it, so there is one implementation and a WebSocket connect costs 7 reads, not 9.
- `get_loco_info` checks the address inside the reply, and the socket is drained before every
  request in `_send_packet`, not only before this one: a reply that arrives after a timeout
  used to be read as if it belonged to the next call, and used to fail the track power poll.
  It takes a timeout (1 s for a command, 0.25 s for the poll) and no longer leaves that
  timeout set on the socket for the next caller.
- A dead peer is reported as "no reply", not raised: on Windows an unreachable UDP peer comes
  back as a socket error (`WinError 10054`) instead of a timeout, and a browser connecting
  while the station was offline used to lose its WebSocket instead of receiving the initial
  state.

### Terminal controller

- Nothing to change: it already polls the station every 500 ms, and it gets the stricter reply
  check for free.
- Its debug output, and the debug output of `scripts/z21.py` that the backend shares, is ASCII
  with bracketed tags instead of emoji: the backend runs on the PC too, where a redirected
  log is written with the system code page and a non-ASCII character raises. Two log lines in
  `tracking/yolo_tracker.py` used `dT1` and `dT2` with subscript digits and were fixed for the
  same reason.

---

## 2026-12-01 — The terminal controller reads the database

### Terminal controller

- `scripts/z21_controller.py` no longer opens the JMRI roster or `consist.xml`: locomotives,
  function labels and consists come from the stored configuration, the same document the
  dashboard edits. A loco added in the UI appears in the CLI without touching JMRI.
- The virtual/DCC mode comes from the `consist_state` table, the row `z21_manager.set_speed`
  branches on, so the CLI and the backend cannot disagree. A missing row means virtual.
- No fallback: an unreachable database, or one holding no document yet, stops the CLI with an
  error instead of quietly serving `config.seed.json`, whose addresses are not the layout's.
- The consist banner follows the mode: in DCC it says that speed answers only to the consist
  address, in virtual it says the loco also answers its own address and can be driven alone.
  The old `MOVEMENT: not controllable` line was false for virtual consists.
- The interactive function menu nobody ever called (195 lines) is gone; `f` re-reads the
  function state, which is what it always did.
- The output uses six monochrome symbols with colour instead of emoji: `✔` green for done,
  `✖` red for an error, `⚠` yellow for something that limits you, `▸` for a section header,
  `●` and `○` for a function on and off. The decorative ones (train, folder, bulb, chain,
  shuffle) are gone. Whether an address is a consist is now read from the consist list instead
  of from a glyph in its name.

---

## 2026-11-26 — Configuration moved to the database

### Backend

- The configuration is one document in the `config` table: gates, consists, locomotives,
  functions, thresholds. The dashboard edits it there, so a gate moved on one machine is
  already moved on the other, and a deploy's `git reset --hard` cannot destroy it.
- `config.seed.json` (renamed from `config.json`) is the seed for an empty database, never
  written at runtime. A hand edit counts after `scripts/db/load_config.py`, which refuses when
  a document is stored (`--force` replaces it).
- `config.local.json` keeps what is per machine: camera credentials and `debug.enabled`,
  merged on top and never stored.
- The merged document is cached in memory (`load_config()` runs in hot paths); `save_config()`
  writes the row and the cache together. A write by a script is picked up by
  `POST /api/reload-roster`.
- The video feed no longer freezes the gates it read when the stream opened: `config_version()`
  moves on every save, and the feed re-reads them before the next frame. Saving a gate shows it
  on the video without reloading the page.
- A save that cannot reach the database now returns 503 and the settings window shows the
  reason; it used to answer 200 with `status: "error"` and the UI announced success.

### Frontend

- `SettingsModal` shows the server's message when a save fails.
- `GET /api/config` no longer returns the camera password; an empty value means "keep the
  stored one", so saving after a reload does not erase it.

### Scripts

- `import_single_locomotive.py`, `import_loco_images.py` and `export_tensorrt.py` read and
  write through `config_loader` instead of the file. Adding a locomotive is that script plus
  a roster reload.
- `scripts/db/load_config.py` added for a hand-edited seed file.
- `save-gates` no longer copies the seed file to a `.backup`.

---

## 2026-11-26 — Database moved to Postgres on the pi4

### Backend

- One Postgres 17 database replaces the per-host SQLite file: Mac and PC connect to the same
  instance and the manual copy between machines is gone. `events.data` and `previous_values`
  are `jsonb`, `events.id` is an identity column and keeps its numbers.
- The writer takes an advisory lock at startup; a second backend serves reads and does not
  create, close or delete sessions.
- An unreachable database no longer costs events: the logger keeps up to 1000 queued and
  retries every 10 s, with a 2 s connect timeout, and train control does not depend on it.
- `psycopg[binary]` added; the URL is read from `backend/.env` by `services/db.py`.
- `scripts/utils/import_single_locomotive.py` writes through the same helpers as the web UI.

### Deployment

- `deploy/docker-compose.yml` and `deploy/.env.example`: Postgres 17 on loopback, for a
  single-machine install.
- Backups: `scripts/db/pg-dump-if-changed.sh`, checked every 5 minutes, dumps only when the
  data has been quiet for 15 minutes, five archives on the USB disk, restore tested.

### Docs

- `DATABASE_POSTGRES.md` added; `DATABASE_SCHEMA.md` rewritten for PostgreSQL; README quick
  start and architecture diagram updated.
- `docs/archive/` added for executed plans, refactors, migrations and audits, each with a
  first line saying it is a record; `docs/README.md` is the index.

---

## 2026-11-25 — Remote video deployed

### Docs

- `REMOTE_VIDEO.md`: the status records phase 1 deployed, and the acceptance
  tests as passed from an external network. The page now describes the current
  state; the dated numbers stay in the 2026-11-05 entry below.

---

## 2026-11-14 — Enter during IME composition

### Frontend

- **Enter doesn't commit while the IME is composing**: the three numeric inputs in
  `SpeedTableViewer.jsx` (bar value, CV2 Vstart, CV5 Vhigh) return early on `e.isComposing`,
  so the keystroke that confirms a composed character no longer writes a CV.

### Docs

- `WEB_DASHBOARD.md` records why the standard `scrollbar-color` / `scrollbar-width` are not
  used: they replace the custom 8px bar with the macOS overlay one.

---

## 2026-11-06 — Escape closes what is open

### Frontend

- **Escape closes the open overlay first**: the picker, the Consist Manager and
  the Settings modal consume it (capture phase, `useEscapeToClose`), so the
  global emergency stop needs a second press. With nothing open, Escape still
  toggles track power.
- The global handler skips keys a component already handled
  (`defaultPrevented`): before, Escape inside an open picker stopped the layout.
- **Scrollbar kept in flow** (`html { overflow-y: scroll }`): with a modal or
  the picker open the page no longer shifts sideways. `scrollbar-gutter: stable`
  was measured on this layout and did nothing.

---

## 2026-11-06 — Locomotive pictures in the roster picker

### Frontend

- **One picker with pictures instead of the native `<select>`**: a button shows
  the locomotive (lead + rear for a consist) and opens a list where every entry
  carries its picture, name and address. On mobile the list is a full screen
  sheet; on desktop a 420 px panel under the button. Used in the controller
  header and in the consist form for lead and rear. Keyboard: arrows, Enter,
  Escape.
- **Consist manager**: thumbnails next to Lead and Rear.
- **Pictures**: `web/public/loco_images/<dcc_address>.jpg`, 480 px, from JMRI's
  `iconFilePath`, committed so the PC needs no JMRI. Regenerate with
  `scripts/utils/import_loco_images.py`.

### Docs

- `docs/LOCO_IMAGES.md` (new); `docs/JMRI_INTEGRATION.md` corrected: the
  function labels F0-F28 come from `config.json`, not from the JMRI roster.

---

## 2026-11-05 — Remote video: newest frame, constant lag

### Backend

- **`video_feed.py`**: one shared `VideoCapture` with a reader thread that keeps
  only the newest frame, opened by the first viewer and closed by the last; each
  MJPEG generator sends the newest frame at most `fps.video_feed` times per
  second, which becomes a ceiling instead of a target. A slow client now skips
  frames instead of queueing them, so latency stays constant. JPEG quality 80
  to 65 (frame 195 KB to 101 KB). Before the first frame the viewer sees
  `Connecting to camera...`; after it, a stalled capture repeats the last frame
  once per second instead of flashing a black error frame, and the reader logs
  any frame gap over 2 s.
- **`web/src/components/VideoFeedPanel.jsx`**: the MJPEG `<img>` retries the
  source after 2 s on error (cache-buster), because the browser does not reopen
  a dropped MJPEG connection by itself.
- **Recognition untouched**: the tracking daemon keeps its own capture at
  `fps.active` 30 / `fps.idle` 1. No frame queue between the two pipelines.
- **Measured before**: `fps.video_feed` 30 offered ~47 Mbit/s over a 2.7 Mbit/s
  link, and the stream fell behind ~0.94 s per second (30 s of lag). RTT 1.14 s
  with the panel open, 0.46 s closed.
- **Docs**: new `docs/REMOTE_VIDEO.md` (measurements, phase 1, phase 2 plan with
  the 2026 WebRTC survey); the stale frame-queue section in
  `docs/COMPUTER_VISION.md` now points there.

---

## 2026-11-05 — Camera PTZ from the video panel

### Camera

- **Pan/tilt from the video panel**: four arrows, one step per click
  (`POST /api/camera/step`), inside the letterbox band at the bottom right;
  hidden on mobile. Backend: `backend/routers/camera.py`.
- **ONVIF, not the Tapo JSON API**: this firmware needs the TP-Link cloud
  password and a UDP discovery `pytapo` does not implement, and failed logins
  suspend the camera for 30 minutes. ONVIF on port 2020 uses the camera account
  already present for RTSP; `RelativeMove` is refused, so each click does
  `GetStatus` plus an `AbsoluteMove` of 0.01 normalized units.
- **Docs**: `docs/CAMERA_PTZ.md`.

---

## 2026-11-04 — Consist 10 stays phantom while loco 1 is repaired

### Config

- **consist 10 unchanged**: lead 1 + rear 4 (`2048 010-9`, loco not on the
  layout) stays the deliberate phantom pair. An attempt to run it on 5 + 6 was
  reverted: both would be flagged `in_consist` and lose speed and direction in
  the UI (`ConsistController.jsx:405`), while the tracker skips the consist
  anyway (loco 6 has no YOLO class, `yolo_tracker.py:325`).
- **Record**: `notes` in `config.json`, the new `docs/CONSISTS.md` and a dated
  block in `docs/archive/JEV_INTEGRATION_ANALYSIS.md` now say how to drive 5 and 6
  individually (UI panels or the `z21-terminal` CLI) and how to restore the
  original 1 + 5 mapping when loco 1 returns.
- **No data change**: speed tables for locos 5 and 6 already exist on both
  machines; the Mac and PC databases are intentionally not synced.

---

## 2026-09-11 — PC tooling resilience (single source of truth)

### Infrastructure

- **`start-backend.ps1`**: added idempotent `pip install -r requirements.txt` before uvicorn launch
  (fast no-op when satisfied; warns and continues on failure so the backend starts even offline).
  Covers every start path: aliases, Task Scheduler, manual. Closes review P2.1 permanently
  (commit `bb94b7d`).
- **`scripts/pc/z21-profile.ps1`** (NEW, git-tracked): all z21-* PowerShell functions moved from
  the PC user profile into the repo - single source of truth, recoverable on a fresh machine by
  clone + one dot-source line. PC profile reduced to that dot-source line (pre-migration backup:
  `$PROFILE.bak` on PC). Verified: fresh SSH shell loads all functions via dot-source; backend
  started through the new script (commit `f943c0c`).

---

## 2026-09-11 — Audit-driven fix batch (backend hardening)

### Bug fixes

- **`DataDB.set_auto_compensation`** (`54a09f7`): `tracking_manager.py:97` called the NONEXISTENT
  `DataDB.update_consist_auto_compensation` → AttributeError in the "no YOLO model" graceful-degradation
  path (would have crashed on model-missing startup). Now calls the real static method (data_db.py:998).
- **`yolo_obb` unbound** (`54a09f7`): with an explicit `model_path`, `yolo_obb` was never assigned in
  `__init__` → NameError. Live call site confirmed: `scripts/track_consist_yolo.py:692`.
- Type hints: `Optional[str]` on `model_path`, `Optional[Dict[int, Dict]]` on `debug_info`.

### Security

- **defusedxml in `roster_loader.py`** (`54a09f7`): XXE hardening on JMRI roster XML parsing (3 parse
  sites + 3 `root is None` guards, kept as defense-in-depth). `defusedxml==0.7.1` added to
  `backend/requirements.txt` and installed on both venvs. **Deploy note (P2.1)**: pip install on PC
  venv must precede `z21-restart` when requirements change — deploy aliases do not run pip.

### Infrastructure / tooling

- **Pyright venv configs** (`54a09f7`): `venvPath/venv` in root `pyrightconfig.json` + NEW
  `backend/pyrightconfig.json` (pi-lens treats `backend/` as project root for backend files;
  log evidence: `tool-cwd dispatch-root`). Import false positives gone; baseline now readable.
- **`.pi-lens.json`** (`54a09f7`): rule `unchecked-throwing-call-python` disabled project-wide
  (~40 baseline findings on `int()`/`float()` in inference hot loops; the real gaps — config_loader
  `open()`/`json.loads` — tracked as audit backlog item 6). Takes effect at pi-lens session start.
- **`cast(Any, ...)` on YOLO inference result** (`63aa397`): ultralytics stubs infer `Tensor`;
  closes the 3 `result.obb/.boxes` baseline errors.

### Review (APPROVED)

- Subagent `opencode-go/glm-5.3` (thinking high), read-only, on the 2 fix commits: **no P1**.
  P2.1 (defusedxml on PC venv) resolved at deploy; P3 decisions documented in
  `docs/archive/CODE_AUDIT_2026-09-11.md` (guards kept, `cast(Any)` kept).

### Verification

- `pyright backend/` = **12 errors** (video_feed 6 + downsampling 6, the documented deferred baseline);
  zero errors in every touched file. PC deploy verified: pull + pip install + `z21-restart` → log clean,
  Z21 ONLINE, no import crashes.

---

## 2026-09-11 — Consolidated code audit (pi-lens full scan)

### Docs

- **New `docs/archive/CODE_AUDIT_2026-09-11.md`**: single source of truth for code quality, replacing
  `docs/PYRIGHT_ANALYSIS.md` (absorbed and removed, content consolidated in section A).
- Confirms the January 2026 pyright backlog (26 deferred errors) is 100% still open,
  verified against current code (video_feed `-> str`, LTTB guard absent, vstart/vhigh unbound).
- New findings, never audited before: backend security (Semgrep: CORS wildcard, XXE in
  roster_loader x3, SSRF pattern in config.py, SQL concat in data_db.py:854), frontend
  quality (109 warnings on 27 files: console.log, nested ternaries, alert(), ==, mutating .reverse),
  structural review-graph view (hubs, cycles, complexity hotspots).
- Prioritized 10-item backlog with effort estimates; historical execution status of the
  old audit tracked in section A.0 (first 33 fixes done, all deferred items pending).
- Structural claims **verified via lens-map payload**: zero direct backend<->web imports,
  `scripts/z21.py` confirmed protocol hub, dead-weight list confirmed all false positives
  (one-off scripts + build configs only).
- **TDI baseline project-wide added** (after full sweep of 80 git-tracked files via
  `read limit=5` — each read captures a pi-lens complexity snapshot from disk):
  `37.1/100 (C)` on 80 files, 66 with debt, avg MI 59.7 — debt concentrated (~15-20%
  in 6-7 files). Top by MI: SettingsModal 35.5, AnalyticsPanel 38.5, data_db 40.0.
  New findings: SettingsModal worst MI in the project; z21_controller.py highest
  cognitive (706). Per-file `improving/regressing` trends now available in `/lens-tdi`.

---

## 2026-09-10 — CoreML loader for Mac ANE inference (`988886c`, `34d2d01`)

### Feature

- **CoreML loader** in `backend/tracking/yolo_tracker.py`: model selection chain is now
  `.engine` (TensorRT) > `.mlpackage` (CoreML) > `.onnx` > `.pt` (PyTorch). The CoreML
  branch sits between TensorRT and ONNX and follows the same try/except + log pattern
  as the sibling branches, with explicit `task='obb'`/`'detect'` (CoreML does not
  preserve task metadata, same as TensorRT/ONNX).
- On the Mac, `best_obb.mlpackage` now wins over `.onnx` (Apple ANE beats ONNX);
  PC behavior unchanged (no `.mlpackage` exists there, TensorRT engine wins).
- `coremltools>=6.0` added to `scripts/requirements.txt`.

### Review (APPROVED)

- P2 fixed: CoreML-failure fallback log now says "Falling back to ONNX/PyTorch models..."
  (was "PyTorch", but ONNX is the next branch tried).
- P3 informational: ultralytics 8.4 loads non-.pt backends lazily — `YOLO()` stores only
  the path, real backend instantiation happens at first predict. The constructor
  try/except therefore cannot catch CoreML load failures (pre-existing pattern shared
  with the engine/ONNX branches).
- Known pyright errors in the file (lines 168, 244, 404, 438) are pre-existing baseline.

### Git / policy

- `*.mlpackage` added to `.gitignore` and untracked (regenerable export, same policy
  as `*.onnx`/`*.engine`; `.pt` weights stay tracked). The 6 MB bundle briefly tracked
  in `988886c` remains in git history (no history rewrite).

### Verification

- Smoke test on Mac M5 (ultralytics 8.4.146 + coremltools 9.0): tracker auto-selects
  `best_obb.mlpackage` with `task='obb'`, OBB inference works (black frame → 0 detections).
- Not yet done: end-to-end smoke with the real RTSP camera — compare CoreML detections
  (classes/confidences/orientation) vs PC TensorRT.

---

## 2026-09-10 — Docs genericization (`8a5b17c`, cleanup pass)

- **CLAUDE references cleanup (stratum A - living instructions)**: deployment skill
  (`.claude/skills/z21-deployment/SKILL.md`, untracked) fully genericized — "Claude" →
  "the AI agent", "CLAUDE.md Management Policy" → CHANGELOG policy, docs-only deploy
  tree now cites `AGENTS.md`/`docs/*`; OK-to-commit list updated (AGENTS.md untracked).
- Tracked docs: `docs/Z21_PROTOCOL.md`, `docs/JMRI_INTEGRATION.md` dead pointers
  ("see main CLAUDE.md") → `AGENTS.md`; `scripts/release/bump_version.py` docstring
  no longer mentions CLAUDE.md; `test/memory/` instructions say "your AI coding agent".
- Intentionally left: historical/archeological docs (CHANGELOG_ARCHIVE.md,
  DB_REFACTORING.md, REFACTOR_PLAN.md, SPEED_TABLE_DB_MIGRATION.md, etc.),
  author attributions, `.gitignore` entries (`.claude/`, `CLAUDE.md`).

- **Documented `z21-start`** (PC PowerShell alias, existed but undocumented): idempotent
  backend start — checks if the Task Scheduler task is already Running; use for FIRST
  launch (e.g. after `wol` remote wake), `z21-restart` only for stop+start cycle.
  Added to AGENTS.md backend aliases + deployment skill (untracked) + DB sync rule 2.

---

## 2026-09-10 — Tailscale doc corrections

- `docs/GPU_DEPLOYMENT.md`: fixed self-contradiction in "Differenza Mac vs PC" — Mac
  DOES use `tailscale serve` for HTTPS dashboard (documented commands: 443 → Vite 5173,
  optional :8000 API); PC block restored. Section header updated ("in uso su PC e Mac").
- Evidence: `web/vite.config.js` allowlists the Mac `*.ts.net` hostname (only needed
  when Vite is reached via tailscale serve).
- `AGENTS.md` (local, untracked): "Mac Dev (Tailscale)" URL now points to
  `mbp14diriccardo` (current dev Mac); old `mbp16diriccardo` noted as retired.

### Config — consist 10 placeholder locos (INTENTIONAL safety)

- Consist 10 now uses **lead 1 + rear 4** (commit `fe6a32d`): rear loco 4 is a
  NON-EXISTENT loco. Deliberate choice: while loco 1 is under repair, its position
  (dead track) makes accidental consist-11/10 mixups harmless — wrong commands hit
  no motor. Side effect (also desired): tracker skips consist 10 ("loco not in YOLO
  training set" warning is expected).
- Original mapping to restore after loco 1 repair: **lead 1 + rear 5**
  (reference 5, adjust 1) — see commit `e087f8e` for the history: original 1+5 →
  placeholder 1+2 (`e087f8e`) → dead loco 1+4 (`fe6a32d`).

---

## 2026-08-27

### Bug fixes

- **Reference compensation notification** (`41cb352`): when the reference is reduced
  (overflow: adjust already at 126) the notification "Loco X (ref): Speed -Y%" now
  appears — previously silent.
- **Phase 1 video hardening** (`f5d9f0d`): RTSP TCP + stimeout, frame None guard,
  reconnection backoff, daemon watchdog, faulthandler → decode errors 108→0,
  disconnections 106→4.
- **Stale state after consist CRUD** (`c4226a4`): in-place mutation of the shared dict
  (broadcast/WS/main) + z21_manager reconciliation → UI updates live without z21-restart.
- **Delta-t Panel button active state** (`2cd478e`): video panel toolbar's "Delta-t
  Panel" button now shows the pressed/active state (mirrors Debug/Edit pattern) —
  previously it had static styling and never reflected the open panel.

### Infrastructure

- **TensorRT OBB regenerated**: `best_obb.engine` was lost (untracked from git, local
  file not regenerated) → model ran on ONNX → FPS drop. Re-exported on PC → TensorRT active.
- **Mac venv restored**: Python 3.11.16 (was broken, symlink to non-existent python@3.11).

### Config / data

- **Temporary C10 config**: loco 1+2 placeholder (loco 5 freed, used separately with loco 6).
- **JMRI → z21 DB sync**: loco 6 synced (loco 5 already correct); procedure in
  "JMRI → z21 DB Sync" section of AGENTS.md.
- **JMRI sync script idea** in `docs/FUTURE_IDEAS.md` (SSH variant).
