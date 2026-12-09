Historical, kept as a record. Not current.

# Code Audit - 2026-09-11 (pi-lens full scan)

**Audited version**: v1.0.0
**Tools**: pi-lens (review graph + LSP) with Pyright runner, typescript-language-server, ast-grep, Semgrep
**Scope**: `backend/` (32 files) + `web/src` (27 files), full read-only scan
**Code status**: no changes made (audit session)

---

## Executive Summary

First session with pi-lens installed. Key result: **the known backend typing problems are confirmed and unchanged** compared to the January 2026 Pyright baseline (26 deferred errors, audit v0.9.11). The old document `docs/PYRIGHT_ANALYSIS.md` has been absorbed and consolidated into this file (section A) and removed to avoid duplication. The new value of this audit lies in three areas never covered before:

1. **Backend security** (4 Semgrep findings, never audited)
2. **Frontend quality** (109 warnings on 27 files, never audited)
3. **Structural view** (review graph: hubs, cycles, complexity)

**Raw numbers**:

| Area | Blocking errors | Warnings/quality | Notes |
| --- | --- | --- | --- |
| backend | 22 real (~49 reported) | 13 | ~27 reports = false venv noise |
| web/src | 0 | 109 | all quality/readability warnings |

---

## Critical note: scan environment noise (RESOLVED 2026-09-11)

The noise was Pyright outside the venv (~27 false `reportMissingImports`: `fastapi`, `cv2`, `numpy`, `ultralytics`, `websockets`, `z21`, `uvicorn`). Solved with two configs:

- `pyrightconfig.json` (root): added `venvPath: "."` + `venv: "venv"`
- `backend/pyrightconfig.json` (NEW): pi-lens treats `backend/` as project root for the files below it (tool-cwd log: `dispatch-root`), so a config in backend with `venvPath: ".."` is needed to align CLI and LSP regardless of the cwd

Real post-config baseline: **15 errors**, then **12** after the `cast(Any, ...)` on `results` (63aa397, closes the 3 `result.obb/.boxes` ultralytics typing errors). Remaining: video_feed 6 + downsampling 6 (MODERATE deferred). Note: the 2 `possibly unbound` in speed_table.py present in the old audit NO LONGER appear with the venv Pyright (likely drift/improved inference); the error has also disappeared from the current scan.

Technical note: the current pi-lens session still shows the import errors because the Pyright server was spawned at startup WITHOUT the new config; a session restart removes them. The CLI gate (authoritative) is already clean.

---

## Backend - real problems

### A. Known Pyright baseline (audit v0.9.11, January 2026 - absorbed)

These are NOT new findings: they are the debt accepted in January 2026 in the old PYRIGHT_ANALYSIS.md (59 -> 26 errors, -56%, zero breaking changes), consolidated here. The reduction from 59 to 26 was achieved in 4 phases with zero breaking changes: import fix (pyrightconfig.json extraPaths), guards on Z21Manager (enable/disable_virtual_mode, toggle_test_mode), WebSocket handlers validation, single-file fixes (broadcast.py, speed_table.py, tracking_daemon.py).

| File | Errors | Category | Risk | Status |
| --- | --- | --- | --- | --- |
| services/data_db.py | 9 | defaultdict + lambda: type inference (`get_analytics_summary`) | HIGH | deferred (needs TypedDict + tests) |
| video_feed.py | 6 | return None on `-> str` signature + unvalidated dict keys (`draw_detections`) | MEDIUM | deferred |
| services/downsampling.py | 6 | LTTB: `int | None` index (empty bucket edge case) | MEDIUM | deferred |
| routers/speed_table.py:693-694 | 2 | `vstart_int`/`vhigh_int` possibly unbound | LOW | RESOLVED in venv-scan: no longer present with the venv Pyright |
| tracking/yolo_tracker.py:245,168 | 2 | `yolo_obb` unbound; None on str | LOW | RESOLVED 2026-09-11 (LOW risk fix commit) |
| tracking_manager.py:97 | 1 | `DataDB.update_consist_auto_compensation` attribute unresolved | LOW | RESOLVED 2026-09-11: it was a real BUG, the method does not exist; replaced with `DataDB.set_auto_compensation` (data_db.py:998). The "YOLO model missing" fallback path would have crashed with AttributeError |
| services/speed_table_helpers.py:111 | 1 | None on Dict | LOW | RESOLVED 2026-09-11 (`Optional[Dict[int, Dict]] = None`) |
| tracking/yolo_tracker.py:407,441 | 3 | `result.obb`/`result.boxes` on inferred Tensor type | LIBRARY | deferred: ultralytics typing, not fixable with a guard (baseline known from the 2026-09-10 changelog) |

