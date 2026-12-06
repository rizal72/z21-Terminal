# Computer vision and tracking

Locomotives are recognised by a YOLO model on one fixed RTSP camera, and a consist's drift is
measured by the time each of its two locomotives takes to cross two gates. The recognition path
runs in the tracking daemon; the MJPEG feed is a second, independent capture (`docs/REMOTE_VIDEO.md`).

Values named in this page (model choice, thresholds, gate coordinates, which consist uses which
gates) live in the stored configuration, not here: `tracking`, `gates` and `consists`.

## Pipeline

- **Tracking daemon** (`backend/tracking_daemon.py`): its own `cv2.VideoCapture`, YOLO inference,
  gate timestamps, Δt. It runs at `tracking.fps.active` while a consist is moving and falls back
  to `fps.idle` `idle_timeout_seconds` after the last stop, so a parked layout costs almost
  nothing. It pushes positions and Δt updates to the backend over the local WebSocket
  `/ws/tracking`; the backend rebroadcasts them to browsers and to the video overlay.
- **TrackingManager** (`backend/tracking_manager.py`) owns the daemon as an in-process
  `asyncio.Task`, started when the first dashboard client connects and stopped when the last one
  leaves; `/api/restart-daemon` restarts it. Exactly one daemon: a second capture against the same
  camera splits the stream and destroys detection, which is why nothing else may start one.
- **Shared logic** in `backend/tracking/`: `yolo_tracker.py` (model loading, detection, gate
  timing, Δt) and `rtsp_handler.py` (URL from config, capture setup, reconnect). The standalone
  GUI script `scripts/track_consist_yolo.py` imports the same two modules, so a fix lands in both.
- **On daemon connect the backend pushes the current consist speeds** to the daemon; the reverse
  (syncing when a browser connects) loses the race on a page reload, because the client is
  already reading state the daemon has not caught up with.

## The model

One YOLO (ultralytics) model, four classes, one class per locomotive on the layout. Which
locomotive has which class is in `CLASS_NAMES` and `ADDRESS_TO_CLASS` in `yolo_tracker.py`: a
consist holding a loco outside that set is skipped, and a loco outside it can never be detected.

- **Class names are prefixed with the DCC address** (`1_Gr675_017`, `7_E656_239`): the prefix is
  what maps a detection to a locomotive. **Never change CV1 after training.** A new address means
  renaming the class, a full retrain and a new class mapping, a couple of hours of work.
- **OBB or axis-aligned boxes** is a config flag (`tracking.yolo_obb`). The OBB model follows the
  locomotive's angle, so two locos passing close still produce two boxes instead of one merged
  box. The flag selects `best_obb.*` or `best.*` by name; nothing is renamed to switch.
- **Loader priority**: `.engine` (TensorRT), then `.mlpackage` (CoreML), then `.onnx`, then `.pt`.
  A format that fails to load falls through to the next one with a warning, which is how the same
  code runs on the PC (TensorRT) and the Mac (CoreML).
- **The task must be explicit** when loading a non-PyTorch model: the ONNX and TensorRT exports
  do not carry the metadata, ultralytics assumes `task='detect'`, and an OBB model given that task
  returns no boxes and no error. `yolo_tracker.py` always passes `task='obb'` or `task='detect'`
  from the flag. A silent zero-detection after an export is this bug, not a broken model.
- **mAP50 is not the measure that matters.** The axis-aligned model scored higher on the
  validation set and is not the one in use: what decided was the edge case, two locomotives
  overlapping and one far from the camera. A new model is judged on the layout, at the far
  corner, in the light of the evening, not on the aggregate score.

## Gates and Δt

A gate is a rotated rectangle in image pixels (`center`, `width`, `height`, `angle`, `color`) in
the `gates` array. A consist names the two gates it crosses in `consists[].gate_ids`; an empty
list means position only, no timing. Gate coordinates are drawn in the dashboard's gate editor
against the native 1280x720 frame, which is why the MJPEG stream must not be resized.

- Rotation matters: gates sit at an angle on the layout, so the test is point-in-rotated-rectangle,
  not a rectangle in image axes.
- The point tested is the **centre of the loco's box**, not its edges: a box overlapping the gate
  counts only once its centre is inside.
- On the **rising edge** (loco enters the gate) the timestamp is stored; a loco parked inside a
  gate does not refresh it. The gate re-arms only when the loco is **seen outside** it: near the
  gates the detection often drops for a few frames, and treating a missing detection as an exit
  let the reappearance overwrite the first passage with a later one, shrinking Δt. A loco never
  seen entering still counts on its first detection inside, which is why some gates are drawn
  long. Offline check: `test/check_gate_first_passage.py`.
