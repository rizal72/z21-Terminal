# Consist modes: virtual and DCC

A consist can be driven in two ways, and the difference lies only in what the decoder receives.

- **DCC**: CV19 of both locomotives holds the consist address. Speed commands go to the consist
  address and the Z21 does the synchronisation.
- **Virtual**: CV19 = 0, each locomotive answers to its own address and the backend drives lead and
  reference separately. Only in this mode can speed compensation act, because it
  needs two distinct commands.

The mode lives in two places: `virtual_mode` in the saved configuration (the `consists` document) and
the operational state in the `consist_state` table (mode, active compensation, Δt, accumulated
compensation). At startup `z21_manager._load_persisted_state` reads `consist_state`; if the row is missing
it falls back to virtual with compensation active. The why and the Δt logic are in
`CONSISTS.md`.

## Who writes CV19

The dashboard path is `backend/routers/config.py`, no longer a consist manager method:

- `POST /api/consists` creates the consist, virtual by default, and writes CV19 (0 or the consist
  address) in operations mode on both locomotives.
- `PUT /api/consists/{address}`, if the mode changed in the request, goes through
  `enable_virtual_mode` / `disable_virtual_mode` like the toggle. Writing only CV19 left the operational
  state, the one the speed commands follow, on the old mode even after a restart.
  Offline check: `test/check_consist_virtual_mode.py`.
- `DELETE /api/consists/{address}` first writes CV19 = 0 if the consist was in DCC, so the
  locomotives do not stay bound to a consist that no longer exists: it uses `enable_virtual_mode`, not
  `disable_virtual_mode`.
- The toggle in the panel (`ConsistController.jsx`) goes through WebSocket: `toggle_virtual_mode` and
  `toggle_auto_compensation` end up in `backend/websocket_handlers/ws_control.py`, which calls
  `enable_virtual_mode` / `disable_virtual_mode` and saves the state in `consist_state`.

In every case the write is in operations mode: no programming track, no
locomotive to move. If one of the two writes fails the configuration is already saved: the
response says so, instead of pretending the mode was applied.

## Speed compensation

The loop runs on every Δt the tracker publishes: if the consist is virtual, compensation is
active and the speed is not zero, `set_speed` is called again with `is_auto_compensation=True`
(`backend/websocket_handlers/ws_tracking.py`). Inside `z21_manager.set_speed`:

- Below `|Δt| < warning` (threshold of `tracking.timing_thresholds`) the adjust locomotive returns to the
  requested value in one go and the accumulated compensation resets to zero.
- Above `|Δt| > critical` the adjust receives a fixed offset of 2 steps, upwards if it is
  late, downwards if it is early. Only the adjust is touched.
- Between `warning` and `critical` nothing is done: it is the dead band that avoids chasing the
  noise of the detections.
- At limits 0 and 126 the compensation that does not fit passes to the reference, and every five consecutive
  overflows a warning suggests acting on CV2/CV5.
- Stop and reverse reset Δt and compensation: compensation only applies when running forward.
  This is why timing makes no sense in reverse.

The applied state (speed and correction of adjust and reference) is saved in the consist for the
UI, which shows Δt and corrections next to the slider.

If the YOLO model is not found, `tracking_manager` disables and persists compensation on all
consists: without Δt there is nothing to chase, while Virtual Mode stays available.

## Known limits

- Two gates per consist and active tracking are needed, otherwise Δt does not arrive.
- Forward only (see above).
- The step of 2 is empirical: it corrects quickly but stays sensitive to detection precision.
- The proposed output is not a PID: with distant gates and few events per lap a continuous adjustment
  would have little to chase.
- The CV19 writes on ESU and Hornby TXS are verified; on Zimo MX630 never tried (the locomotive
  is not in service).

## Decisions and dead ends

- **CV19 in operations mode instead of the programming track**: the locomotives stay on the
  layout and the mode change is a click, immediately reversible.
- **Virtual as default at creation**: it is the safe mode, the locomotives answer to their own
  address and nothing moves unexpectedly.
- **Proportional compensation** (`int(Δt × 5)` steps, active beyond 100 ms) abandoned:
  with noisy Δt it oscillated. Replaced by a fixed step, critical threshold and dead band, with immediate
  return into the synchronised zone.
- **State persisted in a JSON file** replaced by the `consist_state` table: a single writer per
  host, shared between Mac and PC and no copies to align at deploy.
- **Progressive decay of compensation** discarded in favour of immediate return: with
  sparse events (one pass per lap) the decay arrived late and left overshoot.
