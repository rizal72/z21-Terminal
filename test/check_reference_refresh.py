"""Offline check: changing the reference loco from the Consist Manager (PUT /api/consists) must
reach the running Z21Manager (speed compensation) and restart the tracker (delta-t sign), and a
save that leaves the pair untouched must do neither.

Run: venv/bin/python test/check_reference_refresh.py

No Z21, no server, no database writes: config load/save, broadcast and the tracker manager are
replaced by fakes.
"""
import asyncio
import copy
import os
import sys
import types

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))

import routers.config as rc  # noqa: E402

CONFIG = {"consists": {"10": {"lead_address": 1, "rear_address": 5, "virtual_mode": True,
                              "reference_loco": 5, "adjust_loco": 1, "gate_ids": []}}}
rc.load_config = lambda: copy.deepcopy(CONFIG)
rc.save_config = lambda cfg: None


async def _noop():
    return None

rc.broadcast_initial_state = _noop
rc._sync_consist_state = lambda *a, **k: None


class FakeTracking:
    def __init__(self, running):
        self.daemon_task = object() if running else None
        self.calls = []

    async def stop_tracking(self):
        self.calls.append("stop")

    async def start_tracking(self):
        self.calls.append("start")


class FakeZ21Manager:
    def __init__(self):
        self.reference_locos = {"10": {"reference": 5, "adjust": 1}}
        self.z21 = None


async def run(request, running=True):
    tracking = FakeTracking(running)
    fake_main = types.ModuleType("main")
    fake_main.refresh_consist_data_inplace = lambda: None
    fake_main.consist_data = {}
    fake_main.tracking_manager = tracking
    sys.modules["main"] = fake_main
    manager = FakeZ21Manager()
    res = await rc.update_consist("10", request, z21_manager=manager)
    return res, manager.reference_locos["10"], tracking.calls


async def main():
    results = []

    res, pair, calls = await run({"reference_loco": "lead"})
    ok = res["success"] and pair == {"reference": 1, "adjust": 5} and calls == ["stop", "start"]
    print(f"reference rear -> lead: {'OK' if ok else 'FAIL'} (pair {pair}, tracker {calls})")
    results.append(ok)

    res, pair, calls = await run({"reference_loco": "rear"})
    ok = res["success"] and pair == {"reference": 5, "adjust": 1} and calls == []
    print(f"same pair saved again: {'OK' if ok else 'FAIL'} (pair {pair}, tracker {calls})")
    results.append(ok)

    res, pair, calls = await run({"name": "C10 Interno"})
    ok = res["success"] and pair == {"reference": 5, "adjust": 1} and calls == []
    print(f"save without reference field: {'OK' if ok else 'FAIL'} (pair {pair}, tracker {calls})")
    results.append(ok)

    res, pair, calls = await run({"reference_loco": "lead"}, running=False)
    ok = res["success"] and pair == {"reference": 1, "adjust": 5} and calls == []
    print(f"change with the tracker off: {'OK' if ok else 'FAIL'} (pair {pair}, tracker {calls})")
    results.append(ok)

    return all(results)

sys.exit(0 if asyncio.run(main()) else 1)
