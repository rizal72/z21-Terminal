"""Offline check: switching virtual/DCC mode from the Consist Manager (PUT /api/consists)
must change the runtime mode that speed commands follow, and persist it.

Run: venv/bin/python test/check_consist_virtual_mode.py

No Z21, no server, no database writes: config load/save, broadcast, the Z21 link
and state persistence are all replaced by fakes.
"""
import asyncio
import copy
import sys
import types

import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))

import routers.config as rc  # noqa: E402
from z21_manager import Z21Manager  # noqa: E402

CONFIG = {"consists": {"10": {"lead_address": 1, "rear_address": 5, "virtual_mode": True,
                              "reference_loco": 5, "adjust_loco": 1, "gate_ids": []}}}
saved = {}
rc.load_config = lambda: copy.deepcopy(CONFIG)
rc.save_config = lambda cfg: saved.update(cfg=cfg)


async def _noop():
    return None

rc.broadcast_initial_state = _noop
fake_main = types.ModuleType("main")
fake_main.refresh_consist_data_inplace = lambda: None
fake_main.consist_data = {10: {"locomotives": [{"address": 1}, {"address": 5}], "functions": []}}
sys.modules["main"] = fake_main


class FakeZ21:
    def __init__(self):
        self.writes = []

    def write_cv_ops_mode(self, addr, cv, value):
        self.writes.append((addr, cv, value))
        return True


def make_manager(virtual):
    m = Z21Manager.__new__(Z21Manager)
    m.z21 = FakeZ21()
    m.persisted = 0
    m._save_persisted_state = lambda: setattr(m, "persisted", m.persisted + 1)
    m.consist_state = {10: {"virtual_mode": virtual, "auto_compensation_enabled": virtual,
                            "locomotives": [{"address": 1}, {"address": 5}], "functions": {}}}
    return m


async def switch(start, target):
    CONFIG["consists"]["10"]["virtual_mode"] = start
    saved.clear()
    m = make_manager(start)
    res = await rc.update_consist("10", {"virtual_mode": target}, z21_manager=m)
    st = m.consist_state[10]
    cv = 0 if target else 10
    ok = (res["success"] and st["virtual_mode"] is target and st["auto_compensation_enabled"] is target
          and m.persisted >= 1 and saved["cfg"]["consists"]["10"]["virtual_mode"] is target
          and sorted(m.z21.writes) == [(1, 19, cv), (5, 19, cv)])
    name = "virtual -> DCC" if start else "DCC -> virtual"
    print(f"{name}: {'OK' if ok else 'FAIL'} (runtime {st['virtual_mode']}, writes {m.z21.writes}, persisted {m.persisted})")
    return ok


async def main():
    results = [await switch(True, False), await switch(False, True)]
    return all(results)

sys.exit(0 if asyncio.run(main()) else 1)