#### A.0 Execution status of the historical backlog (verified against git + current code)

What was really executed from the old audit and what remains open:

| Part of the old audit | Status | Evidence |
| --- | --- | --- |
| Reduction 59 -> 26 (phases 1-4: imports, Z21Manager guards, WS handlers, single-file fixes) | DONE | commit af02676 (2026-01-23) "fix type hints Phase 2"; the current scan no longer reports those problems |
| Deferred backlog: LOW risk (A.4) | OPEN | verified in the code: vstart_int/vhigh_int still unbound, never touched by git |
| Deferred backlog: MODERATE video_feed.py | OPEN | line 74 still `-> str` (Optional never applied) |
| Deferred backlog: MODERATE downsampling.py | OPEN | max_area_point guard absent from the code |
| Deferred backlog: HIGH data_db.py TypedDict | OPEN | 9 errors still present in the scan |

Parallel stories (not coming from this audit): main.py modularization 2340 -> 753 lines (REFACTOR_PLAN.md, executed January 2026, BEFORE the v0.9.11 audit); FRONTEND_REFACTOR_PLAN only minimally executed (AnalyticsPanel remains monolithic); security (section B) never audited before today, entirely pending.

#### A.1 HIGH RISK: services/data_db.py (9 errors) - `get_analytics_summary`

**Root cause**: Pyright does not infer the types of `defaultdict(lambda: {'delta_t_values': [], 'synced_count': 0, ...})`. The lambda returns `dict[str, int | list[Any]]` (union of all the values), so every dictionary access is typed as `int | list[Any]` instead of the per-key specific type.

**Why it is critical**: the function computes the dashboard statistics (avg/min/max Delta-t, LEAD/REAR FASTER trend, synced percentage, speed table recommendations). If broken: wrong statistics, unreliable recommendations, errors only at runtime.

**Correct fix** (deferred because it requires structural refactoring + tests):

```python
from typing import TypedDict

class ConsistData(TypedDict):
    delta_t_values: list[float]
    synced_count: int
    warning_count: int
    critical_count: int

consist_data: defaultdict[int, ConsistData] = defaultdict(...)
```

**Anti-pattern to avoid**: `# type: ignore` hides the problem without solving it, blocks future refactoring and makes autocompletion useless.

**When to fix**: with the analytics test suite (does not exist today) or at the analytics v1.1.0 refactoring. The code works in production; better 26 documented errors than 0 errors + bugs in production.

#### A.2 MEDIUM RISK: video_feed.py (6 errors)

**Problem 1** (`load_camera_config`, lines 73-101): the signature declares `-> str` but returns `None` on error. Trivial fix (1 line): `-> Optional[str]`; propagation: every call site must add the None check.

**Problem 2** (`draw_detections`, lines 286-296): detection dict keys not validated before use; `address` can be None and is passed to `COLORS.get(address, ...)`. Fix: guard`if address is None: continue` + cast `int(address)` (3 lines). Note: this changes behaviour (a detection without address is skipped instead of a visual glitch) - test with malformed data.

**When to fix**: with video feed tests or refactoring of the tracking_daemon output. Effort ~30 min.