- **Long gates are a choice, not a mistake**: where the detection is weak (the exit of the tunnel
  on the inner track, shadows, two trains side by side hiding each other) a gate is drawn longer so
  that at least one appearance of the box falls inside it. The few tenths of a second this moves
  the timestamp stay inside the Δt thresholds, and a lap miscounted by one settles on the next:
  the goal is to see the loco where it matters, not an exact time.
- Δt is computed **once per frame, centrally, after every detection point has been updated**
  (`calculate_delta_t_centralized`), for each consist. Two guards: both timestamps must be newer
  than the last accepted Δt (otherwise two crossings from different laps get mixed), and values
  beyond `max_delta_t` are dropped as impossible, which is what a stalled video stream produces.
- **Sign convention**: Δt = adjust - reference. Δt > 0 means the reference passed first, so the
  adjust loco is slow; Δt < 0 means it is fast. This is the universal reading in both modes; the
  older "lead minus rear" wording points the opposite way and is not what the code does.
- **Symmetric timing** (no `gate_assignment`): both crossings of the pair are valid, so a lap
  yields two Δt values, on the oval where the gates are half a lap apart.
- **Asymmetric timing** (`gate_assignment` with a reference gate and an adjust gate): only one
  pairing is computed. On the figure eight the gates cannot sit at equal distance, so the other
  pairing would always read as a many-second drift. Which consist uses which is in `docs/CONSISTS.md`.
