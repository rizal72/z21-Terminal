"""Offline check: a gate passage keeps its FIRST timestamp.

The detection often drops for a few frames near the gates. A loco seen inside a
gate, lost, and seen again inside the same gate must not register a second, later
passage: the delta-t has to use the first one. A loco never seen entering, whose
first detection is already inside the gate, must still count.

Run: venv/bin/python test/check_gate_first_passage.py
No model, no camera, no Z21: the tracker object is built by hand and time is faked.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))

import tracking.yolo_tracker as yt  # noqa: E402

G_REF, G_ADJ = 1, 2
GATES = {
    G_REF: {"center_x": 100, "center_y": 100, "width": 40, "height": 40, "angle": 0},
    G_ADJ: {"center_x": 500, "center_y": 100, "width": 40, "height": 40, "angle": 0},
}
IN_REF, IN_ADJ, OUTSIDE = (100, 100), (500, 100), (300, 300)
REF, ADJ = 5, 1  # rear is the reference, lead is adjusted

clock = {"t": 0.0}
yt.time.time = lambda: clock["t"]
yt.log = lambda *a, **k: None


def make_tracker():
    t = yt.YOLOTracker.__new__(yt.YOLOTracker)
    t.debug_enabled = False
    t.delta_t_max_threshold = 10.0
    t.gates = GATES
    t.consist_config = {10: {"gate_ids": [G_REF, G_ADJ], "lead_address": ADJ, "rear_address": REF,
                             "reference_loco": REF, "adjust_loco": ADJ,
                             "gate_assignment": {"reference": G_REF, "adjust": G_ADJ}}}
    gids = [G_REF, G_ADJ]
    t.consist_data = {10: {
        "lead_pos": None, "rear_pos": None,
        "gate_timestamps": {"lead": {g: None for g in gids}, "rear": {g: None for g in gids}},
        "gate_states": {"lead": {g: False for g in gids}, "rear": {g: False for g in gids}},
        "delta_t": None, "delta_t_type": None, "last_delta_t_time": 0, "gate_crossing_count": 0,
        "last_ignored_delta_t1": None, "last_ignored_delta_t1_time": 0,
        "last_ignored_delta_t2": None, "last_ignored_delta_t2_time": 0,
    }}
    return t


def run(frames):
    """frames: list of (time, lead_pos, rear_pos). Lead = adjust loco, rear = reference."""
    t = make_tracker()
    for when, lead, rear in frames:
        clock["t"] = when
        t._update_gate_timing(10, lead, rear)
    return t.consist_data[10]["delta_t"]


def check(name, frames, expected):
    got = run(frames)
    ok = got is not None and abs(got - expected) < 1e-6
    print(f"{name}: {'OK' if ok else 'FAIL'} (delta-t {got}, expected {expected:+.1f})")
    return ok


results = [
    # Adjust loco enters its gate at 100.0, detection drops, reappears inside at 100.4;
    # the reference passes at 101.0. Delta-t must use 100.0, not 100.4.
    check("flicker inside the gate keeps the first passage", [
        (99.0, OUTSIDE, OUTSIDE),
        (100.0, IN_ADJ, OUTSIDE),
        (100.2, None, OUTSIDE),
        (100.4, IN_ADJ, OUTSIDE),
        (100.6, OUTSIDE, OUTSIDE),
        (101.0, OUTSIDE, IN_REF),
    ], 100.0 - 101.0),
    # Adjust loco never seen entering: its first detection is already inside the gate.
    check("first detection already inside the gate still counts", [
        (99.0, None, OUTSIDE),
        (100.5, IN_ADJ, OUTSIDE),
        (101.0, OUTSIDE, IN_REF),
    ], 100.5 - 101.0),
    # Two laps: after leaving the gate (seen outside) the next lap registers again.
    check("next lap after a real exit registers again", [
        (99.0, OUTSIDE, OUTSIDE),
        (100.0, IN_ADJ, OUTSIDE),
        (100.5, OUTSIDE, IN_REF),
        (101.0, OUTSIDE, OUTSIDE),
        (110.0, IN_ADJ, OUTSIDE),
        (111.0, OUTSIDE, IN_REF),
    ], 110.0 - 111.0),
]
sys.exit(0 if all(results) else 1)
