# Speed Table Viewer

The 28-bar editor for CV67-94 of a consist's adjust locomotive: read from the database, edited as a curve,
written straight to the decoder, and annotated with the Δt recommendations.

## Where it lives

Analytics panel, "Speed Tuning" tab. It requires a consist (C10 or C11): the bars show the adjust loco of the
selected consist, since the reference loco defines the target speed and is never adjusted
([CONSISTS.md](CONSISTS.md)).

Above the bars: three summary cards (loco address and CV count, problematic speeds, recommended CVs), the
session ID, and the action buttons. Under the bars: the recommendation list, the optional Speed Analysis debug
panel, and for ESU decoders the Vstart/Vhigh inputs.

## Where the values live

`locomotive_speed_table` (one row per loco) holds `step_1..step_28` (CV67-94) plus `vstart` (CV2), `vhigh`
(CV5) and `decoder_type`, the last three filled for ESU decoders and NULL/`nmra_standard` otherwise.
`cv_modification_timestamps` holds one row per loco and step with the time the value was last changed, which is
what the green indicator reads. Both are written by the backend only; a hand edit of the seed file does not
reach them.

The JMRI roster XML is still read as a fallback when the loco has no row, with no decoder metadata, so it is
treated as NMRA. New locomotives enter through `scripts/utils/import_single_locomotive.py`, which fills the same
columns through the same helpers the UI uses.

## Editing a curve

The bars are not 28 independent numbers: they are checkpoints interpolated linearly between each other. The
default checkpoints are the steps that carry the 10 percent labels, `[3, 6, 9, 12, 15, 17, 20, 23, 26, 28]`, so
an edit at a throttle percentage the operator actually uses reshapes everything between it and its neighbours.
The intermediate steps only matter during acceleration and deceleration, never as a commanded speed.

Two consequences worth knowing:

* A step that is not a checkpoint is recalculated, so its value cannot be edited directly.
* ESU steps 1 and 28 are read-only: the panel above shows CV2/CV5 instead, in the order the endpoints must be
  matched (see [SPEED_TABLE_DECODER_BEHAVIOR.md](SPEED_TABLE_DECODER_BEHAVIOR.md)).

### Float precision, integer output

The editing state keeps CV values as floats and rounds only for display, for the CSV, and at the moment of the
write. Rounding on every edit does not work: with checkpoints at 140 and 180 around a modified step, a -1
adjustment recomputes the intermediate value as 146.33, rounds back to 146, and nothing appears to happen for
three or four clicks before the neighbour finally moves. Keeping the fraction makes each click propagate.

### Percentages to steps

The 10 percent labels come from the backend's step formula, `floor(dcc_speed / 4.5) + 1`, capped at 28: 10
percent is DCC 12.6, step 3 (CV69); 50 percent is step 15 (CV81); 100 percent is step 28 (CV94). A `Math.round`
in the frontend misaligned every label by a step, so both sides use floor.

## Writing

`POST /api/speed-table/write/{consist_id}` takes the full `cv_values` map and writes all 28 CVs by Z21 POM, no
programming track. A full write is 2.7 to 2.9 s (measured: 2.81 s for 28 CVs), the pause between CVs sits inside
`write_cv_ops_mode()` so no caller has to sleep.

On success the backend saves the old values as the undo snapshot, then updates `cv_modification_timestamps`
**only for the CVs whose value actually changed**. Writing all 28 and stamping all 28 made every bar green after
a three-CV fix, and the indicator lost its meaning.

The write is fire-and-forget: a POM write packet (E6 30) gets no acknowledgement from the Z21, so
`write_cv_ops_mode()` returns True as soon as the command leaves. `failed_cvs` therefore catches a missing value
or an exception, never a decoder that silently ignored the write. The proof is a read-back (ESU, by POM) or the
decoder's own app (Hornby, Bluetooth only).

ESU endpoints are the one failure mode that is not a failure: `validate_cv_write_allowed()` blocks CV67 and
CV94, and the router keeps `blocked_cvs` apart from `failed_cvs`, so 26 written CVs with 2 blocked reports
success, updates the database and clears the recommendations. Counting blocked writes as errors left a
successful write unrecorded. A write is successful when `failed_cvs` is empty.

Undo (`POST /api/speed-table/undo/{consist_id}`) swaps current and previous values and writes them back, so it
can undo itself; it also clears `cv_last_modified`, which removes the green borders. It is one level deep.

`POST /api/speed-table/write-vstart-vhigh/{consist_id}` writes CV2 and/or CV5 for an ESU loco only. The reimport
endpoint still exists but the UI button is gone: the roster is a bootstrap source, not a daily one.

## What the bars say

* grey: no issue at that speed.
* amber: 5-9 weighted CRITICAL events; red: 10 or more.
* blue border and `*`: value changed in this session, not yet written.
* green top border: written through the UI at some point (`cv_last_modified > 0`), persists across reloads,
  removed by undo.

Severity outranks modification in the fill colour, so a red bar can also carry the green top border and the blue
asterisk. The top edge was chosen over the left one because a 2 px left border disappears on a narrow bar.

## Export

"Export CSV Only" and "Apply & Write to Decoder" both export a backup; the file name ends in `_backup` when
nothing was modified. The JMRI format is two columns, `CV,value`, one row per CV67-94, with suggested values
where a recommendation exists and current values elsewhere, so the file is a ready-to-import table
(DecoderPro, File, Import, CSV). That is the fallback path when the Z21 is not reachable, and the audit trail.

## Recommendations

Computed by the backend, not the viewer; the algorithm, the weighting, the fixed-speed rule and the ±1 policy
are in [SPEED_TABLE_RECOMMENDATIONS.md](SPEED_TABLE_RECOMMENDATIONS.md).

## Decisions and dead ends

* **Interpolating on every blur**: clicking a checkpoint without changing its value still rewrote the neighbours.
  The editor now compares old and new value and only then interpolates.
* **The editor owning the ESC key**: removed. ESC always reaches the global emergency stop; a safety command
  outranks cancelling an edit.
* **Rounding CV values inside the edit loop**: superseded by float state, integer output, reason above.
* **`Math.round` for step mapping**: superseded by floor, reason above.
* **Smoothing neighbours of an ESU endpoint recommendation**: dropped, it used CV2/CV5 as if it were the CV94
  value.
* **A JMRI re-import button in the UI**: hidden once the database became authoritative; the endpoint survives
  for scripted use.
* **A one-time SQLite-to-Postgres migration story**: moot, CVs live in the single Postgres database
  ([DATABASE_POSTGRES.md](DATABASE_POSTGRES.md)); a loco with no row is re-imported from the roster.
* **Emoji in the roster loader's errors and `._*.xml` files on macOS**: ASCII `[ERROR]` prefixes, and files
  starting with `._` are skipped before parsing, otherwise the XML parser fails on AppleDouble metadata.

## See also

* [SPEED_TABLE_RECOMMENDATIONS.md](SPEED_TABLE_RECOMMENDATIONS.md): how the suggestions are computed.
* [SPEED_TABLE_DECODER_BEHAVIOR.md](SPEED_TABLE_DECODER_BEHAVIOR.md): ESU vs NMRA rules, manual matching.
* [CV3_CV4_EDITOR.md](CV3_CV4_EDITOR.md): momentum, and how it interacts with tuning.
* [Z21_PROTOCOL.md](Z21_PROTOCOL.md): POM read and write.
* [CONSISTS.md](CONSISTS.md): decoder families and known faults.
