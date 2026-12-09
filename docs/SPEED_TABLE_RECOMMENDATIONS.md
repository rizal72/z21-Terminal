# Speed Table Recommendations and Auto-Tuning

How the system measures a consist's speed mismatch, turns it into CV67-94 suggestions, and the loop that
closes the gap. The viewer and the write path are in [SPEED_TABLE_VIEWER.md](SPEED_TABLE_VIEWER.md); the
per-decoder rules in [SPEED_TABLE_DECODER_BEHAVIOR.md](SPEED_TABLE_DECODER_BEHAVIOR.md).

## The problem

Two locomotives in a consist never run identical speeds at every throttle step. Matching them by hand with
JMRI is slow and imprecise, and even a matched pair drifts once the motor curves diverge.

The system measures the mismatch directly: when the two locos cross a gate pair, the arrival time difference
`delta_t = arrival_adjust - arrival_reference` is recorded with the DCC speed at that moment. Positive Δt: the
adjust loco is slower. Negative: it is faster. The whole point of a speed table is to cancel that difference at
every speed, not only at the ends.

## Why the speed table and not CV2/CV5/CV6

The three-point curve is a two-parameter fix: CV5 sets the top speed, CV2 the start, CV6 one midpoint. It cannot
correct a motor that is right at 40-60 and drifts at 80+, which is exactly the failure of the loco with the
detached SMD capacitor (see [LOCOMOTIVES.md](LOCOMOTIVES.md)).

With CV29 bit 4 set, CV67-94 hold 28 independent values, one per speed step, so any non-linear curve can be
followed. The same reason makes it the permanent fix for a hardware-level quirk: it lives in the decoder and
works with z21-Terminal switched off, where the Virtual Mode compensation does not.

## The data

`delta_t` events carry `consist_id`, `speed`, `status` and `delta_t`; the dashboard derives them from gate
crossings ([COMPUTER_VISION.md](COMPUTER_VISION.md)). The analytics query `get_speed_correlation` in
`backend/services/data_db.py` pairs each crossing with the speed in force, giving a Δt-by-speed chart
(`SpeedCorrelationChart.jsx`, Analytics panel) with dynamic thresholds and error bars. That chart is the raw
view; recommendations are the distilled one.

## The weighted algorithm

`DataDB.get_critical_events_by_speed()` in `backend/services/data_db.py` is the single source.

Three filters, in order:

1. **Per-CV freshness.** `cv_modification_timestamps` holds one timestamp per step per loco. An event older
   than the timestamp of the CV that governs its speed is ignored: after a write, only post-write data counts.
   The CV for a speed comes from `speed_to_jmri_step` then `jmri_step_to_cv`.
2. **Current vs historical.** The current session is split from the last five sessions.
3. **Weighting.** If the current session has at least `recommendation_threshold` events at that speed, the split
   is 80 percent current / 20 percent historical; otherwise 20 / 80. Counts and the mean are weighted the same
   way, so the recommendation follows today's behaviour when there is enough of it and history otherwise.

A speed is **fixed** when its last tested session has at least 3 `delta_t` events and a CRITICAL rate below
20 percent. Fixed speeds produce no recommendation, so the list clears itself when a change worked.

`calculate_cv_recommendations()` in `backend/services/speed_table_helpers.py` then builds one entry per speed
with a weighted CRITICAL count of at least 5 (the hard threshold, separate from `recommendation_threshold`),
mapping speed to step to CV.

### Why the adjustment is always ±1

The first version scaled the step with the CRITICAL count: `(critical_count // 5) * 2`. Eighty-three CRITICAL
events became an adjustment of -32, a number that has nothing to do with the decoder being off. A
misconfigured CV is off by a roughly constant amount; more CRITICALs mean more confirmation, not a bigger
error. The adjustment is therefore fixed at one unit, applied repeatedly until the speed tests clean:

```
adjust -1 -> run a session -> still CRITICAL? -1 again -> ... -> recommendation disappears
```

### Direction

From the sign of the weighted mean Δt, not from the event count:

* `mean_delta_t < 0` (adjust loco arrives first, it is faster) -> decrease the CV.
* `mean_delta_t > 0` (it arrives second, slower) -> increase the CV.

The original code always increased the CV, which made a fast loco faster. Every recommendation now carries
`cv_delta` whose sign matches this rule.