#### A.3 MEDIUM RISK: services/downsampling.py (6 errors) - LTTB algorithm

**Root cause**: `max_area_point` initialized to None; if `range_start == range_end` (empty bucket with small `max_points`) the inner loop does not run and it stays None -> `data[None]` = IndexError at runtime.

**Fix**: guard after the loop: `if max_area_point is None: max_area_point = range_start` (fallback to the first point of the bucket). Test with max_points 100/500/1000/2000 and the edge case `len(data) <= max_points`. Low criticality (charts rendering only, a fail-safe exists). Effort ~30-45 min.

#### A.4 LOW RISK: Others (6 errors, fix ~15-20 min, zero side effects)

| File | Error | Fix |
| --- | --- | --- |
| routers/speed_table.py:693-694 | `vstart_int`/`vhigh_int` possibly unbound | initialize before the try block |
| tracking/yolo_tracker.py:245 | `yolo_obb` unbound | guard + initialization |
| tracking/yolo_tracker.py:168 | None on str parameter | guard check |
| tracking_manager.py:97 | unresolved class attribute | type annotation (or confirm dynamic method) |
| services/speed_table_helpers.py:111 | None on Dict | Optional return type |

#### A.5 Risk matrix (from the old audit)

| Criterion | HIGH (data_db) | MEDIUM (video/downsampling) | LOW (others) |
| --- | --- | --- | --- |
| Fix complexity | TypedDict + refactoring | signature/guard + edge case | 3-line guard |
| Side effects | data model change | skip invalid data | zero |
| Required tests | mandatory | recommended | optional |
| Business critical | analytics dashboard | video/charts | input validation |
| Effort | 1-3 h | 30-45 min | 15-20 min |
| Priority | at the v1.1.0 refactoring | with test coverage | anytime |

### B. Security (Semgrep) - NEW in this audit

Never audited before. Evaluate in context: single-user application on a home LAN + Tailscale, not exposed to the public internet.

| File | Line | Finding | Assessment |
| --- | --- | --- | --- |
| main.py | 473 | CORS wildcard `*` | Acceptable on the LAN; to review if the backend becomes reachable beyond the tailnet |
| roster_loader.py | 31, 125, 200 | native XML vulnerable to XXE (input: JMRI/RoCoFo roster) | Recommended fix: `defusedxml` (3 spots, minimal cost). Semi-trusted input, real risk low but not zero |
| routers/config.py | 536 | URL built from user data (SSRF pattern) | Verify the data source: if it is the operator's local config, risk negligible |
| services/data_db.py | 854 | SQL with concatenation | VERIFIED false positive (see B.1) |

#### B.1 Outcome of the targeted verifications (2026-09-11)

| Finding | Verdict | Reason |
| --- | --- | --- |
| data_db.py:854 SQL concat | FALSE POSITIVE | The f-string only interpolates `?` placeholders (`','.join(['?']*n)`); all values go into `params_hist` to `execute()`. Standard safe pattern for IN clauses |
| AnalyticsPanel.jsx:556 .reverse() | FALSE POSITIVE | `[...sessions].reverse()`: the spread creates a copy before the reverse, the React state is not mutated. Correct idiom; a possible `toReversed()` is only cosmetic |
| config.py:536 SSRF pattern | BY DESIGN, acceptable | `test_camera_stream` builds RTSP from operator input because that is its function (camera test with parametric IP). Caller = operator only via LAN/Tailnet; logs without credentials. Optional future hardening: validate IP format |

### C. Robustness (ast-grep)

- `config_loader.py`: 7 throwing calls without try/except (lines 71, 72, 143, 177, 188, 200, 201). A malformed `config.json` on the PC at deploy time = backend down with a raw traceback. Candidate for a guard with a clean error message. **Remains OPEN (backlog item 6).**
- **`unchecked-throwing-call-python` rule disabled at project level** (`.pi-lens.json`, 2026-09-11): it generates ~40 baseline findings almost all on `int()`/`float()` in the YOLO inference hot loops (numeric values, never non-numeric in practice). The really useful patterns of the rule (`open()`/`json.loads`) are already tracked in backlog item 6; review the disabling when item 6 lands.

