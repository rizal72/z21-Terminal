# Consists

Active assignments live in the stored configuration (`consists`). This page explains what the
configuration means and the geometry it depends on.

| Consist | Lead | Rear | Reference (gate) | Adjust (gate) | Threshold |
| --- | --- | --- | --- | --- | --- |
| 10 C10 Interno | 1 Gr.675 017 | 5 D645 014 | 5 at gate 3 | 1 at gate 4 | 5 |
| 11 C11 Esterno | 7 E656 239 | 8 E444 056 | 8 | 7 | 10 |

A locomotive that belongs to a consist is limited to functions in the UI
(`ConsistController.jsx:405`; the flag comes from `roster_loader.py`): speed and direction
come from the consist, not from its own panel. Loco 6 D445 1140 belongs to no consist, so it
keeps its own speed and direction, driven from its own panel.

The CLI stays permissive on purpose: a loco that belongs to a virtual consist still answers its
own address, so selecting it drives that loco alone, while the dashboard keeps speed and
direction locked for any loco in a consist. In DCC mode (CV19) the decoder ignores its own
address and nothing moves: the CLI says so instead of blocking the command.

## Geometry

Consist 10 runs the inner figure-8: only the gate 3 / gate 4 pairing is valid (asymmetric
gates, fewer crossings per lap, hence threshold 5), with the rear as reference at gate 3 and
the lead as adjust at gate 4.

Consist 11 is symmetric: both L7@G1-L8@G2 and L7@G2-L8@G1 are valid (oval track), threshold 10.

## Which locomotives the tracker can see

`CLASS_NAMES` in `backend/tracking/yolo_tracker.py` covers locomotives 1, 5, 7 and 8: a
consist holding a loco outside that set is skipped by the tracker, and a loco outside it can
never be recognised. Loco 6 has no class at all, so giving it one means retraining
(`docs/archive/JEV_INTEGRATION_ANALYSIS.md`, section 3).