### ESU endpoints

On ESU mfx decoders CV67 and CV94 are read-only, so a recommendation at step 1 becomes CV2 (Vstart) and at step
28 becomes CV5 (Vhigh), flagged `esu_endpoint`. Those are the curve's endpoints, so no smoothing is applied to
their neighbours: the user decides whether step 27 or 26 needs a manual nudge. Same behaviour as JMRI.

## Configuration

`recommendation_threshold` is a per-consist key of the stored configuration (Consist Manager, advanced field).
It is lower for asymmetrical gates, which yield one usable crossing per lap, and higher for symmetrical ones.
Seeded values live in `config.seed.json`; the live ones in the database.

`debug.enabled` in `config.local.json` adds the Speed Analysis debug panel, which shows every tested speed with
its current/historical split and weighted result, not only the recommended ones. Speed 0 is excluded: a stopped
loco is not a mismatch.

## Reading a recommendation

Each entry carries the speed, the JMRI step, the CV index, current and suggested value, the delta, weighted
CRITICAL and WARNING counts, the weighted mean Δt, and a `debug_info` breakdown. The viewer renders the
breakdown inline under the recommendation:

```
CV86 = 128 -> 130 (+2)
Δt +0.96s   12 critical   5 warning   Speed 88
  current: 12 events, Δt +1.5s (80%) | historical: 45 events, Δt -0.3s (20%)
```

## The tuning loop

Recommendations are derived, never stored: nothing is consumed by opening the page or cancelling. They vanish
only when new data says the speed is fixed.

A single crossing at a speed says almost nothing: the track, the operator and the camera all add noise, so a
speed needs ten or more crossings before a ±1 can be trusted, spread over more than one session, and one
direction (forward or reverse) is not evidence for the other. The status classification already absorbs the
gross outliers, which is why a bad lap does not by itself produce a recommendation.

1. Set the endpoints first, manually: top speed on CV5, then shape the curve on CV68-93 (the method and its
   acceptance test are in [SPEED_TABLE_DECODER_BEHAVIOR.md](SPEED_TABLE_DECODER_BEHAVIOR.md)).
2. Run a session covering the problem speeds, one speed per lap segment.
3. Apply the recommendations that make sense. Each write of a CV invalidates the older data for that speed, so
   the next recommendation for it rests only on post-write runs.
4. Re-test the same speeds. A speed that reaches the fixed rule drops out of the list; one that stays joins the
   next round of ±1.

## Decisions and dead ends

* **All events weighted equally** (the first algorithm): 50 old sessions of "too fast" drowned today's "too
  slow" and the advice pointed the wrong way. Replaced by the current/historical split plus per-CV freshness.
* **Adjustment scaled by CRITICAL count**: dropped, reason above. Superseded by the fixed ±1.
* **Filtering by whole-locomotive modification timestamp**: rejected as too blunt. A single CV write hid the
  history of every speed; replaced by the per-CV filter.
* **Python `round()` for CV values and means**: banker's rounding made 0.5 go to even and smoothing misfired.
  All rounding goes through `js_round` in `backend/math_utils.py`, which is half-up like JavaScript.
* **Smoothing on ESU endpoint recommendations**: removed, it used the Vstart/Vhigh value as if it were the CV94
  value and produced a wrong curve. Endpoints are not smoothed.
* **Multi-session averaging and confidence intervals**: considered, not built; the weighted window covers the
  need without a second statistic.

## Still open

Applying recommendations is still a click on "Apply & Write to Decoder"; automatic tuning (read the decoder,
compute, write, verify in one flow) is not implemented. The candidate features, with their constraints, are in
[FUTURE_IDEAS.md](FUTURE_IDEAS.md). Backing up CVs before a session remains manual, and the Hornby decoder still
needs its Bluetooth app for a read-back.

## See also

* [SPEED_TABLE_VIEWER.md](SPEED_TABLE_VIEWER.md): the editor, the write path, the indicators.
* [SPEED_TABLE_DECODER_BEHAVIOR.md](SPEED_TABLE_DECODER_BEHAVIOR.md): ESU vs NMRA, the manual matching method.
* [ANALYTICS.md](ANALYTICS.md): how `delta_t` and statuses are produced.
* [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md): `locomotive_speed_table`, `cv_modification_timestamps`.