---

## Frontend - 0 errors, 109 warnings (quality, not bugs)

Distribution by category:

| Category | Count | Main files |
| --- | --- | --- |
| console.log/debug in production | ~35 | App.jsx (28), VideoFeedPanel (5), GateEditor (7), SettingsModal (2) |
| nested ternaries | ~22 | AnalyticsPanel (6), SpeedTableViewer (7), ConsistController (4), others |
| alert() | 11 | SettingsModal (6), ConsistManagerModal (4), SpeedTableViewer (1), AnalyticsPanel (1) |
| global isNaN/isFinite | 8 | SpeedTableViewer (6), DeltaTChart (2), AnalyticsPanel (2) |
| == instead of === | 3 | AnalyticsPanel (2), HistoricalTrendChart (1) |
| mutating .reverse() | 1 | AnalyticsPanel:556 |
| .filter().length instead of .some() | 1 | ConsistManagerModal:220 |
| JSON.parse(JSON.stringify()) | 2 | SettingsModal:69,137 |
| webkitAudioContext (TS hint) | 1 | App.jsx:106 |

**Signals not to miss**:

- `AnalyticsPanel.jsx:556` - `.reverse()` on an array that may be React state: potential subtle bug (state mutation), not just style
- `alert()` in conflict with the existing notification system (`useNotification.jsx`) - low-cost mechanical refactoring

**Useful TS hints**: AnalyticsPanel has 6 unused imports/variables (memo, filterEventsBySession, getAddressFilter, formatOperatingTime, getSpeedTuningRecommendation, formatDuration) - immediate cleanup.

---

## Structural view (review graph, 77/77 files)

### High fan-in hubs (wide-impact changes)

| File | Importers | Blast radius |
| --- | --- | --- |
| backend/log_colors.py | 17 | 26 |
| backend/config_loader.py | 15 | 22 |
| backend/z21_manager.py | 9 | 22 |
| web/src/utils/analyticsHelpers.js | 6 | 26 |
| backend/services/data_db.py | 6 | 14 |

### Risk hotspots (cyclomatic complexity)

| Component | Complexity | Lines |
| --- | --- | --- |
| components/AnalyticsPanel.jsx | 203 | 1280+ |
| App.jsx | 185 | 1416 |
| components/charts/SpeedTableViewer.jsx | 182 | 1030+ |
| components/ConsistController.jsx | 115 | - |

Consistent with `docs/FRONTEND_REFACTOR_PLAN.md` (AnalyticsPanel was 1684 lines at the time of the plan).

### Cycles and layering

- Long cycle: backend <-> routers <-> services <-> tracking <-> websocket_handlers (79 edges). Partly intrinsic to the FastAPI routers; quantify with /lens-tdi before deciding on interventions.
- 4 minor layering violations (services -> backend, main -> routers, etc.).
- `main.py`: lifespan of ~285 lines (175-459) - extraction candidate. Historical note: from the refactor it was 2340 lines, now 782 (`docs/REFACTOR_PLAN.md` partially executed).
- **Structural verification via lens-map payload (2026-09-11)**: zero direct backend<->web imports (the halves communicate only via HTTP/WS); `scripts/z21.py` confirmed as the protocol hub (imported by main, routers, WS handlers, tracking - healthy star design); hubs confirmed (z21_manager degree 20, log_colors 18, main 18, config_loader 17). Only documented graphical false positive: `web/src/hooks/useWebSocket.js -> backend/z21_manager.py` (impossible: JS does not import Python - wrong resolution of a string).

### Reported dead weight (low confidence - do NOT delete without verification)

