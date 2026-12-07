# Consists

A consist is two locomotives driven as one train, plus the gate geometry that measures whether
they stay in step. Which consist holds which locomotives belongs to the stored configuration:
the `consists` document in the Postgres `config` table, seeded from `config.seed.json`, edited
from the dashboard (Consist Manager, see `CONSIST_MANAGER_UI.md`). This page explains what those
fields mean, and the roster facts the consists depend on.

## Two role pairs, on purpose

**Lead / rear** is the functional pair, inherited from the JMRI consist definition. The lead
carries the sound decoder and the controllable functions, the rear supplies motor power. The
tracker does not care about the order: every locomotive is recognised by its own address.

**Reference / adjust** is the hardware pair used for speed matching. The reference locomotive is
never commanded off its target speed; only the adjust one is offset, so that a stable decoder
carries the train while an unstable one is pulled into step. The two pairs are separate fields
(`reference_loco`, `adjust_loco`, as addresses) because they answer different questions, and on
this layout they come out inverted: the sound decoders are also the unstable ones, so the JMRI
lead is usually the adjust locomotive.

Consequences worth remembering:

- Functions are a property of locomotives, not of the consist: `handle_set_function` in
  `backend/websocket_handlers/ws_control.py` sends F0 to every locomotive in the consist and
  F1-F28 to the lead only.
- In the dashboard a locomotive flagged `in_consist` loses speed and direction (only functions
  remain, `ConsistController.jsx`). The CLI (`scripts/z21_controller.py`) stays permissive: a loco
  in a virtual consist still answers its own address, so selecting it drives that loco alone, and
  the CLI says so instead of blocking. In DCC mode the decoder ignores its own address, and the
  CLI warns that only functions will reach it.
- The YOLO class name embeds the DCC address: changing CV1 of a trained locomotive breaks
  detection silently.

## Gate timing: Δt

Δt is the time gap between the two locomotives crossing their gates, computed once per frame in
`calculate_delta_t_centralized` (`backend/tracking/yolo_tracker.py`). A consist needs exactly two
gates; with none it is skipped by the tracker and becomes a software-only consist.

Two modes, selected by `gate_assignment`:

- **Asymmetric** (`gate_assignment` is an object holding a `reference` gate and an `adjust` gate):
  one pairing only, Δt = adjust@adjust_gate − reference@reference_gate. Needed when the track
  produces each crossing once per lap.
- **Symmetric** (`gate_assignment` null): both cross-gate combinations, lead@G1 with rear@G2 and
  lead@G2 with rear@G1, are valid.

Sign convention is the same in both modes: Δt > 0 means the reference passed first and the adjust
loco is too slow (speed it up); Δt < 0 means the adjust loco is too fast (slow it down). Both
timestamps must be newer than the last accepted Δt, and a |Δt| above `tracking.timing_thresholds.max_delta_t`
is discarded, so a stale or implausible crossing never moves a locomotive.

## Geometry

The layout offers two kinds of consist geometry, and the choice of timing mode follows from it:

- The inner figure-8: a lap crosses the gate pair in one order only (fewer crossings per lap, so
  fewer Δt events per session), which is why it runs asymmetric mode and a lower
  `recommendation_threshold` than the oval.
- The outer oval: both orders occur, so symmetric mode works and the threshold is higher.

`recommendation_threshold` is per consist, in the config: it is the number of current-session events
below which the speed-table recommendations lean on history instead of the current session
(`SPEED_TABLE_RECOMMENDATIONS.md`).

## Which locomotives the tracker can see

`ADDRESS_TO_CLASS` / `CLASS_NAMES` in `backend/tracking/yolo_tracker.py` cover four addresses
(1, 5, 7, 8). A consist holding a locomotive outside that set is skipped at daemon start with a
warning, and a locomotive outside it can never be recognised. Giving a new locomotive a class means
retraining the model (`docs/archive/JEV_INTEGRATION_ANALYSIS.md`, section 3); loco 6 has none.

## Roster facts that stay

The roster itself (addresses, CV values, speed tables) lives in the database; see
`DATABASE_POSTGRES.md`. What is hardware, and therefore still documented here:

- Decoder families in use: ESU LokSound V4.0 (sound), ESU LokPilot 5 (motor), Hornby TXS (sound).
- **Hornby TXS decoders cannot be read in operations mode** (writes work). CVs of that locomotive
  must be read on a programming track or through the Hornby app. This is the same limitation
  `Z21_PROTOCOL.md` records for CV reads.
- **Zimo MX630 CV writes were never tested** (the locomotive carrying it is not in service), so
  the mode toggle is unverified on it.
- **Loco 7 has a detached SMD capacitor** (~0.5 mm, motor power smoothing, on the PCB side
  opposite the decoder). Its speed drifts at constant DCC speed, and the fault is not repairable by
  hand: the part is too small for manual soldering and the sound decoder is not replaceable on a
  whim. Virtual Mode compensation is the working around it. This fault is why YOLO tracking and
  automatic speed compensation exist at all; a consist that uses that locomotive without
  compensation runs out of sync.

## Decisions and dead ends

- **Reference/adjust kept as separate config fields, not one section with an `is_reference` flag**:
  rejected because it merges two criteria (sound/functions vs decoder stability) that only happen
  to coincide on this layout.
- **Lead always reference, rear always adjust (one pair instead of two)**: rejected. Functions
  F1-F28 go to the lead only, and the sound is in the locomotives that are also the unstable
  decoders, so reordering the consist to make the stable one lead would lose the sound functions,
  show the other decoder's function list, and move the correction and the speed table to the
  other locomotive. A change of reference from the Consist Manager takes effect at once: it
  updates the speed compensation and restarts the tracker, which holds its own copy of the pair;
  the restart closes the analytics session, and one that has no delta-t yet is discarded.
- **Overlapping gates (both gates at one position, so the two timestamps of a pair are identical)**
  tried for the figure-8, superseded by asymmetric `gate_assignment`: distinct gates plus a single
  allowed pairing give the same clean Δt without depending on a camera-framing trick.
- **Auto-detecting which locomotive is physically ahead from YOLO coordinates**, then warning when
  it disagrees with the configured lead: never implemented, low priority, sensitive to camera
  position.
- **Proportional compensation** (offset = Δt × 5 steps, any |Δt| above 100 ms) replaced by the
  bang-bang scheme described in `VIRTUAL_CONSIST_MODE.md`: with noisy detections the proportional
  form oscillated instead of converging.