- **Cross-validation** (comparing the two gates' Δt) was planned and is not implemented: the
  dashboard shows one Δt per consist.
- A consist of one locomotive (`rear_address: null`) is tracked by the same loop, keeps gate
  timestamps, and produces no Δt: timing needs two locomotives.
- **Adding a consist is a configuration edit**, not code: a key in `consists` with lead, rear,
  gates and reference/adjust, read at startup into the tracker's per-consist state. A locomotive
  the model has never seen also needs a class and a retrain (see Training).

## Reference and adjust

Every consist has a reference and an adjust locomotive (`reference_loco`, `adjust_loco` in
`consists`). The reference is the one whose speed table is trusted, and it is **never written**:
only the adjust loco is corrected, towards Δt = 0. The choice was made on the decoder: a stable,
linear speed curve is a reference, and an unstable one is what gets adjusted. Keeping this apart
from lead/rear is what lets a rear locomotive be the reference and the lead be adjusted.

## Thresholds and status

`tracking.timing_thresholds` holds the warning and critical bands and `max_delta_t`. The daemon
classifies each Δt into SYNCED, WARNING or CRITICAL from those values and sends the status with
the value; the frontend colours from the status, not from numbers of its own. When a consist
stops, the last valid Δt is kept for the video panel instead of dropping to empty.

The bands were set by watching real laps; the values in `config.seed.json` are a starting point.
A synced consist does not read 0.000: a systematic offset of a few tenths is normal, so a band
tighter than that jitter classifies noise as CRITICAL and auto-compensation chases it.

## The one-second freeze, and how it was found

A trap worth keeping, because the symptom points at the wrong component. Measured 2026-12-03: the
MJPEG feed froze for about 1.0 to 1.1 s at every speed command sent to a consist, with frames
lost rather than accumulated. The video pipeline was innocent. `scripts/z21.py` waited up to
0.5 s for a reply the Z21 **never sends** to a drive command, and a virtual consist sends two
commands, so the FastAPI event loop stood still and no MJPEG chunk went out. The wait was removed
the same day; a drive command is now fire and forget, and stale replies are drained instead.

What that taught:

- The freeze was tied to commands, not to drawing: CRITICAL or SYNCED Δt with auto-compensation
  froze the video (the tracking handler calls `z21_manager.set_speed` synchronously), so did every
  start and stop. WARNING laps sent nothing and never froze. Panels in the frame were not
  involved: hidden, they are not drawn at all.
- **An event-loop stall cannot be seen from inside the video reader.** Its thread keeps reading
  while no chunk is sent, so it looks healthy. Diagnose it from outside: timestamp each frame of
  `/api/video_feed` and probe an async endpoint such as `/api/debug-status` every 50 ms. Every
  gap then lines up with a stall.
- The same lesson reads the other way round: a blocking call anywhere in the loop freezes the
  video for its duration. Camera reads are still on the loop and are the next known case
  (`docs/FUTURE_IDEAS.md`, "Camera I/O off the event loop").

## Camera and RTSP

- **One capture per consumer**: the daemon and the video feed each open the camera's configured
  stream, whatever the number of viewers (`docs/REMOTE_VIDEO.md`).
- **`CAP_PROP_BUFFERSIZE = 1` on every open and after every reconnect.** Without it the decoder
  queues frames and lag grows to about 20 s, and gate timestamps describe the past.
- TCP transport with a 5 s socket timeout: UDP over Wi-Fi loses packets and the decoder errors.
- A dropped stream is reopened with backoff; the daemon does not exit on a camera outage.
- Camera address, port and stream name are in `camera`; the credentials stay in
  `config.local.json`, merged on top.

## Debug overlay

`B` in the video panel toggles the overlay: boxes, hollow centre circles, name and confidence,
coloured per locomotive. It is one global flag in `video_feed.py`, so every viewer sees the same
state, and the hidden state also skips the drawing work.

Boxes can appear to run ahead of the image. The daemon's detections are fresh, the MJPEG viewer
has a buffered frame, so on a fast GPU the boxes lead the picture and on a slow link they trail
it. It is not a tracking error; the zero-lag way to look at detection is the standalone script,
where capture, inference and display share one loop.

## Training another locomotive

1. Record ten to fifteen minutes of the layout with `scripts/utils/1_record_video.py`, covering
   curve, straight, tunnel exit and both directions.
2. Extract frames with `2_extract_frames.py` (one every few seconds is enough).
3. Annotate with Roboflow (assisted) or labelImg, one class per locomotive, named with the DCC
   address prefix.
4. Train with `scripts/utils/3_train_yolo_colab.py` on a Colab GPU: YOLOv8n, 640, about 50 epochs.
5. Export for the host (TensorRT on the PC, CoreML on the Mac), put the files in `scripts/models/`
   and restart the backend.

Two traps: the annotation preprocessing must match the training flag (stretch to a square versus
fit and pad; a mismatch costs several mAP points), and the class list in `yolo_tracker.py` must
grow with the model, or the new class is detected and never attributed.

## Performance

Measured 2026-09-10, inference only, dummy 480x640 frame, `imgsz` 640, 50 iterations after warm
up, median and p95:

| Machine | Runtime | Inference | Notes |
| --- | --- | --- | --- |
| Mac, M5 Pro | CoreML `.mlpackage` on the ANE | 5.2 ms / 5.5 ms p95 | about 190 FPS |
| PC, RTX 2060 Super | TensorRT `.engine` | 3.9 ms / 4.3 ms p95 | about 250 FPS |

Inference is not the bottleneck at this size: the pipeline is bound by RTSP decode, JPEG encode
and the network. Before the exports, PyTorch inference was slow enough that the daemon skipped
frames and the boxes trailed the image by seconds; the formats, the export command and its traps
are in `docs/TENSORRT_OPTIMIZATION.md`.

## Decisions and dead ends

- **Pure motion detection was abandoned.** Background subtraction (MOG2) reacted to light,
  shadows and the layout itself, and could not tell the lead from the rear. YOLO with a custom
  dataset replaced it; the four motion approaches tried stay in
  `docs/archive/CHANGELOG_ARCHIVE.md`.
- **Pixel-to-centimetre calibration was dropped.** The camera is a wide angle with visible
  distortion, so px/cm varies with distance; since lead and rear are at the same distance when
  they matter, pixel deltas compare fine.
- **Distance in metres / homography was dropped in favour of gate timing.** It needs both
  locomotives visible at once; on the figure eight that happens about 0.5% of the time, and 3%
  on the oval, too little to act on.
- **Shared frame queue between daemon and video feed: dead.** A queue couples the two rates, so a
  slow viewer could stall recognition, and it did not fix the freeze it was built for. Do not
  bring it back (`docs/REMOTE_VIDEO.md`).
- **Standard (axis-aligned) model as the active model: superseded by OBB.** The standard
  confidence and IoU values survive only as the `tracking_standard` preset in the configuration.
- **OBB carrying the tuned values of the standard model: rejected.** It detected too little at
  distance, and lowering the confidence to compensate produced false positives on wagons and
  double boxes. OBB needs a higher confidence and a lower IoU than axis-aligned boxes, because a
  rotated box geometrically overlaps its neighbour less; both live in `tracking`.
- **Track occupancy map on an SVG layout: postponed.** Debug boxes over the video already cover
  the need, and the perspective transform was a day and a half of work for little gain. Revisit
  only if the boxes stop being enough.
- **A separate "software sync" mode was closed as a duplicate of Virtual Consist Mode**: it wrote
  no CVs in the plan, but a locomotive in a DCC consist ignores its own address, so the mode has
  to free CV19 once. `docs/VIRTUAL_CONSIST_MODE.md`.
- **"Consist" means one or more locomotives**, and a single one is tracked with
  `rear_address: null`. Renaming the concept to "entity" or "train" across the code was rejected:
  two hundred occurrences in ten files for a semantic gain only. The cost is that a lone
  locomotive is called a consist in the code and in the UI.
- **Permanent CV adjustment of the adjust locomotive from Δt (auto CV adjust) is not
  implemented** and is low priority: Virtual Mode compensates in real time, and a write that
  survives a power cycle should be deliberate. The safety envelope planned for it (±5 steps per
  session, 30 s cooldown, confirmation) was never needed.