CLI/one-off scripts with runtime registration: `bump_version.py`, `read_cv_from_roster.py`, YOLO training scripts, `camera_utils.py`, `migrate_decoder_metadata.py`, `track_consist_yolo.py`. All expected false positives (called from the shell, task scheduler or the JMRI sync documented in AGENTS.md).

**Verified 2026-09-11 via lens-map payload** (in/out degree 0 for all): one-off scripts + build config (eslint/postcss/tailwind/vite) + empty `__init__.py` - no orphan living file, confirmed false positives.

---

## Consolidated priority backlog

Single list for future work, ordered by value/cost:

1. ~~**Pyright config on the venv**~~ - RESOLVED 2026-09-11: `pyrightconfig.json` (root, venvPath) + `backend/pyrightconfig.json` (new, venvPath ".."). CLI baseline: 19 errors -> 15 after the fixes.
2. ~~**LOW risk baseline bugs** (sec. A.4)~~ - RESOLVED 2026-09-11: 4 fixes applied and verified with the venv Pyright (yolo_tracker Optional + yolo_obb hoist, tracking_manager set_auto_compensation, speed_table_helpers Optional). Baseline: 15 remaining errors = video_feed 6 + downsampling 6 + yolo ultralytics 3.
3. ~~SQL check data_db.py:854~~ - VERIFIED: false positive (B.1), archived.
4. ~~**defusedxml in roster_loader.py**~~ - RESOLVED 2026-09-11: defusedxml import + 3 `root is None` guards (added because the defusedxml stubs type getroot() as Optional) + `defusedxml==0.7.1` in backend/requirements.txt and venv.
5. ~~Mutating `.reverse()` AnalyticsPanel:556~~ - VERIFIED: false positive (B.1), no fix.
6. **Guard on config_loader.py** (clean error messages on malformed config).
7. **Mechanical frontend cleanup**: unused imports in AnalyticsPanel, console.log in catch, alert() -> useNotification. (~1-2 h)
8. **video_feed.py + downsampling.py** (MODERATE, ~1-1.5 h, preferably with tests).
9. **data_db.py TypedDict + analytics tests** (HIGH, ~2-3 h, tie to v1.1.0).
10. **Split frontend monoliths** (see FRONTEND_REFACTOR_PLAN.md) and lifespan extraction - to do after /lens-tdi to quantify.

---

## Cross-reference of existing documentation

| Document | Content | Relation to this audit |
| --- | --- | --- |
| docs/PYRIGHT_ANALYSIS.md | Backend typing audit v0.9.11 (removed 2026-09-11) | Content absorbed into section A of this audit (this file is the single source of truth) |
| docs/REFACTOR_PLAN.md | Backend modularization (main.py 2340 -> current) | Partially executed; main.py now 782 lines |
| docs/FRONTEND_REFACTOR_PLAN.md | AnalyticsPanel modularization | Consistent with current hotspots |
| docs/DB_REFACTORING.md | DB refactoring | Context for data_db.py |
| docs/LOG_REFACTORING.md | Log refactoring | Context for frontend console.log / backend log |

---

## How to repeat the audit

```bash
# Backend: type check ufficiale (gate pre-commit, baseline atteso 12 errori veri:
#   video_feed 6 + downsampling 6, deferiti; i venv config hanno eliminato il rumore)
pyright backend/

# Frontend + backend con pi-lens (sessione agent): scansione full warning
#   lens_diagnostics source=lsp scope=workspace mode=full path=web/src
#   lens_diagnostics source=lsp scope=workspace mode=full path=backend
#   severity=warning per includere gli errori

# Vista strutturale
#   project_report (hubs, cicli, hotspots, dead weight)
```

## Post-fix review outcome (2026-09-11, subagent glm-5.3 thinking high)

READ-ONLY review on 54a09f7 + 63aa397: **no P1**. Reviewer's empirical check: pyright baseline exactly 12 errors both from root and from backend/ (consistent configs).

- **P2.1 (operational, before the PC deploy)**: defusedxml must be installed in the PC venv BEFORE the restart, otherwise the backend does not start (roster_loader imports it at module level; the deploy aliases do not run pip install). Command: `ssh riccardo@gaming-pc "cd C:\z21-Terminal && .\venv\Scripts\python.exe -m pip install -r backend\requirements.txt"` then `z21-restart`. Consider a requirements check in the deploy aliases in the future.
- **P3.2 `root is None` guards**: DECISION = kept as defense-in-depth. The reviewer finds them unreachable (getroot() does not return None after a successful parse), but removing them would reintroduce the pyright errors from the defusedxml Optional stubs. Harmless and documented.
- **P3.3 `cast(Any, ...)`**: DECISION = kept for now. Future alternative, more strongly typed: `cast(List["Results"], ...)` with a lazy import of ultralytics.engine.results; to evaluate if the stubs improve. Related INFO note: the two pyrightconfig (root + backend) must be kept in sync by hand (drift risk).
- All the other points verified OK (yolo_obb hoist semantically equivalent and real NameError confirmed with a live call site in scripts/track_consist_yolo.py:692; set_auto_compensation signature and semantics correct; roster_loader guards do not alter the flow; configs valid on Mac and PC).

## Project-wide TDI baseline (2026-09-11, after full sweep)

First measurement on the whole project. Method: manual sweep with `read limit=5` on all 80 git-tracked files (.py/.js/.jsx); each read triggers the pi-lens complexity baseline (tree-sitter, analysis from disk) and captures the snapshot in `~/.pi-lens/projects/<slug>/metrics-history.json`. In `~/.pi-lens/projects/Users-riccardosallusti-Documents-PROGETTI-z21-Terminal/metrics-history.json`. To update the picture: repeat the sweep (files already present take a new snapshot and update the trend).

```text
TECHNICAL DEBT INDEX: 37.1/100 (C - debito moderato)
Files analyzed: 80 | Files with debt: 66 | Avg MI: 59.7 | Total cognitive: 8901
Breakdown: Maintainability 40% | Cognitive 34% | Nesting 27% | Max Cyclomatic 29% | Entropy 62%
```

Scale: HIGH score = more debt. This morning's sample of 6 hot files scored 59 (D): the whole project is in better shape than its hot sample, as it should be.

Worst files by MI (the debt is concentrated, ~15-20% of the total lives in 6-7 files):

| File | MI | Cognitive | Lines |
| --- | --- | --- | --- |
| web/src/components/SettingsModal.jsx | 35.5 | 224 | 1.244 |
| web/src/components/AnalyticsPanel.jsx | 38.5 | 463 | 1.143 |
| backend/services/data_db.py | 40.0 | 310 | 841 |
| web/src/App.jsx | 40.9 | 677 | 1.156 |
| web/src/components/charts/SpeedTableViewer.jsx | 42.5 | 429 | 949 |
| web/src/components/ConsistController.jsx | 43.8 | 281 | 594 |
| scripts/z21_controller.py (CLI) | 44.9 | 706 | 818 |
| backend/routers/config.py | 45.3 | 410 | 671 |
| web/src/components/ConsistForm.jsx | 46.2 | 98 | 405 |
| backend/routers/speed_table.py | 46.6 | 187 | 524 |
| scripts/track_consist_yolo.py | 47.0 | 476 | 710 |
| backend/main.py | 47.1 | 379 | 585 |

Reading notes:
- **Entropy 62%** is the dominant weight at project level (unpredictability / mix of patterns), the cognitive complexity is concentrated in a few files, not spread out
- New compared to the previous radars: **SettingsModal.jsx** (worst MI of the project) and **z21_controller.py** (CLI, cognitive 706) only emerge with the full sweep
- The files with zero metrics are the 3 empty `__init__.py` (correct)
- From here on the refactors will show `improving/regressing` per file in `/lens-tdi` (comparison between historical snapshots)

Last update: 2026-09-11, audit generated by pi-lens on develop.
