Historical, kept as a record. Not current.

# Changelog Archive (2025-12-16 → 2026-01-27)

Archived changelog entries and failed experiments documentation.

For recent changes, see docs/CHANGELOG.md.

---

## Changelog 2026-01-20 to 2026-01-23

### 2026-01-23 - Click-to-Delete False Positive Events (5 hours, 4 commits)
- ✅ **Backend endpoint**: DELETE /api/analytics/events/{event_id} (validates delta_t only)
- ✅ **Event ID tracking**: get_delta_t_events() now includes 'id' field for each event
- ✅ **Clickable points**: CustomActiveDot component (r=6, white stroke, pointer cursor on hover)
- ✅ **Confirmation modal**: Shows Δt, timestamp, status, speed before deletion
- ✅ **Auto-reload**: Chart refreshes after successful deletion
- ✅ **Tooltip hint**: "Click point to delete" in CustomTooltip
- ✅ **Side effects**: Session invalidated if last delta_t removed, recommendations recalculated
- ✅ **Current view only**: Deletion available only in Current mode (not Overview)
- ⚠️ **CRITICAL Recharts lesson**: Use `activeDot` prop (NOT `dot`) for clickable chart points
- 🐛 **3 bugfixes**: Missing id in chartData, render function syntax, activeDot discovery
- ✅ **Production tested**: Event 4830 deleted successfully, logs confirmed
- 📄 Backend: analytics.py (+88 lines), data_db.py (SELECT id added)
- 📄 Frontend: DeltaTChart.jsx (+139 lines), AnalyticsPanel.jsx (onDataReload prop)
- 📄 Commits: 8f72367, 29f7bb5, 4b91e86, ecb3200

### 2026-01-23 - Pyright Type Checker Integration (4 phases, 59→26 errors, -56%)
- ✅ **Pyright installed**: Static type checker via brew (`brew install pyright`, auto-updates)
- ✅ **Claude Code plugin**: python-lsp enabled, real-time type analysis during development
- ✅ **Phase 1 - Import Resolution** (59→49): Created pyrightconfig.json, resolved imports
- ✅ **Phase 2 - Z21Manager Guard Checks** (49→40): Added z21 checks in virtual_mode, toggle_test_mode
- ✅ **Phase 3 - WebSocket Validation** (40→29): Fixed all ws_control.py + ws_tracking.py handlers
- ✅ **Phase 4 - Single-File Fixes** (29→26): Fixed broadcast.py, speed_table.py, tracking_daemon.py
- 📄 **Files modified** (13): pyrightconfig.json (new), z21_manager.py, ws_control.py, ws_tracking.py, broadcast.py, speed_table.py, tracking_daemon.py
- ⚠️ **Remaining errors** (26, deferred): data_db.py (9), video_feed.py (6), downsampling.py (6), others (5)

### 2026-01-23 - Auto-Sync Functions + Unified Rounding
- ✅ **Auto-sync on WebSocket connect**: Functions synced from Z21 every time UI connects
- ✅ **Edge case resolved**: Z21 offline during startup → functions stay false → refresh UI = auto-fix
- ✅ **Unified rounding strategy**: Created `math_utils.js_round()` - "round half up" matches JavaScript
- ✅ **Backend consistency**: Replaced ALL 20 `round()` calls with `js_round()`
- ✅ **Fixes**: CV smoothing false positives (170.5 now rounds to 171 everywhere)
- ✅ **Speed Analysis panel**: Now always visible with smart defaults
- ✅ **CV change logging**: Detailed logs show exact CVs changed (e.g. `CV68(45->50)`)
- ✅ **Log colors**: `[SPEED-TABLE]` now light blue, `[CV]` logs consolidated
- 📄 Backend: math_utils.py, z21_manager.py, log_colors.py
- 📄 Frontend: SpeedTableViewer.jsx

### 2026-01-22 - Analytics Chart UX (X-Axis Tick Density + Enhanced Tooltip)
- ✅ **X-Axis tick density**: Increased from 5% (20 ticks) to 1% (100 ticks)
- ✅ **Enhanced tooltip**: Added exact timestamp (date + time) to every event
- 📄 Frontend: DeltaTChart.jsx - forcedTicks calculation, CustomTooltip with timestamp

### 2026-01-22 - Speed Table ESU Decoder Fixes & UX
- ✅ **Blocked CVs separation**: ESU CV67/CV94 (read-only) separate from failed_cvs
- ✅ **Green border accuracy**: Timestamp update only for CVs with changed values
- ✅ **Database migration**: Populated vstart/vhigh/decoder_type for all locomotives
- ✅ **ESU step 1/28 non-editable**: Grey bars, not clickable
- ✅ **Green border position**: Changed from left to top for better visibility
- 📄 Docs: SPEED_TABLE_VIEWER.md - "2026-01-22 Updates" section

### 2026-01-22 - UI/UX Improvements + Bug Fixes
- ✅ **Green border (2px)**: Persistent visual indicator for CVs modified via web UI
- ✅ **Undo removes border**: Sets `cv_last_modified = 0` when restoring
- ✅ **Password toggle**: Eye icon in Camera settings
- ✅ **Debug badge renamed**: "Meets threshold" → "Sufficient data"
- ✅ **Trailing newline fix**: Config.json save now POSIX-compliant
- ✅ **Config preservation**: analytics.notes no longer overwritten
- ✅ **Analytics chart date display**: Force ticks where day changes

### 2026-01-21 - Per-CV Timestamp Filtering + Settings UI Fix
- ✅ **cv_modification_timestamps table**: Per-CV tracking (196 rows: 7 locos × 28 steps)
- ✅ **Settings UI bug**: Fixed Consist Manager recommendation_threshold (C10: 5 not 10)

### 2026-01-21 - Session Idle Timeout + Model Fallback
- ✅ **Session idle timeout**: Auto-close after N min (default 30, config: session_idle_timeout_minutes)
- ✅ **Model fallback**: .engine → .onnx → .pt with graceful error handling
- ✅ **Auto_compensation auto-disable**: When no YOLO model found

### 2026-01-20 - Speed Table Features (3 Major Updates)
- ✅ **Weighted Recommendations**: 2-stage algorithm, per-consist thresholds (C10: 5, C11: 10)
- ✅ **CV3/CV4 Editor**: Acceleration/Deceleration inline editor (Settings → Locomotives)
- ✅ **ESU mfx Support**: Vstart/Vhigh (CV2/CV5) editor, step 1/28 read-only

---

## Failed Experiments

### 2026-01-21 - ❌ **WebSocket Badge 3-State Indicator** (REVERTED)

**Attempt**: Add amber state to WebSocket badge (red/amber/green) to detect tracking idle
- Red: WebSocket disconnected
- Amber: Connected but tracking idle (session_id = null)
- Green: Connected and tracking active

**Implementation**:
- Frontend: Poll `/api/analytics/current` every 10s to get session_id
- Badge color based on `isConnected` + `currentSessionId` state
- Click amber badge → `window.location.reload()`

**Problems**:
1. **Burst of duplicate API calls** when switching browser spaces/visibility
   - Multiple interval instances active simultaneously
   - useEffect dependency on `API_URL` caused re-execution
2. **New FFmpeg warnings** (`global cap_ffmpeg`) not seen before
3. **Complexity without clear benefit** over manual refresh

**Revert**: Commit 38c75c4

**Lesson**: Polling approaches with visibility changes cause race conditions. Keep it simple: badge red/green + manual refresh when N/A.

---

## Changelog 2026-01-14 to 2026-01-19

**v1.0.0** (2026-01-17) - JMRI Independence Achieved:
- ✅ Speed tables CV67-94 migrated to database (`locomotive_speed_table` table)
- ✅ Function labels F0-F28 moved to config.json (editable via Settings UI)
- ✅ Locomotive metadata unified in config.json (name, decoder, color, notes)
- ✅ Complete consist CRUD via web UI (Consist Manager)
- ✅ JMRI now optional (only for initial setup)

**2026-01-20** - Database Schema Documentation:
- ✅ Complete DATABASE_SCHEMA.md reference (tables, queries, event types)
- ✅ Camera config cleanup (camera_config.json → config.local.json)
- ✅ Database outlier cleanup (removed 3 false positive Δt events)

**2026-01-19** - Analytics Configuration:
- ✅ Configurable `max_chart_events` (100-2000, default 500)
- ✅ Settings UI: Analytics tab for performance tuning
- ✅ Config reorganization (sections reordered to match UI flow)
- ✅ Locomotives sorted by ID (1,2,4,5,6,7,8)

**2026-01-18** - Timing Thresholds Refactoring:
- ✅ Renamed `normal` → `warning` (1.0s), `warning` → `critical` (1.5s)
- ✅ Consistent 3-level system: SYNCED (<1.0s), WARNING (≥1.0s), CRITICAL (≥1.5s)

**2026-01-14** - Analytics Dashboard:
- ✅ Session tracking with lifecycle management
- ✅ Δt trends chart (Current vs Overview views)
- ✅ YOLO performance monitoring (FPS + confidence)
- ✅ Locomotive operating time tracking

---

## Changelog 2026-01-16 to 2026-01-18

### 2026-01-18 - ⚙️ **Settings UI Complete + Consist Manager Enhancements**

**Status**: ✅ **COMPLETE** - Unified settings management + gate assignment feature

**Major Features**:

**1. Settings UI - Complete Implementation** (Phases 1-3):

**Phase 1 - Backend Migration**:
- Created `scripts/utils/migrate_config_unified.py` (one-time migration script)
- Extracted Z21 settings from hardcoded values → `config.z21` section
- Merged camera_config.json → `config.camera` section
- Credentials split: `config.json` (versionated) + `config.local.json` (gitignored, auto-merged)
- Updated backend loaders: `main.py`, `z21_manager.py`, `video_feed.py`, `rtsp_handler.py`

**Phase 2 - Backend API Endpoints**:
- `POST /api/settings/update` - Rewritten for unified config structure
- `POST /api/settings/yolo-preset/load` - Load tracking_OBB/tracking_standard profiles
- `POST /api/settings/z21/test` - Test Z21 connection (host/port validation)
- `POST /api/settings/camera/test` - Test RTSP stream (IP/port/credentials validation)
- Restart detection matrix: backend/video_feed/tracker/none (hot reload)

**Phase 3 - Frontend 7 Tabs**:
- System: debug.enabled toggle
- Z21 Network: host, port + test button
- Camera: IP, port, stream, username, password + test button
- Video Feed: FPS slider (hot reload, no restart)
- YOLO Model: confidence, IoU, OBB toggle + preset buttons (OBB/Standard)
- Tracking: active/idle FPS, timing thresholds (normal/warning/max_delta_t)
- Locomotives: read-only display (name, decoder, functions count)

**Config Structure** (post-migration):
```json
{
  "z21": {"host": "192.168.1.111", "port": 21105},
  "camera": {"ip": "...", "port": 554, "stream": "stream2", "username": "", "password": ""},
  "video": {"fps": 30},
  "tracking": {"fps": {...}, "timing_thresholds": {...}, "yolo_*": ...}
}
```

**2. Consist Manager - Gate Assignment Feature**:

**Frontend** (`ConsistForm.jsx`):
- Added `gate_assignment` to formData state
- Created `handleGateAssignmentChange()` handler for dropdown logic
- New UI section: "Gate Tracking Mode (Advanced)" with two dropdowns:
  - Reference loco monitored by: [All gates / Gate 3 / Gate 4 / ...]
  - Adjust loco monitored by: [All gates / Gate 3 / Gate 4 / ...]
- Mode indicator: automatic detection (symmetric green / asymmetric amber)
- Logic: both="All gates" → `gate_assignment: null`, specific gates → `{reference: X, adjust: Y}`

**Backend** (`routers/config.py`, `services/broadcast.py`):
- `POST /api/consists`: Read `gate_assignment` from request
- `PUT /api/consists/{address}`: Update `gate_assignment`
- `build_consist_response()`: Include `gate_assignment` in consist data

**Examples**:
- Consist 10 (figure-8): `{"reference": 3, "adjust": 4}` = asymmetric, directional
- Consist 11 (oval): `null` = symmetric, bidirectional

**3. Bug Fixes**:
- Locomotive decoder field: Changed from `decoder_model` to `decoder` (correct field name)
- Settings modal width: `max-w-4xl` → `max-w-6xl` (match Analytics panel, remove scrollbar)
- Gate assignment not loaded: Added `gate_assignment` to `ConsistManagerModal` handleEdit
- Gate assignment not saved: Added `gate_assignment` to `ConsistForm` onSubmit payload
- Emoticons removal: Replaced emoji in `config.json` notes with ASCII text (encoding compliance)

**Commits** (30 total today):

**Database Refactoring** (Phase 0-2):
- `22b24c8` - refactor: centralize DB access - analytics_db → data_db (Phase 0)
- `d404c50` - refactor: rename database file analytics.db → data.db (Phase 1)
- `0923003` - refactor: rename cv_profile_mode → test_mode (systematic rename)
- `710a5c1` - feat(db): migrate operational state to database (Phase 2)
- `24a40e3` - fix: replace all Unicode emojis with ASCII in migration script
- `46156d8` - fix: add missing DataDB import in main.py
- `e8ea15a` - fix: migration script Unicode error on Windows
- `7d71995` - fix: update all remaining analytics.db → data.db references
- `473b864` - feat: add merge script for analytics.db → data.db
- `dd0eb91` - fix: correct merge script schema (event_type + data JSON)
- `735787c` - docs: update DB_REFACTORING.md with Phase 0-2 completion log

**Speed Correlation Chart Fixes**:
- `4ba4169` - fix: restore speed percentage labels on X-axis
- `285dd31` - fix: move CustomTick outside component and pass as reference
- `734c075` - fix: remove overlapping 'DCC Speed' label from X-axis

**Settings UI** (Phase 1-3):
- `0620ef7` - docs: add comprehensive Settings UI design document
- `19402d2` - refactor: remove Reload Roster button, add Settings button
- `e4395dc` - feat: add Settings modal component (Phase 3 - Part 1)
- `e131a9f` - feat: add config API endpoints (Phase 3 - Part 2)
- `2c4b022` - feat: Phase 1 - Backend migration to unified config structure
- `2c74aae` - feat: Phase 2 - Backend API expansion
- `0c880d2` - feat: Phase 3 - Frontend Settings UI (7 tabs)
- `1d64ed7` - fix: use correct decoder field name (decoder not decoder_model)
- `9afd825` - fix: increase Settings modal width to max-w-6xl

**Consist Manager - Gate Assignment**:
- `1acd7a6` - feat: gate_assignment UI implementation
- `734d0b1` - fix: load gate_assignment from config (broadcast.py)
- `8fc154a` - fix: pass gate_assignment to edit form
- `a61ad55` - fix: pass gate_assignment on submit

**Cleanup**:
- `0392b58` - refactor: remove emoticons from config.json notes

**Documentation**:
- `bfa1957` - docs: document timing_thresholds refactoring plan
- `f9f0764` - docs: complete changelog for 2026-01-18

**Files Modified** (15 total):
- **Migration**: `migrate_config_unified.py` (NEW)
- **Backend**: `main.py`, `z21_manager.py`, `video_feed.py`, `rtsp_handler.py`, `routers/config.py`, `services/broadcast.py` (6)
- **Frontend**: `SettingsModal.jsx`, `ConsistForm.jsx`, `ConsistManagerModal.jsx` (3)
- **Config**: `config.json`, `config.local.json` (2)

**Testing**: ✅ Complete deployment and functional testing on PC production environment

**User Feedback**: "awesome, looks like everything works" (Settings UI save), gate_assignment load/save verified working

---

### 2026-01-17 - 🎉 **JMRI INDEPENDENCE ACHIEVED** (v1.0.0)

**Status**: ✅ **MILESTONE COMPLETE** - z21-Terminal is now fully autonomous for daily operations

**Implementation**: 17+ commits spanning function labels migration, broadcast fixes, and config-based locomotive loading

**Achievement**: **JMRI now optional** - only needed for import script when adding new locomotives to the roster

**Liberation Day**: Complete self-sufficiency for daily railway operations without external dependencies

**What Changed**:

1. **Function Labels F0-F28** → `config.json` (was: JMRI roster XML only):
   ```json
   {
     "locomotives": {
       "1": {
         "functions": [
           {"number": 0, "label": "light", "lockable": true},
           {"number": 1, "label": "sound", "lockable": true},
           ...
         ]
       }
     }
   }
   ```
   - New script: `import_functions_from_jmri.py` (one-time migration)
   - Backend reads config first, JMRI roster fallback
   - Web dashboard displays function labels from config

2. **Locomotive Roster** → `config.json` (was: JMRI roster XML required):
   - `load_all_locomotives_from_config()` in roster_loader.py
   - Backend loads all 7 locomotives from config (address, name, decoder, color, cv_profiles, functions)
   - Dropdown list shows consists + individual locomotives ✅
   - **Tested**: Renamed `roster/` → `roster.backup/` on PC → backend still works! 🎉

3. **Speed Tables CV67-94** → `analytics.db` (was: JMRI roster XML):
   - Editable via web UI (Speed Table Viewer)
   - Undo/Re-import functionality
   - See detailed changelog sections below for implementation

4. **CV19 Consist Management** → Automatic (was: JMRI required):
   - Virtual Mode / DCC Mode toggle in web UI
   - Operations mode CV write (no programming track needed)
   - State persisted in config.json

5. **Consist CRUD** → Web UI (was: JMRI required):
   - Create, edit, delete consists via web dashboard
   - Consist configuration in config.json

**The Ultimate Test** 🎯:

```bash
# PC Windows - Rename JMRI roster directory
Rename-Item 'roster' -NewName 'roster.backup'

# Restart backend
z21-restart

# Result:
[INIT] Loading all locomotives from config.json...
[INIT] Loaded 7 locomotives
[INIT] Initialized locomotive 1 (in consist 10)
[INIT] Initialized locomotive 2
[INIT] Initialized locomotive 4
[INIT] Initialized locomotive 5 (in consist 10)
[INIT] Initialized locomotive 6
[INIT] Initialized locomotive 7 (in consist 11)
[INIT] Initialized locomotive 8 (in consist 11)
```

✅ **Backend runs perfectly without JMRI roster!**
✅ **Web dashboard shows all 9 entries** (2 consists + 7 locomotives)
✅ **Function clicks work** (no more `[WARN] Address X not found`)
✅ **JMRI now optional** - only needed for import scripts when adding new locomotives

**Key Commits**:
- `f64da28` - Function labels migration to config.json
- `5192495` - Fix broadcast.py typo (_locomotive_dict → _locomotive_data)
- `5d77537` - Load locomotives from config.json (JMRI fallback)
- Plus all Speed Table DB Migration commits (see detailed section below)

**Import Scripts**:
- `scripts/utils/import_speed_tables_from_jmri.py` - Speed tables + config refactoring
- `scripts/utils/import_functions_from_jmri.py` - Function labels F0-F28 migration

**Documentation Updated**:
- ✅ `docs/LOCOMOTIVE_SYNC_MAC_PC.md` (Mac/PC workflow for adding new locos)
- ✅ `docs/JMRI_INTEGRATION.md` (updated independence status)
- ✅ `docs/Z21_PROTOCOL.md`, `docs/CONSIST_ROSTER.md` (comprehensive specs)

**User Quote**: "This is the real 1.0.0 release" 🎉

**For detailed implementation notes** (Speed Table DB Migration, Interactive Editing, etc.), see sections below.

---

**Detailed Implementation Sections** (Speed Table Feature Development):

**Backend Implementation**:

1. **`backend/services/config_helpers.py`** (NEW - 127 lines):
   - Backward compatible loaders for gradual migration
   - `get_locomotive_color(address)` - unified format with fallback
   - `get_locomotive_cv_profile(address, mode)` - cv3/cv4 retrieval
   - `get_locomotive_name(address)` - name from config
   - `get_all_locomotives()` - complete roster with fallback

2. **`backend/services/speed_table_helpers.py`** (MODIFIED - added 160 lines):
   - `read_cv_speed_table_from_db(loco_address)` - DB read (source of truth)
   - `update_cv_speed_table_in_db(loco_address, cv_values, source)` - DB write with undo snapshot
   - `undo_cv_speed_table(loco_address)` - Swap current ↔ previous values
   - All functions use `data/analytics.db` (PC production only)

3. **`backend/routers/speed_table.py`** (MODIFIED - added 164 lines):
   - **Modified GET** `/api/speed-table/{consist_id}` - Read DB first, JMRI fallback
   - **Modified POST** `/api/speed-table/write/{consist_id}` - Write POM + update DB
   - **NEW POST** `/api/speed-table/undo/{consist_id}` - Restore previous + write to decoder
   - **NEW POST** `/api/speed-table/reimport/{consist_id}` - Force sync from JMRI roster

4. **`backend/z21_manager.py`** + **`backend/video_feed.py`** (MODIFIED):
   - Updated to use `config_helpers` for locomotive data
   - Backward compatible with old config format

**Import Script**:

**`scripts/utils/import_speed_tables_from_jmri.py`** (NEW - 330 lines):
- Standalone script (no backend needed, works without GPU)
- Workflow:
  1. Load JMRI roster (reuses existing `Locomotive` class)
  2. Backup config.json (timestamped)
  3. Refactor config.json (merge scattered data → unified `locomotives`)
  4. Populate database (CV67-94 for all roster)
- Tested standalone on Mac (with DB copied from PC)
- Result: 7 locomotives imported successfully

**Frontend Implementation**:

**`web/src/components/charts/SpeedTableViewer.jsx`** (MAJOR CHANGES):

1. **Component-Level fetchSpeedTableData** (fixed scope bug):
   ```jsx
   const fetchSpeedTableData = async () => {
     // Moved from useEffect to component level
     // Now accessible from writeToDecoder, handleUndo, handleReimport
   };
   ```

2. **Undo Handler**:
   ```jsx
   const handleUndo = async () => {
     // POST /api/speed-table/undo/{consistId}
     // Restores previous_values from DB
     // Writes CVs to decoder via POM
     // Reloads UI (removes asterisks)
   };
   ```

3. **Re-import Handler**:
   ```jsx
   const handleReimport = async () => {
     // POST /api/speed-table/reimport/{consistId}
     // Reads CV67-94 from JMRI roster
     // Updates DB with JMRI values
     // Reloads UI (syncs with JMRI)
   };
   ```

4. **UI Redesign** (after user feedback):
   - **Primary buttons** (left-aligned, prominent): Write, Export CSV
   - **Secondary buttons** (right-aligned, icon-only, semitransparent):
     - Undo: `fa-undo` icon, amber color, tooltip "Undo last change"
     - Re-import: `fa-sync` icon, slate color, tooltip "Re-import from JMRI"
   - Visual hierarchy clear: write/export = main actions, undo/reimport = utilities

5. **UI Refresh After Operations**:
   - Write → `fetchSpeedTableData()` (removes asterisks, syncs CV values)
   - Undo → `fetchSpeedTableData()` (shows restored values)
   - Re-import → `fetchSpeedTableData()` (shows JMRI synced values)

**Critical Bugs Fixed During Testing**:

1. **Gate Crossings Count Bug** (`backend/routers/analytics.py`):
   - **Problem**: Overview tab showed 500 events (downsampled) instead of real count (2000+)
   - **Fix**: Save `original_delta_t_count` before downsampling, return as `total_delta_t_events`
   - **Frontend**: Use `cumulativeData.total_delta_t_events` for accurate stats card

2. **Button Design Rejected** (`web/src/components/charts/SpeedTableViewer.jsx`):
   - **User Feedback**: "the two new buttons are crap. Icon only, better if made smaller"
   - **Fix**: Changed to icon-only, smaller (`px-2 py-2`), right-aligned with `ml-auto`

3. **UI Not Refreshing After Write/Undo**:
   - **Problem**: CV values updated in DB but asterisks remained in UI
   - **Fix**: Added `await fetchSpeedTableData()` after successful operations

4. **fetchSpeedTableData Scope Error**:
   - **Problem**: Function defined inside `useEffect`, not accessible from handlers
   - **Error**: `Can't find variable: fetchSpeedTableData`
   - **Fix**: Moved function definition to component level (after state declarations)

5. **Import Script Attribute Error**:
   - **Problem**: `AttributeError: 'Locomotive' object has no attribute 'decoder'`
   - **Fix**: Changed `loco.decoder` → `loco.decoder_model` (correct attribute name)

**Testing Results**:

**Mac (Development)**:
- ✅ Import script executed successfully (standalone, no backend)
- ✅ 7 locomotives imported to config.json + DB
- ✅ Config.json refactored (unified locomotives section)
- ✅ DB populated with CV67-94 values from JMRI roster
- ✅ Syntax check: All backend files compiled without errors

**PC (Production)**:
- ✅ Full deployment via `z21-deploy-dev` (frontend build + backend restart)
- ✅ Speed Table GET: DB values displayed correctly
- ✅ CV Write: 28 CVs written + DB updated (asterisks removed after reload)
- ✅ Undo: Previous values restored to decoder + DB swapped
- ✅ Re-import: JMRI roster synced to DB (manual override)
- ✅ Gate Crossings: Accurate count displayed (not downsampled)
- ✅ Button layout: Primary prominent, secondary icon-only

**Deployment Strategy**:

1. **DB Location**: `backend/data/analytics.db` (PC only, not Mac)
2. **Config Migration**: Backward compatible loaders (old format fallback)
3. **Testing Workflow**:
   - Copy DB from PC to Mac (temporary for import script test)
   - Run import script on Mac (no GPU needed)
   - Copy modified DB back to PC
   - Deploy to PC production (full backend + frontend)

**Backward Compatibility**:

- Old config format (`locomotive_colors`, `cv_profiles`) still supported
- `config_helpers.py` checks new format first, falls back to old
- Gradual migration: can run with mixed old/new config
- No breaking changes for existing code

**Key Benefits Achieved**:

1. ✅ **JMRI Independence**: Speed table operations work without JMRI running
2. ✅ **Instant Visibility**: CV changes reflected immediately (no JMRI export/import)
3. ✅ **Undo Support**: 1-click restore of previous CV values
4. ✅ **Centralized Metadata**: All locomotive data in unified config section
5. ✅ **Audit Trail**: Source tracking + timestamps for all DB changes
6. ✅ **Manual Override**: Re-import button syncs from JMRI when needed
7. ✅ **Zero Breaking Changes**: Backward compatible with existing code

**Documentation**:

- ✅ **Design Doc**: `docs/SPEED_TABLE_DB_MIGRATION.md` (634 lines)
  - Complete architecture, schema, workflow, testing plan
- ✅ **Usage Instructions**: Import script, undo, re-import workflows

**Commits** (14 total):
- `08353ce` - Speed table DB migration implementation (core feature)
- `6b8116a` - Show non-validated sessions with badge (UI improvement)
- `7b89eab` - Remove session_validated blocking (frontend fix)
- `9729422` - Fix cumulative scaling bug (critical backend fix)
- `fc7b313` - Change adjustment ±2 to ±1 (conservative iterative)
- `7e3f6a0` - Summary cards redesign (removed Problematic, added Fixed)
- `880ab5a` - Step prominence in speed recommendations (UI tweak)
- `0dd9b98` - Revert horizontal format (user preference)
- `3602259` - Auto-select consist (UX improvement)
- `37a8966` - Fix auto-select logic (use reportsData)
- `77c5822` - Debug console logging (temporary)
- `0190c1a` - Use ONLY last session for auto-select (critical fix)
- `5118e21` - Remove debug console.log (cleanup)
- `[final]` - UI refresh + function scope fix (production ready)

**Files Modified** (11 total):
- `backend/services/config_helpers.py` (NEW)
- `backend/services/speed_table_helpers.py` (MODIFIED)
- `backend/routers/speed_table.py` (MODIFIED)
- `backend/routers/analytics.py` (MODIFIED - Gate Crossings fix)
- `backend/z21_manager.py` (MODIFIED - use config_helpers)
- `backend/video_feed.py` (MODIFIED - use config_helpers)
- `web/src/components/charts/SpeedTableViewer.jsx` (MAJOR CHANGES)
- `web/src/components/AnalyticsPanel.jsx` (MODIFIED - accurate count)
- `scripts/utils/import_speed_tables_from_jmri.py` (NEW)
- `config.json` (TRANSFORMED - unified structure)
- `docs/SPEED_TABLE_DB_MIGRATION.md` (NEW - design doc)

**User Feedback**: "awesome, looks like everything works" 🎯

**Versioning**: Tagged as **v1.0.0** (JMRI independence milestone achieved)

---

### 2026-01-17 - 🎯 **Speed Table Viewer Phase 2: Direct CV Write** (v1.0.0 FINAL)

**Status**: ✅ **PRODUCTION READY** - Complete interactive CV editor with direct decoder programming

**Objective**: Transform read-only Speed Table Viewer into full interactive editor with direct CV write via POM.

**Major Features**:
- Centralized CV write delay (z21.py refactoring - DRY principle)
- Direct CV write endpoint `POST /api/speed-table/write/{consist_id}` - 28 CVs in ~2.8s
- Dual-button workflow: "Apply & Write to Decoder" vs "Export CSV Only"
- Visual feedback: blue border + asterisk on modified CVs
- Button disable logic when no modifications present
- onBlur fix: prevent unwanted interpolation on click without change
- ESC key priority for emergency stop (safety first)
- CSV export backup suffix clarifies original vs modified
- Analytics downsampling bug fixed (parameter name mismatch)

**Production Testing**: ✅ All 28 CVs written successfully in ~2.8s, verified via Hornby Bluetooth app

**User Feedback**: "perfect, values written correctly!" ✅

---

### 2026-01-16 - 📊 **SPEED TABLE VIEWER: Phase 1 Complete** (Read-Only CV Analysis)

**Status**: ✅ **PRODUCTION READY** - Visual JMRI-style speed table with CV recommendations

**Features**:
- 28 vertical bars displaying CV67-94 values from JMRI roster XML
- Color-coded highlighting (gray/amber/red) based on CRITICAL event counts
- Speed percentage labels (10%-100%) aligned to JMRI steps
- CV adjustment recommendations with direction based on mean Δt sign
- CSV export for manual JMRI DecoderPro import
- Real-time session tracking + running session highlight

**Algorithm**: `step = floor(dcc_speed / 4.5) + 1` | Direction: `delta_t < 0` → decrease CV, `delta_t > 0` → increase CV

**User Feedback**: "Awesome, a fantastic job" 🎯

**Documentation**: `docs/SPEED_TABLE_VIEWER.md` (complete technical spec)

---


---


### 2026-01-12 - 🔌 **Z21 OFFLINE HANDLING FIX**

#### Problem
- When Z21 went offline (startup or runtime disconnect), UI showed track power ON
- Dangerous state desync: Emergency stop button disabled, power badge green
- Backend had correct state but initial_state broadcast sent stale power state

#### Solution: Dual Fix (Frontend + Backend)

**Fix 1: Frontend Immediate Fallback** (`0d12c64` - 2026-01-11 23:46)
- **Location**: `web/src/App.jsx`
- **Trigger**: Runtime Z21 disconnect (health check detects offline)
- **Action**: WebSocket `z21_status` listener forces `trackPower = false` immediately
- **Result**: Instant visual feedback (power badge OFF, emergency stop button disabled, power OFF sound)

**Fix 2: Backend Startup State** (`d7e960d` - 2026-01-12 00:09)
- **Location**: `backend/main.py`
- **Trigger**: App startup with Z21 unreachable
- **Action**:
  - Force `last_track_power_state = False` when Z21 connection fails
  - Force `consist_state[address]['power'] = False` for all consists
  - Update log: `"Z21 connection: OFFLINE (track power: OFF)"`
- **Result**: initial_state broadcast correct → page reload shows OFF state

#### Result
- ✅ UI always synchronized with Z21 connection state
- ✅ Safe behavior: track power OFF when Z21 unreachable
- ✅ Works both at startup and runtime disconnect
- **Commits**: `0d12c64`, `d7e960d`

---

### 2026-01-12 - ⚙️ **CONFIGURABLE IDLE TIMEOUT & ANALYTICS PLANNING**

#### Configurable Idle Timeout (`e563f1c`)

**Problem**: `IDLE_COOLDOWN_SECONDS` was hardcoded and used but never defined in tracking_daemon.py

**Solution**: Made idle timeout configurable via `config.json`
- **Config parameter**: `tracking.idle_timeout_seconds` (default: 10)
- **Shared usage**:
  - YOLO tracking: Switch to idle mode (1 FPS) after timeout
  - Analytics: Session end detection (no gate crossings after timeout)
- **Files modified**:
  - `config.json`: Added `idle_timeout_seconds: 10` with documentation note
  - `backend/tracking_daemon.py`: Load from config, replace all hardcoded references

**Benefits**:
- ✅ Single source of truth for idle detection
- ✅ Configurable without code changes
- ✅ Bug fixed (undefined variable eliminated)

**Commit**: `e563f1c` - "feat: make idle timeout configurable in config.json"

#### Analytics Suite Implementation (2026-01-12)

**Status**: ✅ **IMPLEMENTED**

**Key Features**:
- SQLite async logging with session validation (first Δt = valid session)
- Two views: Current Session + Cumulative History
- Consist filtering: color-coded charts (magenta C10, blue C11)
- Horizontal scroll navigation (60px/event, handles 1000+ events)
- Zombie session cleanup on close (safe timing)
- Keyboard shortcut: A key (desktop only)

**Architecture**: Async buffer (100 events, 10s flush) → Zero impact on YOLO tracking

**Complete documentation**: See [docs/ANALYTICS.md](docs/ANALYTICS.md)
- Database schema, API endpoints, UI/UX design
- Performance roadmap (scroll → sampling → LTTB → TimescaleDB)
- Failed approaches (Brush, startup cleanup) and lessons learned

**Commits**: `fa8b7cd` (connectNulls), `6edf315` (scroll), `dbc7778` (zombie cleanup)

---

### 2026-01-12 - 📊 **ANALYTICS UI IMPROVEMENTS - SESSION FILTERING & AUTO-REFRESH**

#### Session Filtering Fix (`1784f1e`)

**Problem**: Both Current and Overview views showed identical data (all 87 events)
- Stats cards not filtered by session
- Timestamp-based filtering incorrect (all events passed filter)

**Root Cause**: Used timestamp comparison instead of `session_id` matching

**Solution**:
- Added IIFE wrapper to filter events by session
- Current view: `filter(e => e.session_id === lastSession.id)`
- Overview view: all events unfiltered
- Stats cards now use `filteredEventsBySession` for accurate counts

**Result**:
- ✅ Current view shows only last session events (can start from 0 with new session)
- ✅ Overview view shows all cumulative data
- ✅ Stats cards properly differentiated between views

#### Stats Cards Refactor (`1784f1e`)

**Card 1 - Conditional**:
- Current view: Last Session Duration (mm:ss format)
- Overview view: Total Sessions count

**Card 2 - Gate Crossings**:
- Filtered by session + consist (All/C10/C11)
- Color-coded: fuchsia (C10), blue (C11), white (All)

**Card 3 - Critical Events**:
- Events with |Δt| ≥ 1.5s
- Filtered by session + consist
- Color-coded: fuchsia (C10), blue (C11), red (All)

#### Naming Change (`1784f1e`)

**Renamed "Detail" → "Current"**:
- More intuitive: "Current session" vs "All sessions history"
- Updated all UI elements, buttons, conditionals
- Arrow key navigation: ← (Current), → (Overview)

#### Auto-Refresh Implementation (`c1e5761`)

**Feature**: Auto-refresh Current view every 10s when locomotives moving

**Implementation**:
- **WebSocket monitoring**: Detects `consist_update` messages
- **Movement detection**: `speed > 0` for any locomotive
- **Conditional activation**: Only when panel open + Current view + isMoving=true
- **10-second interval**: Matches gate crossing frequency (~10s)
- **Auto-stop**: When locomotives stopped or switch to Overview

**Technical Details**:
```javascript
// WebSocket connection
useEffect(() => {
  const ws = new WebSocket(`ws://${window.location.hostname}:8000/ws`);
  ws.onmessage = (event) => {
    if (message.type === 'consist_update') {
      const isAnyLocoMoving = Object.values(message.data).some(c => c.speed > 0);
      setIsMoving(isAnyLocoMoving);
    }
  };
}, [isOpen]);

// Auto-refresh interval
useEffect(() => {
  if (!isOpen || viewMode !== 'current' || !isMoving) return;
  const interval = setInterval(() => loadCumulativeData(), 10000);
  return () => clearInterval(interval);
}, [isOpen, viewMode, isMoving]);
```

**Benefits**:
- ✅ Real-time updates during operations (Current view only)
- ✅ Zero overhead when idle (auto-stop when speed=0)
- ✅ Historical data stable (Overview view never auto-refreshes)
- ✅ Clean WebSocket lifecycle (connect/disconnect with panel)

**Testing Environment**: **PC Windows** via SSH (`user@hostname`)
- Deploy workflow: `z21-deploy-dev` (pull + build + restart)
- Real locomotive movement testing with Consist 10/11

**Commits**: `1784f1e` (session filtering + stats refactor), `c1e5761` (auto-refresh)

---

### 2026-01-12 - 🐛 **IDLE COOLDOWN TIMER FIX (VIRTUAL MODE)**

#### Problem
- Idle cooldown timer not working in Virtual Mode
- Locomotive stop didn't trigger 10s timer → tracking stayed at 30 FPS forever
- Expected behavior: Stop locos → 10s cooldown → switch to 1 FPS idle mode

#### Root Cause
Virtual Mode sends speed commands to individual locomotives (L7, L8), NOT consist address (11):
- Backend broadcast `consist_speed_update` only when `set_speed` called on consist address
- Virtual Mode: backend sets speed on individual locos → no broadcast to daemon
- Daemon never receives `speed=0` notification → timer never starts
- Missing `global tracking_daemon_ws` declaration caused WebSocket crash

#### Solution (3 commits)

**Commit 1**: `e8e1e74` - Debug logging to trace issue
- Added debug logs to track `consist_speed_update` broadcast
- Discovered `tracking_daemon_ws` access without `global` declaration

**Commit 2**: `8e255de` - CRITICAL fix for WebSocket crash
- Added `global tracking_daemon_ws` at start of `websocket_endpoint()`
- Fixed Python error: "cannot access local variable where it is not associated"
- Emergency fix deployed immediately (locos were running uncontrolled)

**Commit 3**: `e97c566` - Cleanup debug logging
- Removed temporary debug logs (not needed after verification)
- Verified cooldown timer working correctly

#### Test Log (Verification)
```
[STOP] STOP: both locos set to 0 (compensation reset)
[VIRT] Virtual Mode: L7=0, L8=0
[DETECT] All consists stopped - starting 10s cooldown timer...
[DETECT] Switched to Low-Power Mode (1 FPS) (after 10s cooldown)
[DETECT] YOLO tracking paused (idle @ 1 FPS, flushing RTSP buffer only)
```

#### Result
- ✅ Cooldown timer works in Virtual Mode
- ✅ Speed change notifications reach daemon correctly
- ✅ 10s delay → 1 FPS idle mode confirmed
- ✅ Virtual Mode + idle detection fully functional

**Commits**: `e8e1e74`, `8e255de`, `e97c566`

---

### 2026-01-12 - 🔄 **PAGE RELOAD TRACKING FREEZE FIX**

#### Problem (Corner Case)
User reloads page while locomotives moving (speed=70):
- Frontend reconnects, receives `initial_state` with `speed=70` ✅
- Slider shows 70 correctly ✅
- **Tracking daemon NOT notified** → stays in idle mode (1 FPS) ❌
- Video feed frozen (bbox stuck at last position) ❌
- Only new speed change (stop/restart) would unfreeze tracking ❌

#### Root Cause: Race Condition
First attempt (`506c03c`) synced daemon when client connects:
- Client connects → tries to send `consist_speed_update` to daemon
- `tracking_daemon_ws` is still `None` (daemon not connected yet)
- Daemon connects 100ms later → misses sync message
- Stays in idle mode

#### Solution
**Commit 1**: `506c03c` - Wrong timing (synced on client connect)
- Attempted sync in `websocket_endpoint()` when client connects
- Failed due to race condition (daemon connects after client)

**Commit 2**: `fd7d3bb` - Correct timing (sync on daemon connect)
- Moved sync to `websocket_tracking_endpoint()` when daemon connects
- Daemon receives current speeds immediately after WebSocket accept
- If any consist has `speed > 0` → daemon switches to active mode (30 FPS)
- Timing guaranteed: daemon is connected when we send sync

#### Test Log (Verification)
```
[WS] Tracking daemon connected
[INIT] Synced daemon on connect: consist 11 speed=88
[DETECT] Switched to Active Tracking (30 FPS)
[DETECT] YOLO tracking resumed (active @ 30 FPS)
[GATE] C11 Cross-gate: L7G2-L8G1 | dT=-0.143s
```

#### Result
- ✅ Page reload with moving locos → tracking active immediately
- ✅ No more frozen video feed on reload
- ✅ Daemon synchronized with locomotive state on connect
- ✅ Works for all scenarios: page refresh, multi-tab, browser restart

**Commits**: `506c03c` (wrong timing), `fd7d3bb` (correct fix)

---

## Changelog 2026-01-11

### 2026-01-11 - 🚀 **TENSORRT OPTIMIZATION & ONNX FALLBACK**

#### Motivation
- Reduce bbox lag from 2-3s to <0.5s via GPU acceleration
- YOLO inference on CPU too slow for real-time tracking

#### Implementation
- **Export script**: `scripts/utils/export_tensorrt.py`
  - Auto-detect standard vs OBB models
  - Export to TensorRT .engine format (FP16 half-precision)
- **Priority fallback**: `.engine` → `.onnx` → `.pt` (transparent, zero config changes)
- **Model files generated**:
  - `best_obb.pt`: 6.6 MB (PyTorch OBB - backup)
  - `best_obb.onnx`: 11.9 MB (ONNX OBB - intermediate speed)
  - `best_obb.engine`: 13.7 MB (TensorRT OBB - maximum speed, RTX 2060 optimized)

#### Critical Bug Found & Fixed
- **Problem**: ONNX/TensorRT had zero detection (bbox invisible, no console output)
- **Root cause**: ONNX/TensorRT export strips task metadata
  - YOLO assumed `task='detect'` instead of `task='obb'`
  - OBB model treated as standard detection → incompatible output format
- **Solution**: Explicitly specify `task='obb'` when loading OBB models
  ```python
  if yolo_obb:
      self.model = YOLO(model_path, task='obb')  # Fix for ONNX/TensorRT OBB
  else:
      self.model = YOLO(model_path)              # Standard detection
  ```
- **Key insight**: ONNX/TensorRT export strips model metadata → explicit task specification REQUIRED

#### Test Results (PC Windows + RTX 2060)
- ✅ **PyTorch .pt**: 30ms/frame (baseline)
- ✅ **ONNX .onnx**: 1.5-2x faster than PyTorch (intermediate speed)
- ✅ **TensorRT .engine**: 2-5x faster (6-15ms/frame) - **PRODUCTION ACTIVE**
- ✅ **Bbox lag eliminated**: <0.5s (was 2-3s)
- ✅ **Detection perfect**: All 4 locos with rotated bboxes
- ✅ **Gate timing accurate**: Real-time Δt calculation
- ✅ **Fallback compatible**: Works with both standard and OBB models

#### Files Modified
- `backend/tracking/yolo_tracker.py`: Priority fallback logic (.engine → .onnx → .pt)
- `scripts/utils/export_tensorrt.py`: Export script with auto-detection
- `.gitignore`: Added `*.engine`, `*.bak`, consolidated `*.onnx`

#### Documentation
- Complete export workflow: `docs/TENSORRT_OPTIMIZATION.md`

**Commits**: `1012ccb` (ONNX fallback), `2d17969` (task='obb' fix), `01f9fb2` (gitignore), `5880491`, `7d24a9f`, `9caf5fa`, `b306fea`

---

### 2026-01-11 - 🔧 **WEB DASHBOARD FIXES & POWERSHELL INVESTIGATION**

#### Debug Button Sync Fix
- **Problem**: Debug button showed disabled after page reload even when debug mode was active
- **Root cause**: Frontend state not synced with backend state on mount/expansion
- **Solution**:
  - Added GET `/api/debug-status` endpoint (no toggle, just status query)
  - Added `useEffect` in `App.jsx` to fetch debug status on mount
  - Added `useEffect` in `VideoFeedPanel.jsx` to sync when panel expands
- **Important lesson**: Frontend changes require **rebuild** (Vite HMR unreliable for hooks)
  - Development (Mac): Restart Vite dev server
  - Production (PC): `z21-deploy-dev` (pull + build + restart)
- **Commits**: `f9733a6`, `16aff39`, `cec53ca`, `606e238`

#### Performance Optimization
- **Removed repetitive console logs** that impacted performance during locomotive movement:
  - `consist_update received` (WebSocket loop)
  - `Updating consist/locomotive` (state updates)
  - `Address not found` messages
  - `📐 Container/Video rendered` (resize events)
- **Kept startup logs** (Wake Lock, CV Profile, WebSocket) - useful for debugging
- **Commit**: `c04f164`

#### PowerShell 7 Task Scheduler Investigation
- **Motivation**: Task Scheduler window showed garbled characters with PS7 instead of PS5.1
- **Root cause analysis**:
  - PS 5.1: Default encoding = Windows-1252 → console interprets correctly ✅
  - PS 7: Default encoding = UTF-8 → console expects codepage 850/1252 → garbled text ❌
  - PS 7 `$PSStyle` adds ANSI codes → legacy console shows raw codes instead of colors
- **Solution implemented** (retrocompatible PS 5.1 + PS 7):
  ```powershell
  [Console]::OutputEncoding = [System.Text.Encoding]::GetEncoding(850)
  if ($PSVersionTable.PSVersion.Major -ge 7) {
      $PSStyle.OutputRendering = 'PlainText'  # Disable ANSI
  }
  ```
- **Testing results**:
  - PlainText mode: Works but no colors (B/W only)
  - Ansi mode: Shows garbled ANSI codes `[97m[INIT][0m`
  - **Conclusion**: PS7 cannot display colors correctly in Task Scheduler console
- **Final configuration**:
  - **SSH**: PowerShell 7 (better command syntax, fewer retry attempts)
  - **Task Scheduler**: PowerShell 5.1 (perfect colors, no issues)
  - **start-backend.ps1**: Encoding fix present but inactive with PS5.1
- **Commits**: `18db66b` (fix), `c001b9b` (experiment), `4de7e32` (revert to PlainText)

#### Git Workflow
- **Fast-forward merge policy**: Documented in global CLAUDE.md CRITICAL REMINDERS
- **Branch sync**: `develop` merged from `main` to eliminate "53 commits behind" confusion
- **Commits**: `9dfaa64` (restore standard YOLO config), various merges

---

## Changelog 2026-01-10

### 2026-01-10 - 🔄 **YOLO OBB IMPLEMENTATION + AUTO MODEL SWITCHING + TESTING**

#### 🎯 YOLO OBB (Oriented Bounding Boxes) Implementation
- **Motivation**: Diagonal locomotives with axis-aligned bboxes caused excessive overlap → NMS suppressed detection when locos passed close to each other
- **Solution**: YOLOv8-OBB with rotated bboxes that follow the orientation of the locomotives

**Training OBB Model (v6)**:
- **Dataset**: Roboflow BiancAlice v5 - smart select annotations (perfect outlines) → automatically converted to OBB
- **Script**: `scripts/utils/3_train_yolo_colab.py` updated for OBB
  - Download: `dataset = version.download("yolov8-obb")` instead of `"yolov8"`
  - Model: `YOLO('yolov8n-obb.pt')` instead of `'yolov8n.pt'`
- **Training**: Google Colab GPU T4, ~4 minutes
- **Results**: mAP50 = 0.917 (91.7%, slightly lower than v5 93.1%)
- **Model size**: 6.6M (best_obb.pt created)

**Config Changes**:
- **New parameter** `yolo_obb` (true/false) in `config.json` tracking section
  - `true` = Oriented Bounding Boxes (rotated bboxes)
  - `false` = Standard axis-aligned boxes
- **Initial config**: `yolo_confidence: 0.4`, `yolo_iou: 0.7`, `yolo_obb: true`

**Implementation Bugs (CRITICAL - Multi-iteration debugging)**:
1. **Array shape misunderstanding**: `box.xyxyxyxy[0]` returns shape `(4, 2)`, not a flat array
   - Fix: `points[:, 0].mean()` for center_x, `points[:, 1].mean()` for center_y
   - Commit: `3bb1a29`
2. **Detection storage indentation**: Detection saving OUTSIDE the loop in the OBB branch
   - YOLO found 3 locos but saved only 1
   - Fix: Moved block inside loop
   - Commit: `d4b553a`
3. **Video feed bbox length check**: `video_feed.py` assumed `len(bbox) == 4`
   - Fix: Support both 4 (standard) and 8 (OBB) values
   - Commit: `f798a5f`
4. **JSON serialization**: numpy int64 not serializable → WebSocket disconnect loop
   - Fix: `bbox_json = [int(x) for x in det['bbox']]`
   - Commit: `e867cea`

**Files Modified**:
- `config.json`: +1 parameter (`yolo_obb`)
- `backend/tracking/yolo_tracker.py`: Dual mode (standard vs OBB)
- `backend/video_feed.py`: Draw bbox as polygon if 8 values
- `backend/tracking_daemon.py`: JSON serialization fix
- `scripts/models/best.pt`: Updated to the OBB model (6.6M)
- `scripts/utils/3_train_yolo_colab.py`: Updated for OBB training

**Commits**: 11 total (training script, config, tracker, video feed, daemon, debug, cleanup)

#### 🎨 Debug Overlay Improvements
- **Changed center markers** from large hollow circles (15px, thickness=2) to **small filled circles** (8px, filled)
- **Motivation**: User preference - small filled dots more visually clean
- **Colors maintained**: Yellow (Gr675), Orange (D645), Green (E656), Red (E444)
- **Commit**: `c7b6393`

#### 🔄 Auto Model Switching Implementation
- **Problem**: Manual model renaming (`best.pt` ↔ `best_obb.pt`) tedious for testing
- **Solution**: Auto-select model based on `yolo_obb` config flag
  - `yolo_obb: false` → loads `best.pt` (standard axis-aligned)
  - `yolo_obb: true` → loads `best_obb.pt` (Oriented Bounding Boxes)
- **Implementation**:
  - `yolo_tracker.py`: Auto-detect model_path in `__init__` if not provided
  - `tracking_daemon.py`: Remove hardcoded MODEL_PATH
  - Log message: **ALWAYS visible** (not debug-gated) for critical info
- **Model files**:
  - `best.pt`: 6.3M (standard v5 restored from best.pt.v5.old)
  - `best_obb.pt`: 6.6M (OBB model from training)
- **Commits**: `cbc23c7`, `f952a1c`, `7ca18a7`

#### 🧪 Production Testing Results (PC Windows + GPU)
**Test 1: OBB Model** (`yolo_obb: true`, `yolo_iou: 0.85`)
- ✅ **Overlap handling**: Perfect - both locos visible when passing close
- ✅ **Bbox orientation**: Rotated polygons follow locomotive angle
- ❌ **Distant detection**: Loco 7 confidence drops <0.4 when far from camera
  - Required `yolo_confidence: 0.1` to detect distant loco 7
  - Side effect: False positives (wagons misclassified, double bbox)

**Test 2: Standard Model** (`yolo_obb: false`, `yolo_iou: 0.85`)
- ✅ **Distant detection**: Loco 7 confidence 0.4+ even when far
- ✅ **Consistent detection**: All locos detected across full track
- ⚠️ **Overlap handling**: NMS still suppresses one loco when passing close

**Test 3: Standard Model + High IoU** (`yolo_obb: false`, `yolo_iou: 0.95`)
- ✅ **Distant detection**: Perfect (all locos, all distances)
- ✅ **Overlap handling**: Both locos visible (NMS only if overlap >95%)
- ✅ **False positives**: Minimal (confidence 0.2 sufficient)

#### 🎯 Final Configuration (After Extensive Testing)
```json
{
  "tracking": {
    "yolo_confidence": 0.2,  // Was 0.4 → detect distant locomotives
    "yolo_iou": 0.95,        // Was 0.7 → reduce NMS suppression
    "yolo_obb": false        // Standard model wins
  }
}
```

**Decision: Standard Model Wins**
- **Why OBB loses**: Lower confidence on distant/small objects despite higher mAP50
  - Hypothesis: OBB learns orientation+shape (complex) → struggles on small objects
  - Training bias: More large/close locos in dataset → sacrifices small/distant
- **Why Standard wins**: Consistent detection + high IoU solves overlap
  - IoU 0.95: Allows locos to coexist unless overlap >95% (rare)
  - Confidence 0.2: Low enough for distant, high enough to avoid false positives
- **Trade-off accepted**: Occasional double bbox on extreme overlap (rare) vs losing distant locos (frequent)

**Commits**: `6b233ec` (config optimization), merged to main `4579182`

#### 📊 Key Insights
- **mAP50 ≠ Production Performance**: OBB higher mAP but worse on edge cases
- **Dataset matters**: Training bias toward large objects hurts small object detection
- **IoU sweet spot**: 0.95 balances overlap handling vs false positives
- **Confidence threshold**: Lower is better for recall if false positive rate acceptable

#### 🚀 PowerShell Deployment Aliases Refactor
- **Problem**: `z21-deploy` and `z21-deploy-dev` had duplicated code
- **Solution**: Extracted common logic to `Deploy-Z21Terminal` helper function
- **Implementation**: PowerShell parametrized function (DRY principle)
  - `function Deploy-Z21Terminal { param([string]$Branch) ... }`
  - `z21-deploy` calls with `"main"`
  - `z21-deploy-dev` calls with `"develop"`
- **Benefits**:
  - Single source of truth for deploy logic
  - Consistent behavior across both aliases
  - `config.local.json` preserved (gitignored)
- **Workflow**:
  - Development: `z21-deploy-dev` (deploy from develop)
  - Production: `z21-deploy` (deploy from main)
- **Files**: `~\Documents\PowerShell\Microsoft.PowerShell_profile.ps1` (PC)

#### 🔧 PowerShell 7 Migration (PC Windows)
- **Motivation**: PowerShell 5.1 obsolete, PS7 modern and cross-platform
- **Migration**: SSH default shell PS5.1 → PS7.5.4
- **Registry**: `HKLM:\SOFTWARE\OpenSSH\DefaultShell` → pwsh.exe
- **posh-git**: Installed for PS7 (git autocompletion)
- **Profile structure**:
  - Master: `PowerShell\Microsoft.PowerShell_profile.ps1` (PS7)
  - Symlink: `WindowsPowerShell\Microsoft.PowerShell_profile.ps1` → PS7 master
  - Future changes: ONLY on the PS7 master
- **⚠️ CRITICAL**: SSH on the PC ALWAYS uses PowerShell 7 from now on

---

## Changelog 2026-01-09

### 2026-01-09 - 🔄 **LOG ROTATION - AUTOMATIC BACKEND.LOG CLEANUP**
- **🔄 Log Rotation Implementation** - Keep current log clean and fast
  - **Problem**: `backend.log` grew indefinitely (100+ MB after weeks)
    - Huge files slow down `z21-log` and editors
    - No automatic cleanup implemented
  - **Solution**: Rotate on restart
    - `start-backend.ps1` renames `backend.log` → `backend.log.old` before starting the backend
    - Current log always small and quick to read
    - Last 2 restarts available for debugging (current + old)
  - **Workflow**:
    ```powershell
    z21-restart  # Rotate automatico: backend.log → backend.log.old
    z21-log      # Sempre veloce (file piccolo)
    ```
  - **Benefits**:
    - ✅ Current log always clean
    - ✅ History available (.old file)
    - ✅ `.old` already gitignored (no accidental commits)
    - ✅ Zero manual maintenance
  - **File changed**: `start-backend.ps1`
  - **Commit**: `fca1c47` - feat: add log rotation to start-backend.ps1
  - **Merged to main**: `69146d1`

### 2026-01-09 - 🔌 **Z21 CONNECTION STATUS - EXPLICIT STARTUP LOGGING**
- **🔌 Z21 Status Visibility** - Clear ONLINE/OFFLINE feedback at startup
  - **Problem**: Z21 offline at startup was silent (no log)
    - UDP is connectionless → socket created but no error until the first command
    - Red badge shown but no message in the log
    - `[INIT] Z21 connection: ONLINE` log was behind the `debug_enabled` flag
  - **Solution**: Explicit log for both states
    - `[OK] Z21 connection: ONLINE` (green, always visible)
    - `[FAIL] Z21 connection: OFFLINE` (red, always visible)
    - Removed debug flag from the ONLINE log
    - Added `else:` branch for offline detection
  - **Behavior**:
    - **At startup**: Immediate log of the Z21 state (online or offline)
    - **During runtime**: Health check every 5s logs only on **state change**
  - **Benefits**:
    - ✅ Clear feedback at startup (no longer silent when offline)
    - ✅ Consistent logs (online and offline always visible)
    - ✅ Easier debugging (Z21 state obvious in the logs)
  - **Edge case tested**: Z21 offline + Tapo camera in IR night mode
    - RTSP reconnect loop visible (~2s delay between attempts)
    - Loop active ONLY if a WebSocket client is connected
    - Client disconnected → tracking daemon stops automatically
  - **File changed**: `backend/main.py`
  - **Commit**: `73c0c23` - feat: add explicit Z21 connection status logging at startup
  - **Merged to main**: `e96f35f`

---

## Changelog 2026-01-08

### 2026-01-08 - 🎨 **LOGGING SYSTEM REFACTOR - CENTRALIZED PREFIX→COLOR MAPPING**
- **🎨 Complete Logging System Redesign** - From low-level constants to centralized design pattern
  - **Previous problem**:
    - Every file imported N individual color constants (`CYAN, YELLOW, RED, RESET, ...`)
    - Changing the color of one prefix required editing 5+ files
    - Possible inconsistencies (wrong colors per prefix)
    - Verbose and hard to maintain imports
  - **New design**:
    - `backend/log_colors.py` (NEW) - Single source of truth with `PREFIXES = {[PREFIX]: COLOR}` mapping
    - `log(prefix, message)` helper function - Centralized import
    - Changing a color = 1 line in the dict, automatic propagation everywhere
  - **Refactoring completed**: 9 backend files
    - `backend/config_loader.py`
    - `backend/main.py`
    - `backend/tracking/rtsp_handler.py`
    - `backend/tracking/yolo_tracker.py`
    - `backend/tracking_daemon.py`
    - `backend/tracking_manager.py`
    - `backend/video_feed.py`
    - `backend/z21_manager.py`
    - Pattern: `from log_colors import CYAN, YELLOW, ...` → `from log_colors import log`
  - **New log prefixes**:
    - `[ERROR]` - Critical errors (file not found, connection failed, JSON invalid) - Red bright (91m)
    - `[STOP]` - Emergency stop commands (distinct from compensation) - Red bright (91m)
  - **Renamed prefixes**:
    - `[TRACK]` → `[DETECT]` - YOLO detection/tracking (clearer, avoids confusion with "railway track")
  - **Updated colors**:
    - `[INIT]`: Cyan dim → **White bright (97m)** - High visibility for startup messages
    - `[SHUT]`: Cyan dim → **Purple (35m)** - Distinctive color for shutdown
    - `[WS]`: Cyan dim → **Blue (34m)** - Network-related operations
    - `[WARN]`: Cyan dim → **Yellow bright (93m)** - Standard warning color
  - **Auto-compensation toggle fix**:
    - Added `_save_persisted_state()` call to persist the setting to config.json
    - Log always visible (no longer behind debug_enabled)
    - Prefix `[COMP]` instead of `[INIT]` for consistency
    - Message: `Auto-compensation enabled/disabled for consist X (saved to config.json)`
  - **Benefits**:
    - ✅ Maintainability: change 1 file instead of 5+
    - ✅ Consistency: impossible to use wrong colors
    - ✅ Scalability: adding a prefix = 1 line
    - ✅ Simplified imports: `from log_colors import log`
  - **Commit**: `99d46cf` - refactor: centralized logging system with PREFIX→COLOR mapping
  - **Merged to main**: `040458e`

### 2026-01-09 - 🧹 **UNICODE SYMBOLS CLEANUP - ASCII LOGGING**
- **🧹 Remove Unicode Symbols from Logs** - Added [OK] and [FAIL] prefixes
  - **Problem**:
    - Unicode symbols (✓✗✅❌⚠️) not displayed correctly on Windows terminals
    - Unreadable output: `Ô£ô Video stream opened` instead of a checkmark
    - Encoding issues on PowerShell 5.1 (Windows default)
  - **Solution**:
    - Added `[OK]` (green bright) and `[FAIL]` (red bright) to the PREFIXES dict
    - Replaced all unicode symbols with `log('[OK]', ...)` and `log('[FAIL]', ...)`
    - Removed `⚠️` from return messages (plain text for frontend notifications)
  - **Files changed** (5):
    - `backend/log_colors.py` - Added [OK] and [FAIL] to PREFIXES
    - `backend/video_feed.py` - 4 replacements (✓ → [OK], ✗ → [FAIL])
    - `backend/tracking_manager.py` - 2 replacements (✓ → [OK], ✅ → [OK])
    - `backend/main.py` - 3 replacements (✅/❌ → [OK]/[FAIL], ✗ → [FAIL])
    - `backend/z21_manager.py` - 4 replacements (✗ → [FAIL], ⚠️ removed)
  - **Total replacements**:
    - ✓ → `log('[OK]', ...)` (4 occurrences)
    - ✗ → `log('[FAIL]', ...)` (4 occurrences)
    - ✅/❌ → `log('[OK]'/'[FAIL]', ...)` (2 occurrences)
    - ⚠️ removed from return messages (3 occurrences)
  - **Benefits**:
    - ✅ Consistent ASCII-only logging (no encoding issues)
    - ✅ Readable on all terminals (Windows, macOS, Linux)
    - ✅ Centralized colors via the PREFIXES dict
    - ✅ Professional output on Windows PC production deployment
  - **Commit**: `4161bee` - refactor: remove unicode symbols from logs, use [OK] and [FAIL] prefixes
  - **Merged to main**: `493323c`
- **🔄 Unicode Symbols Cleanup** - Full ASCII conversion (Δt → dT, → → ->)
  - **Problem**: Unicode symbols displayed incorrectly on Windows terminals
    - `Δt` → `╬öt` in the logs, `??` in the OpenCV video feed
    - `→` → `ÔåÆ` in the logs (reset accumulated, CV profile toggle)
  - **Solution**: Replaced all unicode symbols with ASCII equivalents
    - `Δt` → `dT` using sed (62 occurrences in 5 files)
    - `→` → `->` using sed (7 occurrences in z21_manager.py)
  - **Files changed**:
    - Delta-t: main.py, yolo_tracker.py, tracking_daemon.py, video_feed.py, z21_manager.py
    - Arrow: z21_manager.py (log messages + comments)
  - **OpenCV issue**: HERSHEY_SIMPLEX font does not support unicode characters → `dT` in the video feed panel too
  - **Result**: Consistent ASCII everywhere (logs + video overlay + code comments)
  - **Commits**:
    - `8bb59e1` - refactor: replace Δt unicode symbol with dT (ASCII)
    - `bebb2e2` - feat: use Δt unicode symbol in video feed panel (attempt failed)
    - `ec836dc` - fix: revert Δt to dT in video feed panel (OpenCV font encoding issue)
    - `6cfc99d` - fix: replace → arrow symbol with -> (ASCII) in logs
  - **Merged to main**: `9fcdd18`, `7b37695`, `979fd45`, `c87af0d`

### 2026-01-09 - 🔧 **WINDOWS TASK SCHEDULER - TRULY DETACHED BACKEND**
- **🔧 Task Scheduler Fix** - Backend now truly survives SSH close
  - **Problem**: `Start-Process -WindowStyle Hidden` is NOT detached
    - Process tied to the SSH session
    - Close SSH → process terminates
    - Reopen SSH → backend dead, z21-start needed again
  - **Solution**: Windows Task Scheduler
    - "z21-backend" task created automatically on the first `z21-start`
    - Runs `C:\z21-Terminal\start-backend.ps1` (new committed file)
    - Process truly detached from the operating system
    - Survives: SSH close, logout, even reboot (if configured)
  - **Files added**:
    - `start-backend.ps1` (NEW) - Startup script for Task Scheduler
      - Location: Project root (tracked by git)
      - Run by Task Scheduler as the current user
      - Log output: `C:\z21-Terminal\backend.log` via Tee-Object
  - **PowerShell aliases updated** (on the Windows PC):
    - `z21-start`: Creates the task (if it does not exist) + Start-ScheduledTask
    - `z21-stop`: Stop-ScheduledTask + cleanup Python processes
    - `z21-status`: Checks Task Scheduler state instead of only Python processes
    - `z21-restart`: Stop + Start via Task Scheduler
  - **Workflow:**
    ```powershell
    z21-start   # Prima volta: crea task automaticamente, poi lo avvia
    # Chiudi SSH completamente
    # Riapri SSH
    z21-status  # Backend ancora ATTIVO! ✅
    ```
  - **Benefits**:
    - ✅ Truly persistent backend (not session-bound)
    - ✅ Zero manual setup (task auto-created on the first z21-start)
    - ✅ Manageable via Task Scheduler GUI (taskschd.msc)
    - ✅ Can be configured for auto-start on reboot (optional)
  - **Documentation updated**:
    - `docs/GPU_DEPLOYMENT.md` - PowerShell functions + key features
    - Note: docs/ is gitignored (local documentation)
  - **Commit**: start-backend.ps1 script committed (shared for Windows users)

### 2026-01-09 - 📖 **README UPDATE - CV PROFILES DOCUMENTATION**
- **📖 CV Profiles Documentation** - Added feature description to README
  - **Sections updated**:
    - **Core Features**: Short bullet point "CV Profiles: One-click TEST/NORMAL toggle"
    - **CV Operations checklist**: Technical details (hotkey T, CV3/CV4, badge, config.json)
    - **Speed Matching notes**: Practical workflow + important warning
  - **Content added**:
    - Hotkey T to toggle TEST/NORMAL (~1.2s)
    - Badge indicator (Flask = TEST, Check = NORMAL)
    - TEST mode: CV3≈0, CV4≈0 (instant response)
    - NORMAL mode: CV3/CV4 restored (realistic acceleration)
    - ⚠️ Warning: Return to NORMAL before closing/deploying
  - **Reason**: Feature implemented 2026-01-08 but not documented in the README
  - **File changed**: `README.md`
  - **Commit**: `629cd12` - docs: add CV Profiles feature to README
  - **Merged to main**: `7104b51`

### 2026-01-09 - 🔔 **NOTIFICATION IMPROVEMENTS - ACCUMULATED CORRECTIONS**
- **🔔 Speed Correction Notifications** - Distinguish new vs maintained corrections
  - **Problem**: Notification showed "Speed +2%" even when the correction was already active (WARNING zone)
  - **Previous behavior**:
    - CRITICAL +2 → notification "Speed +2%" ✅
    - WARNING (still +2) → notification "Speed +2%" ❌ (confusing, looked like a new change)
  - **Solution**: Different message when the correction does not change
    - **New/changed**: "Loco 1: Speed +2%" (value just applied or increased)
    - **Maintained**: "Loco 1: still at +2%" (same value, WARNING zone)
    - **Synced**: "Consist 10: SYNCED" (correction reset to zero)
  - **Benefits**:
    - ✅ Clear when the correction increases (+2 → +4 → +6)
    - ✅ Clear when the correction is maintained (still at)
    - ✅ Always shows the total accumulated value
    - ✅ Avoids confusion on persistent corrections
  - **File changed**: `web/src/App.jsx` (notification logic)
  - **Commit**: `097c129` - feat: improve notification message for maintained speed corrections
  - **Merged to main**: `3548a70`

### 2026-01-09 - ⚡ **UVICORN AUTO-RELOAD - DEV MODE ONLY**
- **⚡ Development Workflow Optimization** - Auto-reload for local development
  - **Problem**:
    - `--reload` flag on `z21-start` (background) causes log file interruptions
    - `--reload` + `Tee-Object` conflict: the log stops after a few lines
    - Uvicorn watchdog closes the file descriptor on every restart
  - **Final solution**: `--reload` ONLY on `z21-backend` (interactive mode)
    - `z21-backend`: Interactive mode with `--reload` ✅ (local dev on PC)
    - `z21-start`: Background production WITHOUT `--reload` ✅ (stable logs)
  - **Production workflow** (backend-only changes via SSH):
    ```powershell
    git pull
    z21-restart  # ✅ Riavvio manuale veloce (~2s)
    ```
  - **Dev workflow** (local on PC):
    ```powershell
    z21-backend  # ✅ Auto-reload attivo, vedi log real-time
    ```
  - **When z21-deploy is needed**:
    - ✅ Frontend changes (Vite rebuild required)
    - ✅ Dependency changes (requirements*.txt)
    - ✅ Critical config (config.json structure)
  - **Benefits**:
    - ✅ Stable logs in production (Tee-Object works correctly)
    - ✅ Auto-reload available for local dev (z21-backend)
    - ✅ Production workflow: `git pull + z21-restart` (2 commands, fast)
  - **Documentation updated**:
    - `docs/GPU_DEPLOYMENT.md` - "Update Workflow" section corrected
    - PowerShell alias: `z21-backend` with `--reload`, `z21-start` without
  - **Note**: Local documentation only (gitignored), commit not needed

### 2026-01-08 - 📦 **REQUIREMENTS STRUCTURE REFACTOR - CPU/GPU SEPARATION**
- **📦 Requirements Files Refactor** - Separate CPU (Mac) and GPU (PC) dependencies
  - **Problem**:
    - Mac uses system Python (Homebrew) → vulnerable to `brew upgrade python` (breaks dependencies)
    - PC uses a venv but the GPU PyTorch install is not tracked (manual command from docs/GPU_DEPLOYMENT.md)
    - No protection from upgrades, no reproducibility
  - **Solution**:
    - `requirements-cpu.txt` (NEW) - CPU-only PyTorch for macOS development (torch==2.2.2, torchvision==0.17.2)
    - `requirements-gpu.txt` (NEW) - GPU PyTorch + CUDA 11.8 for Windows PC production (with `--index-url`)
    - `INSTALL.md` (NEW) - Complete installation guide: venv/conda, Mac/PC, troubleshooting
    - `README.md` - Link to INSTALL.md in the Installation section
    - `backend/requirements.txt` - FastAPI dependencies (unchanged)
    - `scripts/requirements.txt` - ultralytics + opencv-python (unchanged)
  - **docs/GPU_DEPLOYMENT.md** (local, gitignored) - Updated step 4 to use requirements-gpu.txt
  - **Benefits**:
    - ✅ Pinned versions (reproducible builds)
    - ✅ Zero manual commands (no more `pip install torch --index-url ...`)
    - ✅ Clear CPU vs GPU separation
    - ✅ Protection from Homebrew upgrades (with venv)
  - **Mac recommendation**: Create a venv to isolate from system Python
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install -r backend/requirements.txt -r scripts/requirements.txt -r requirements-cpu.txt
    ```
  - **Commit**: `18bdb5d` - feat: separate CPU and GPU requirements files

### 2026-01-08 - 🔌 **PHASE 9: MOTOR LOAD MONITORING - TELEMETRY WIDGETS**
- **✅ Phase 9 Part 1 - Z21 Track-Level Telemetry** - Backend telemetry parsing
  - **z21.py extension**: `get_status()` now parses bytes 0-11 (telemetry data)
    - MainCurrent (mA), ProgCurrent (mA), FilteredCurrent (mA)
    - Temperature (°C), SupplyVoltage (V), VCCVoltage (V)
    - Little-endian uint16 parsing with proper unit conversion
  - **Backend API**: `/api/z21/telemetry` endpoint
    - Returns telemetry + quality checks + warnings array
    - Voltage thresholds: 14.0-18.0V normal range
    - Current thresholds: >2000mA high (short circuit risk)
    - Temperature thresholds: >50°C elevated, >60°C critical
  - **Test script**: `scripts/utils/test_z21_telemetry.py`
    - Validates telemetry parsing (211mA, 17.80V, 2.9°C measured)
    - Quality checks with descriptive output
  - **Commit**: `de565c6` - feat: Phase 9 Part 1 - Z21 track-level telemetry parsing
- **✅ Phase 9 Part 2 - Frontend Telemetry Popovers** - Hover/click UX widgets
  - **TrackTelemetryPopover.jsx** (⚡ badge) - Track power monitoring
    - Displays: MainCurrent, SupplyVoltage, FilteredCurrent, power state, short circuit
    - Warning banners for voltage/current issues (amber alert boxes)
    - Auto-refresh every 2s via polling
  - **Z21HealthPopover.jsx** (🖥️ badge) - Z21 system health
    - Displays: Temperature, VCC Voltage, hardware/firmware info, serial
    - Temperature warnings (elevated >50°C, critical >60°C)
    - Static system info (Model: Z21 White, Hardware: 0x0203, Firmware: 1.67, Serial: 111466)
  - **App.jsx enhancements**:
    - Background telemetry polling every 5s (warning detection)
    - Status badges wrapped in boxes (`bg-control-dark`, `rounded`, `border`)
    - **Desktop UX** (≥768px): Hover → instant popover (no animation, no backdrop)
    - **Mobile UX** (<768px): Tap → toggle popover (backdrop dismiss, slide-in animation)
    - Warning rings: `ring-2 ring-amber-500/50` when issues detected
    - Disabled state when Z21 offline
  - **Commit**: `99cb9e1` - feat: Phase 9 Part 2 - frontend telemetry popovers with hover/click UX
- **📚 Documentation Updates**:
  - `docs/MOTOR_LOAD_MONITORING.md`:
    - Status updated: ✅ PHASE 1-2 COMPLETED (2026-01-08)
    - Added Part 2 section with component architecture, UX design, API integration
    - Renamed RailCom section to Part 3 (future research)
  - `CLAUDE.md`: This changelog entry
- **🎯 Result**: Real-time telemetry monitoring with dual UX (hover on desktop, tap on mobile)
  - Professional UI with warning indicators
  - Graceful degradation (disabled when offline)
  - Production-ready Phase 9 implementation ✅

### 2026-01-08 - 🔬 **PHASE 9 PART 3 RESEARCH + LOG IMPROVEMENTS**
- **🔬 RailCom Plus Research (Phase 9 Part 3)** - Z21 White compatibility test
  - **Goal**: Verify whether Z21 White (HW 0x0203) supports RailCom Plus via the LAN protocol
  - **Scripts created**:
    - `scripts/utils/enable_railcom_plus.py` (227 lines) - Enable RailCom on ESU decoders
      - CV29 bit 3 (RailCom enable) + CV106=1 (RailCom Plus enable)
      - Operations mode programming with 3x retry (no ACK)
      - Warning for non-ESU decoders (Hornby TXS, Zimo MX630)
    - `scripts/utils/test_railcom_listener.py` (197 lines) - Monitor 0x0088 packets
      - Subscribe to Z21 broadcasts (flag 0x00000008 = RailCom bit 3)
      - Listen for LAN_RAILCOM_DATACHANGED (0x0088) packets
      - 60s monitoring window with statistics
  - **Test performed**: Loco 8 (E444 056 - ESU LokPilot 5)
    - CV29 = 30 (bit 3 already set), CV106 = 1 (written 3x)
    - Locomotive running for 60s
    - **Result**: Zero 0x0088 packets received
  - **❌ Conclusion**: Z21 White does NOT expose RailCom Plus via LAN protocol
    - RailCom works internally (POM read/write confirmed)
    - Per-locomotive telemetry requires Z21 Black or Z21 Pro
    - **Phase 9 Part 3 marked as NOT FEASIBLE** on current hardware
  - **Documentation**: `docs/MOTOR_LOAD_MONITORING.md` updated with research findings
- **🐛 Temperature Bug Fix** - Z21 telemetry parsing
  - **Problem**: Dashboard showed 2.9°C instead of 29°C
  - **Root cause**: Incorrect `/10.0` division in `scripts/z21.py:171`
  - **Fix**: `temperature / 10.0` → `float(temperature)`
  - **Reason**: Z21 sends temperature as integer °C, not °C × 10 (unlike voltage in mV)
  - **Verification**: Z21 app confirmed 29°C
- **📱 iPhone WiFi Issue** - Z21 app connectivity
  - **Problem**: iPhone would not connect to the Z21 app, tablet OK
  - **Troubleshooting**: Private IP, tracking, subnet mask, DNS
  - **Solution**: "Forget network + reboot iPhone"
  - **Root cause**: Corrupted DHCP lease/cache (IP changed .7 → .32)
- **🖥️ PowerShell 7 Installation** - UTF-8 support attempt
  - **Installed**: PowerShell 7.5.4 via winget on the Windows PC
  - **Goal**: Fix emoji display in the backend.log file
  - **Result**: Emoji written correctly (UTF-8) but the terminal font does not render them
  - **Final solution**: Kept z21-backend for live emoji, z21-start for production
  - **Note**: pwsh stays installed (~100MB), does not interfere with PowerShell 5.1
- **⚙️ z21-log Alias** - Quick log viewing
  - **Command**: `Get-Content C:\z21-Terminal\backend.log -Wait -Tail 50`
  - **Added to**: PowerShell profile (`Microsoft.PowerShell_profile.ps1`)
  - **Usage**: `z21-log` to view logs real-time (Ctrl+C to exit)
- **🔇 Telemetry HTTP Logs Filter** - Spam reduction
  - **Problem**: Log flooded by `GET /api/z21/telemetry` every 5s
  - **Solution**: Logging filter in `backend/main.py` lifespan startup
  - **Implementation**:
    - `TelemetryFilter` class filters `/api/z21/telemetry` messages
    - Applied to `uvicorn.access` logger
    - Moved to `lifespan()` instead of `__main__` (uvicorn reload compatibility)
  - **Result**: Clean log, keeps important WebSocket/GET/POST
  - **Commits**:
    - `ac7702a` - feat: filter telemetry HTTP logs to reduce spam
    - `5fd100f` - fix: move telemetry filter to lifespan startup
- **📁 Files Modified**:
  - `scripts/z21.py`: Temperature parsing fix
  - `scripts/utils/enable_railcom_plus.py` (NEW)
  - `scripts/utils/test_railcom_listener.py` (NEW)
  - `backend/main.py`: Telemetry filter in lifespan
  - `C:\Users\<username>\Documents\WindowsPowerShell\Microsoft.PowerShell_profile.ps1`: z21-log alias

### 2026-01-08 - 🐍 **VENV SETUP MAC - CPU DEPENDENCIES**
- **🐍 Virtual Environment Setup (macOS)** - Isolation from system Python
  - **Setup performed**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r backend/requirements.txt -r scripts/requirements.txt -r requirements-cpu.txt
    ```
  - **Dependencies installed**:
    - FastAPI 0.115.5 + Uvicorn 0.32.1 + WebSocket 13.1
    - PyTorch 2.2.2 + torchvision 0.17.2 (CPU-only)
    - NumPy 1.26.4 (downgrade from 2.2.6 for PyTorch compatibility)
    - OpenCV 4.12.0.88 + Ultralytics 8.3.249 (YOLO)
  - **NumPy compatibility fix**:
    - PyTorch 2.2.2 compiled with NumPy 1.x
    - opencv-python 4.12 requires numpy>=2 (but works with 1.26.4)
    - Pip warning on dependency resolver = **false positive**
    - Verification: `import torch; import cv2; import numpy as np` → ✅ OK
  - **requirements-cpu.txt updated**: Added `numpy<2` constraint
  - **INSTALL.md updated**: Added troubleshooting section for the NumPy warning
  - **Benefits**:
    - ✅ Protection from `brew upgrade python` (isolation)
    - ✅ Pinned dependencies for reproducibility
    - ✅ Bash aliases automatically activate the venv if it exists
  - **Full stack test**: PyTorch + OpenCV + Ultralytics → ✅ YOLO ready

### 2026-01-08 - 🖥️ **WINDOWS PC ALIASES - STATUS CHECK & LOGGING FIX**
- **🖥️ z21-status Alias (Windows PC)** - Quick backend status check
  - **Function added to PowerShell profile**: `C:\Users\<username>\Documents\WindowsPowerShell\Microsoft.PowerShell_profile.ps1`
  - **Check method**: Verify port 8000 is listening (TCP listen state)
  - **Output**:
    - `[OK] Backend ATTIVO (porta 8000 in ascolto)` - Backend running
    - `[X] Backend NON ATTIVO` - Backend stopped
  - **Reason**: localhost:8000 API does not respond correctly (timeout/CORS), TCP port check is more reliable
- **🐛 Backend Logging Fix** - Unbuffered Python output
  - **Problem**: Backend.log did not write in real time (`Tee-Object` buffering)
  - **Solution**: Added `-u` (unbuffered) flag to Python in `z21-start`
  - **Before**: `python.exe -m uvicorn ...`
  - **After**: `python.exe -u -m uvicorn ...`
  - **Result**: Logs written immediately to file, no more buffering delays
  - **Note**: Only `z21-start` (background mode), NOT `z21-backend` (interactive mode)
- **♻️ z21-reload → z21-restart** - Alias renamed for clarity
  - **Old**: `z21-reload` (ambiguous - reload vs restart?)
  - **New**: `z21-restart` (clear - stop + start backend)
  - **Usage**: `z21-restart` to restart the backend in background after updates
- **📁 File Modified**:
  - `C:\Users\<username>\Documents\WindowsPowerShell\Microsoft.PowerShell_profile.ps1` (via SSH + scp workflow)

### 2026-01-08 - 🧹 **CLEANUP: CONSIST_STATE.JSON REMOVAL**
- **🧹 consist_state.json Deprecated** - Migration to config.json completed
  - **Files deleted**:
    - `backend/consist_state.json` (gitignored runtime file)
    - `backend/consist_state.json.example` (tracked template)
  - **Code cleanup**:
    - Removed `CONSIST_STATE_FILE` constant from `z21_manager.py`
    - Removed fallback migration code in `_load_persisted_state()`
  - **Reason**: Virtual Mode state (virtual_mode, auto_compensation_enabled) now fully managed via `config.json`
  - **Benefit**: Single source of truth, tracked by git, no manual file copying needed
  - **Documentation updated**: `docs/GPU_DEPLOYMENT.md` - removed all consist_state.json references
  - **Commit**: `463a9d8` - refactor: remove consist_state.json (migrated to config.json)
- **⚠️ Virtual Mode Warning** - Added safety check for misconfiguration
  - **Warning added**: `_load_persisted_state()` checks if consist has `virtual_mode=False`
  - **Message displayed**:
    ```
    ⚠️  WARNING: Consist {id} has virtual_mode=False
        → Speed commands will be sent to consist address {id} (DCC mode)
        → Locomotives may not respond unless CV19={id} is programmed
        → Set 'virtual_mode: true' in config.json consists.{id} for proper operation
    ```
  - **Benefit**: Prevents silent failures when locomotives don't respond (wrong address)
  - **Note**: Current config.json already has `virtual_mode: true` for consists 10 and 11 ✅
  - **Commit**: `fdbe2db` - feat: add warning for consist virtual_mode misconfiguration

### 2026-01-08 - 🐛 **SHIFT+KEY BUG FIX - DUAL CONTROLLER RESPONSE**
- **🐛 SHIFT+key only triggered one controller** - Critical keyboard shortcut regression
  - **Problem detected**:
    - SHIFT+7 should change speed on BOTH controllers (Consist 10 + Consist 11)
    - In reality only Controller #1 responded (Consist 10)
    - Controller #2 (Consist 11) never responded
    - Console logs showed Controller #1 triggering 3x times instead of 1x
  - **Root cause identified**:
    - Handler functions (`handleSpeedChange`, `handleDirectionChange`, `handleFunctionToggle`, `handleToggleVirtualMode`, `handleToggleAutoCompensation`, `showNotification`) were **NOT wrapped in useCallback**
    - On every render, React created NEW instances of the functions
    - ConsistController's `useEffect` depended on these handlers → re-run on every change
    - Multiple event listeners were added without cleanup → duplicate listeners
    - Controller #1 processed the event, triggering a re-render → new listener added → same event processed 3x
    - Controller #2's listener was corrupted by the continuous re-renders
  - **Solution applied**:
    - ✅ **web/src/App.jsx**: Wrapped all handlers in `useCallback` with proper dependencies
    - ✅ **web/src/hooks/useNotification.jsx**: Wrapped `showNotification` in `useCallback`
    - ✅ **web/src/components/ConsistController.jsx**: Removed debug console.log statements
  - **Functionality check**:
    - SHIFT+7 → Both controllers respond: "Controller #1 setting speed 70%" + "Controller #2 setting speed 70%"
    - SHIFT+backslash → Both controllers stop: "Controller #1 setting speed 0%" + "Controller #2 setting speed 0%"
    - Two notifications appear correctly (one per controller)
  - **Benefits**:
    - ✅ SHIFT shortcuts now work correctly on BOTH controllers simultaneously
    - ✅ No more duplicate event listeners
    - ✅ Cleaner re-render behavior (handlers stable across renders)
    - ✅ Consistent behavior with design intent
  - **Commit**: `8099b00` - fix: SHIFT+key now triggers both controllers correctly

### 2026-01-08 - 🐛 **TRACKING DAEMON RTSP RECONNECT FIX**
- **🐛 Tracking stops after long idle periods** - RTSP timeout breaks YOLO inference
  - **Problem detected**:
    - User opens the video feed, leaves it open for minutes/hours without starting any locomotive
    - When the locomotives start, YOLO tracking no longer works
    - No bounding box displayed, no speed sync
    - Debug toggle on/off does not help, tracking permanently dead
    - Video feed keeps working correctly (video visible)
  - **Root cause identified**:
    - **RTSP stream timeout** after a prolonged idle period (no activity)
    - `tracking_daemon.py` loop: `cap.read()` fails → log "Lost video connection" → `sleep(1)` → retry with the **same dead cap object**
    - Infinite loop trying to read from a disconnected VideoCapture object
    - **video_feed.py** HAS reconnect logic (releases cap + reconnects) → that is why video works
    - **tracking_daemon.py** did NOT have reconnect logic → tracking got stuck
  - **Solution applied**:
    - ✅ Import `reconnect_rtsp_stream()` from `tracking.rtsp_handler` (function already existing)
    - ✅ When `cap.read()` fails: close the old cap + create a new VideoCapture with `buffer=1`
    - ✅ Retry every 2s until RTSP responds (consistent with video_feed.py)
    - ✅ Log state changes: "Lost video connection, reconnecting..." → "Video connection restored"
  - **Behavior after the fix**:
    - Tracking daemon survives RTSP timeouts during long idle periods
    - YOLO inference resumes automatically when the stream reconnects
    - Bounding boxes + speed sync work normally after reconnect
    - Consistent behavior between video_feed.py and tracking_daemon.py
  - **Benefits**:
    - ✅ No more permanent tracking death after long idle
    - ✅ RTSP stream resilience (auto-reconnect every 2s)
    - ✅ YOLO inference resumes transparently after reconnect
    - ✅ Production reliability improvement (daemon survives network hiccups)
  - **File changed**: `backend/tracking_daemon.py` (6 lines: +3 import, +3 reconnect logic)
  - **Commit**: `c3d26b7` - fix: tracking daemon now reconnects RTSP on timeout

### 2026-01-08 - 🎚️ **CV PROFILES - GLOBAL TEST/NORMAL MODE TOGGLE**
- **🎚️ CV Profiles Feature** - One-click toggle between Test and Normal mode for ALL locomotives
  - **Problem**:
    - Loco 1 (ESU LokSound V4.0) and Loco 7 (Hornby TXS) do NOT have a "Momentum Off" function (F4)
    - Other locos (ESU LokPilot 5) have native F4 to bypass CV3/CV4 temporarily
    - Speed matching tests need CV3≈0, CV4≈0 (immediate response)
    - Daily use needs high CV3/CV4 (slow acceleration/deceleration like a real train)
    - Changing CVs manually via DecoderPro every time = a hassle
  - **Solution**: Global CV Profiles with a single toggle
    - **Hotkey T**: Global Test ↔ Normal mode toggle for ALL locomotives
    - **Header badge**: Flask icon (amber) for TEST / Check icon (green) for NORMAL
    - **Operations mode write**: CVs written while the locos run (no programming track)
    - **NO backup**: Config.json contains BOTH profiles (normal + testing always present)
  - **Configured CV Profiles** (6 active locomotives):
    ```json
    "cv_profiles": {
      "1": {"normal": {"cv3": 78, "cv4": 58}, "testing": {"cv3": 0, "cv4": 0}},
      "2": {"normal": {"cv3": 23, "cv4": 14}, "testing": {"cv3": 0, "cv4": 0}},
      "5": {"normal": {"cv3": 22, "cv4": 16}, "testing": {"cv3": 0, "cv4": 0}},
      "6": {"normal": {"cv3": 23, "cv4": 14}, "testing": {"cv3": 0, "cv4": 0}},
      "7": {"normal": {"cv3": 24, "cv4": 16}, "testing": {"cv3": 1, "cv4": 1}},
      "8": {"normal": {"cv3": 22, "cv4": 15}, "testing": {"cv3": 0, "cv4": 0}}
    },
    "test_mode": "normal"
    ```
  - **CV value notes**:
    - **Loco 1**: CV3=78, CV4=58 (very reactive motor, needs "braking" to match the others)
    - **Loco 7**: CV3=24, CV4=16 normal, **CV3=1, CV4=1 testing** (0,0 too abrupt vs loco 8)
    - **Other locos**: CV3=22-23, CV4=14-16 (ESU LokPilot 5 standard)
    - **Loco 4**: Not included (out of use, never used)
  - **User workflow**:
    1. Press **T** → Badge changes immediately (optimistic)
    2. Backend checks track power + short circuit (immediate error if off)
    3. Backend writes testing/normal CVs from config.json (**~1.2s total**, fire-and-forget + 100ms delays)
    4. Final notification confirms success (3s duration) or error with details
    5. Run the speed matching tests (slider responds instantly)
    6. **⚠️ IMPORTANT**: Press **T** again to return to normal mode **BEFORE** closing/deploying
  - **⚠️ CRITICAL: Deploy Consistency Rule**:
    - **PC deployment**: `z21-deploy` runs `git reset --hard` → **config.json overwritten**
    - **IF you forget to return to normal**: Locomotives have test CVs (0,0) but config says "normal"
    - **Consequence**: Mismatch between physical state and backend (trains respond instantly)
    - **Fix**: Press T twice (test → normal → test → normal) to realign
    - **Correct operating procedure**:
      1. Press T → TEST mode
      2. Run the speed matching
      3. **Press T → NORMAL mode** (restores the CVs)
      4. OK to close/deploy
  - **Optimizations implemented**:
    - ✅ **Fire-and-forget CV write**: Removed get_loco_info() + wait error loop → from 6s to ~1.2s
    - ✅ **NO backup file**: Config.json has both profiles → nothing to overwrite
    - ✅ **NO CV read**: Config.json is the SoT → zero read delay (~20s saved)
    - ✅ **Track power check**: Upfront validation → clear error if power is off
    - ✅ **Success/failure count**: Detailed message if some locos fail
    - ✅ **Dynamic notification duration**: Fixed hardcoded 2s CSS animation → respects the duration parameter
  - **Benefits**:
    - ✅ Uniform approach for ALL locomotives (no need to remember who has F4)
    - ✅ Very fast: ~1.2s instead of doing it by hand in DecoderPro
    - ✅ Works on Hornby TXS too (which will never have hardware Momentum Off)
    - ✅ Config.json tracked by git → versioned CV values
    - ✅ Zero cognitive load: press T, work, press T again, done
  - **Implementation**:
    - `config.json`: `cv_profiles` section + `test_mode` state persistence
    - Backend: `toggle_test_mode()` with track power validation + error handling
    - Backend endpoints: `/api/toggle-test-mode` (POST), `/api/test-mode` (GET)
    - Frontend: Hotkey T + clickable badge (flask/check icon) + rollback on error
    - Operations mode: CV3/CV4 written via `z21.write_cv_ops_mode()` fire-and-forget
  - **Files changed**:
    - `config.json`: Added cv_profiles + test_mode
    - `backend/z21_manager.py`: toggle_test_mode() method
    - `backend/main.py`: API endpoints
    - `scripts/z21.py`: Optimized write_cv_ops_mode() (fire-and-forget)
    - `web/src/App.jsx`: Hotkey T handler + badge
    - `web/src/components/Notification.jsx`: Dynamic animation duration fix
  - **Commit**: `2e4abda` - feat: CV Profiles - global Test/Normal mode toggle for all locomotives

---

## Recent Changelog (2025-12-28 → 2026-01-05)

### 2026-01-05 - 🚀 **YOLO v5 SQUARE MODEL + GATE DISPLAY FIXES**
- **🎯 YOLO v5 Square Model (640x640)** - CPU-optimized training completed
  - **mAP50: 0.931** (better than v4 rectangular 0.919!)
  - Training script: dual mode support via `RECTANGULAR` flag
  - Roboflow preprocessing: "Stretch to 640x640" (v5) vs "Fit within 1280x1280" (v4)
  - Auto-fetch latest Roboflow version (no hardcoded version number)
  - Deploy strategy: v5 (square) for Mac CPU, v4 (rectangular) for PC GPU future deployment
  - Model: `scripts/models/best.pt` → BiancAlice_v5 (now committed to git)
- **⚙️ YOLO Inference Size Configurable** - From hardcoded to config-driven
  - Added `yolo_imgsz: 640` to `config.json` under `tracking` section
  - `tracking_daemon.py`: loads and uses `self.yolo_imgsz` from config
  - `track_consist_yolo.py`: loads and uses `self.yolo_imgsz` from config
  - Easy switch: 640 (fast CPU) ↔ [640, 1152] (accurate GPU) without code changes
  - Notes field explains: "640 for square models (fast, CPU), [640, 1152] for rectangular models (accurate, GPU)"
- **🎨 Gate Display Fixes** - Correct colors finally visible
  - **ROOT CAUSE**: `gate_json_to_dict()` did not copy the `color` field from the config
  - **FIX**: Added `color` field to gate dict conversion (with yellow fallback)
  - **RGB→BGR**: `draw_gates_overlay()` now correctly converts `(R,G,B)` → `(B,G,R)` for OpenCV
  - **Color scheme**: Gate 1-2 Orange [255,165,0] (C11), Gate 3-4 Cyan [0,255,255] (C10)
  - Removed hardcoded `GATE_COLORS` array (now reads from config)
- **✨ Immediate Gate Rendering After ENTER** - No more disappearing gates!
  - **PROBLEM**: ENTER saved only to `marker_state.config['gates']`, `draw_gates_overlay()` read from `tracker.gates`
  - **SOLUTION**: `save_current_gate(tracker)` now updates BOTH:
    - `config['gates']` (JSON format for S save)
    - `tracker.gates` (dict format for immediate rendering)
  - Workflow: ENTER → gate visible immediately with the correct color ✅
  - Tracking: still needs a script restart + assign gate_ids in config.json
- **🎬 Pause Feedback Banner** - Visual confirmation for SPACE key
  - **Design**: Semi-transparent black overlay (70% opaque) + white text centered
  - **Size**: 300x80px banner at screen center
  - **Duration**: 2 seconds, then auto-disappears
  - **Text**: "PAUSED" or "RESUMED" (ASCII only, no emoji for OpenCV compatibility)
  - **Font**: `FONT_HERSHEY_SIMPLEX` with `thickness=4` for bold effect
  - Console log + visual feedback double confirmation
- **📐 Config.json Inline Array Formatting** - Improved readability
  - Arrays reformatted from multi-line to inline: `"center": [1227, 213]`
  - File size reduced: 130 lines → 96 lines (26% smaller)
  - Gate restoration: Gate 2 retrieved from `git show HEAD:config.json`
  - Renamed gates: G5→G3, G6→G4 per consistency
- **📝 Files Modified**:
  - `scripts/utils/3_train_yolo_colab.py` - RECTANGULAR flag + auto-version fetch
  - `scripts/track_consist_yolo.py` - gate colors + pause banner + immediate render + gate_json_to_dict fix
  - `backend/tracking_daemon.py` - load yolo_imgsz from config
  - `config.json` - yolo_imgsz parameter + inline arrays + gate color scheme

### 2026-01-05 (late) - 🎥 **RTSP BUFFER LAG FIX + CLI FUNCTION STATES FIX**
- **🎥 CRITICAL FIX: RTSP Stream Buffer Accumulation** - Video feed no longer lags 20+ seconds
  - **Problem**: Video feed and gate tracking accumulated progressive lag over time
    - Initial: 3-4s delay, After 10+ min: 20+ seconds delay
    - Impact: Gate crossing detection missed locomotives (daemon saw them 20s late)
  - **Root Cause**: Default OpenCV buffer accumulates frames indefinitely
    - Camera: 15 FPS constant, Processing: ~14.9 FPS average
    - Buffer growth: ~1 frame per 10 seconds → 600 frames after 10 minutes
  - **Solution**: `cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)` on all RTSP streams
    - Always reads freshest frame available
    - Adaptive: fast systems (PC GPU) read most frames, slow systems (Mac CPU) skip old ones
    - Benefits both real-time tracking AND video feed visualization
  - **Files Modified**:
    - `backend/video_feed.py` - Added buffer=1 at init + reconnect (2 locations)
    - `backend/tracking_daemon.py` - Added buffer=1 at init
    - `scripts/track_consist_yolo.py` - Added buffer=1 at init
  - **Result**: Gate crossing detection now real-time, locomotives no longer miss gates
- **🎛️ FIX: CLI Function States for Locomotives in Consists** - Functions display correctly
  - **Problem**: Launching with loco 7 or switching to it showed all functions OFF
    - Applies to all locos in consists (1, 5, 7, 8)
    - Functions were active on decoder but not synced to display
  - **Root Cause**: String matching bug in `_sync_function_states()` (line 516)
    - Old: `if "CONSIST" in self.all_addresses.get(self.address, "")`
    - Loco 7 name: "E656 239 (Rivarossi HR2966S) [IN CONSIST 11]" contains "CONSIST"
    - Entered consist branch, tried to find address 7 in `self.consists`, failed, returned without sync
  - **Solution**: Changed to dict membership check
    - New: `if self.address in self.consists`
    - Precise: only matches actual consist addresses (10, 11)
    - Loco addresses (1, 5, 7, 8) correctly query directly
  - **DCC Architecture Note**: Functions are properties of individual locomotives, not consists
    - Consists only control speed/direction (CV19 in DCC mode)
    - Function states always read from locomotive decoders
  - **Files Modified**:
    - `scripts/z21_controller.py` - Fixed `_sync_function_states()` check
  - **Result**: Function states now display correctly for all locomotives, in consist or standalone
- **📊 Commits**:
  - `a5cdecc` - fix: RTSP stream buffer lag (CAP_PROP_BUFFERSIZE = 1)
  - `19a539a` - fix: CLI function state sync for locomotives in consists

### 2026-01-03 (evening) - ♻️ **REFACTOR: Centralized Config Loading**
- **🎯 Goal**: Eliminate config loading duplication (~6 files with json.load/dump)
- **✅ Config Loader Module**: `backend/config_loader.py` created
  - `load_config()`: loads config.json + merges config.local.json (gitignored)
  - `save_config()`: saves ONLY config.json (never config.local.json)
  - `get_config_path()`: centralized path
  - Deep merge algorithm for recursive override
  - Priority: config.local.json > config.json
- **✅ Refactored Files** (7 total):
  - `backend/main.py` - API endpoints (~12 load_config calls)
  - `backend/tracking_daemon.py` - daemon startup + gate config
  - `backend/video_feed.py` - video overlay + FPS settings
  - `backend/z21_manager.py` - persisted state load/save
  - `backend/roster_loader.py` - consist loader
  - `scripts/track_consist_yolo.py` - standalone script with wrapper
  - `.gitignore` - added config.local.json
- **✅ Benefits**:
  - Single source of truth for config loading
  - Machine-specific settings (PC debug mode) without git conflicts
  - DRY principle - zero code duplication
  - Consistent error handling
  - First-load log (prints only 1 time, no spam from 18 calls)
- **📄 Config.local.json Support**: Machine-specific override
  - Example file: `config.local.json.example` with instructions
  - Gitignored (never committed)
  - Use case: `debug.enabled: true` on PC, `false` on Mac
- **📊 Testing**:
  - ✅ Config loading verified (Mac)
  - ✅ Override functionality tested
  - ✅ Git ignore verified
  - ✅ All syntax checks passed
- **📦 Commits**:
  - `132ad18` - refactor: centralized config loading
  - `93376c5` - config: disable debug mode for production (debug.enabled: true→false)
  - Merged develop→main→pushed both

### 2026-01-03 (night) - 🔧 **PHASE 6 ENHANCEMENTS: Virtual/DCC Mode + CV19 Management**
- **✅ Virtual/DCC Mode Selection** - Consist form with mode selection
  - Radio buttons: Virtual Mode (default) vs DCC Mode
  - Virtual Mode: CV19=0, software consist control (safe default)
  - DCC Mode: CV19=consist_address, hardware consist (writes CV)
  - Dynamic warning when DCC Mode is selected
  - Form context-aware: "Creating in" vs "Switching to" for edit
- **✅ Complete CV19 Management** - Backend handles CV19 automatically
  - **POST /api/consists**: writes CV19 based on virtual_mode parameter
  - **PUT /api/consists**: detects mode change and writes CV19 accordingly
  - **DELETE /api/consists**: writes CV19=0 if consist is in DCC mode
  - Reload consist_data after every CRUD before broadcast
- **✅ Delete Modal with CV19 Warning** - Smart confirmation
  - DCC Mode: amber warning "⚠️ Will write CV19=0 to both locomotives"
  - Virtual Mode: generic message "permanently remove from configuration"
  - Dual button: Cancel (grey) + Delete (red)
  - Z-index 100/110 for correct overlay
- **✅ WebSocket Real-Time Sync** - Auto-refresh after CRUD
  - Broadcast `initial_state` after create/update/delete
  - Frontend receives update → dropdowns refresh automatically
  - Multi-device sync: changes from one device update all
- **🛡️ Tracking Daemon Improvements** - Robust error handling
  - Skip consists without `gate_ids` (software-only Virtual Consist)
  - Skip consists with locomotives not trained in YOLO (graceful degradation)
  - Clear warning: "Trained locomotives: [1, 5, 7, 8]"
  - System never crashes, whatever configuration the user creates
- **🎨 UI Polish** - Header refinements
  - Status indicators: removed box background, content only
  - Track Power indicator: `w-4` instead of `w-7` (compact spacing)
  - Reload Roster: icon only (consistent with Add Controller, Consist Manager)
- **🖥️ Deploy Scripts Improvements** - Remote control of PC production
  - **z21-stop.bat** (NEW): kills backend Python processes via `taskkill`
  - **z21-deploy.bat** (MODIFIED): does NOT start the backend automatically
  - Workflow: `z21-deploy` → `z21-backend` manually → `z21-stop` when needed
  - SSH-friendly: full control from Mac, logs visible
- **📊 Testing & Deployment**:
  - ✅ Consist 12 created/tested/deleted (Virtual Mode without gates)
  - ✅ CV19 write verified for all mode changes
  - ✅ Dropdowns updated automatically after CRUD
  - ✅ Tracking daemon skip non-trained locos (no crash)
  - ✅ Merge develop→main completed
  - ✅ Push GitHub main branch
  - ✅ Deploy PC Windows production (GPU) - backend fully working
- **📁 Files Modified**:
  - Backend: `main.py` (+407/-43 lines), `tracking_daemon.py` (+48/-10)
  - Frontend: `ConsistForm.jsx` (+68 lines mode selection), `ConsistManagerModal.jsx` (+50 modal)
  - Frontend: `App.jsx` (header UI polish)
  - Scripts PC: `z21-stop.bat` (NEW), `z21-deploy.bat` (UPDATED)
- **🎯 Status**: Phase 6 complete and deployment live on both Mac (dev) and PC (production)

### 2026-01-03 (evening) - 🎉 **PHASE 6: CONSIST MANAGER UI - COMPLETED**
- **✅ Phase 6A: Mobile Header Refactor** - Responsive hamburger menu
  - MobileMenu component with slide-in animation (300ms ease-out)
  - Hamburger button mobile-only (<768px)
  - Desktop keeps inline layout with a "⚙️ Consists" button
  - Menu items: Consist Manager, Add Controller, Reload Roster, Wake Lock
- **✅ Phase 6B: Backend CRUD API** - Consist management endpoints
  - **GET `/api/consists`**: returns consists + gates + tracking_assignments + reference_locos
  - **POST `/api/consists`**: creates a new consist with reference/adjust config
  - **PUT `/api/consists/{address}`**: updates existing consist
  - **DELETE `/api/consists/{address}`**: deletes consist from config.json + reference_locos
  - **POST `/api/restart-daemon`**: restarts tracking daemon to reload config
  - Automatic save to `config.json` (tracking_assignments + reference_locos)
- **✅ Phase 6B: Frontend Components** - Complete consist manager UI
  - **ConsistManagerModal.jsx**: modal overlay with backdrop, load/create/edit/delete consists
  - **ConsistCard.jsx**: display consist with colored Reference/Adjust badges
  - **ConsistForm.jsx**: form create/edit with radio buttons "Reference Locomotive"
  - Integration App.jsx: replaced placeholder with the real component
- **🎯 Reference/Adjust Strategy FIX**: Physical Lead/Rear ≠ Reference/Adjust speed matching
  - **Decoupled logic**: Lead/Rear = physical position, Reference/Adjust = speed matching role
  - **config.json**: `reference_locos` section with consist → reference/adjust addresses mapping
  - **UI badges**: green "Reference" (never touched), amber "Adjust" (to be compensated)
  - **Default**: Rear = Reference (stable decoder), Lead = Adjust
  - **Example C11**: Lead=7 (Hornby, Adjust), Rear=8 (ESU, Reference)
- **📊 Implemented Features**:
  - View: consist list with locomotives, gates, Virtual Mode status
  - Create: new consist with lead/rear/gates/reference selection
  - Edit: edit existing consist (address locked)
  - Delete: removal with confirmation + reference_locos cleanup
  - Auto daemon restart after every CRUD operation
  - Form validation: address required, lead≠rear, valid number
- **📁 Files Created/Modified**:
  - Backend: `main.py` (+168 lines API endpoints)
  - Frontend: `ConsistManagerModal.jsx` (NEW - 218 lines)
  - Frontend: `ConsistCard.jsx` (NEW - 152 lines)
  - Frontend: `ConsistForm.jsx` (NEW - 260 lines)
  - Frontend: `MobileMenu.jsx` (NEW - 82 lines)
  - Frontend: `App.jsx` (+5 lines import/integration)
  - CSS: `index.css` (+18 lines slide-in animation)
- **🎯 Next**: Testing Mac → Merge develop→main → Push → Deploy PC production

### 2026-01-03 (late afternoon) - 📚 **DOCUMENTATION REFACTOR: CLAUDE.md Reduction**
- **🎯 Goal**: Reduce CLAUDE.md by moving large sections into the docs/ folder
  - File too heavy (2066 lines), hard to navigate
  - Adopted strategy: specialized docs/ files with links from CLAUDE.md
- **📝 docs/ files created**:
  - **docs/CONSIST_ROSTER.md** (93 lines) - Consist 10/11 + complete roster of 7 locomotives
  - **docs/WEB_DASHBOARD.md** (488 lines) - Technology stack, features, development workflow
  - **docs/COMPUTER_VISION.md** (995 lines) - YOLO tracking system, gate detection, Virtual Mode
  - **docs/CONFIG_REFACTOR.md** (280 lines) - Technical doc refactoring config.json (2026-01-03)
- **✂️ CLAUDE.md reduced**:
  - **"Consist Configuration & Locomotive Roster" section**: 93 lines → 9-line summary + link
  - **"Web Dashboard" section**: 488 lines → 26-line summary + link
  - **"Computer Vision Tracking System" section**: 995 lines → 34-line summary + link
- **📊 Result**:
  - **Original lines**: 2066
  - **Final lines**: 643
  - **Total reduction**: 1423 lines (-68.9%)
  - **Total extracted into docs/**: 1856 lines (4 files)
- **✅ Benefits**:
  - CLAUDE.md is now a concise index with overview + links
  - Specialized documentation easier to navigate
  - Same strategy used for Z21_PROTOCOL.md, JMRI_INTEGRATION.md, etc.
  - Complete index in the "📚 Extended Documentation" section

### 2026-01-03 - 🎉 **MILESTONE: Phase 4 FULLY COMPLETED + GPU Deployment LIVE**
- **✅ Task 4.1 COMPLETED**: Video Performance Optimization
  - Frame queue sharing architecture tested and verified
  - Video NO LONGER freezes during Δt calculation
  - Performance confirmed: smooth video feed with gate crossing detection
- **✅ Task 4.2 COMPLETED**: Generic Gate Tracking Refactor
  - Multi-consist support via config.json completed
  - `consist_data` dict replaces all hardcoded variables
  - Generic `_update_gate_timing()` works for ANY consist
  - System now fully config-driven
- **✅ Phase 4B COMPLETED**: Virtual Consist Mode
  - Automatic CV19 toggle implemented (DCC ↔ Virtual Mode)
  - Speed compensation with Δt feedback from gate timing working
  - UI toggle in ConsistController with status indicators
  - Auto-compensation enable/disable implemented
  - Backend: z21_manager.py with enable/disable_virtual_mode()
  - WebSocket: toggle_virtual_mode + toggle_auto_compensation messages
  - Persist state: consist_state.json
- **🖥️ GPU Deployment LIVE**: PC Windows production deployment
  - ✅ SSH passwordless configured
  - ✅ Python + CUDA environment setup completed
  - ✅ Repository cloned + dependencies installed
  - ✅ Tailscale Serve configured (https://hostname.tailXXXXXX.ts.net)
  - ✅ Backend running in production mode (port 8000)
  - ✅ Frontend build served by FastAPI (conditional serving)
  - ✅ YOLO tracking on GPU (CPU usage reduced 800% → ~100%)
  - ✅ Deployment script `z21-deploy` working
  - ✅ Tested and verified: system fully operational

### 2025-12-30 (evening)
- **🎯 Phase 4: Gate Timing Detection COMPLETED**: Cross-gate timing implemented for Consist 11
  - Gate 1 position updated (moved 80px higher)
  - Critical Δt calculation fix with "fresh timestamps" logic
  - Session summary on quit (duration, frames, gate crossings, stats)
  - Optimized console logging (reduced noise)
- **🎨 OpenCV color fixes**: Readability problems solved
  - ⚠️ **RULE**: OpenCV does NOT support Unicode/emoji - ASCII only
  - Loco 8 colors fixed (bright red)
  - Δt waiting text: white for readability
- **🎯 Next: Phase 4B - Virtual Consist Mode** (planned 2025-12-31)

### 2025-12-31 (YOLO Integration - Phase 4 Complete)
- **🚀 Integrated Tracking Daemon**: Headless YOLO + WebSocket broadcast
  - `backend/tracking_daemon.py` - YOLO inference, gate timing, cross-gate Δt
  - Auto-reconnect WebSocket (exponential backoff 2s→30s)
  - Tracking keeps running offline, reconnects automatically
- **🎥 Video Feed with Overlay**: MJPEG stream + gate markers + Δt panel
  - `backend/video_feed.py` - RTSP→MJPEG, draw gates + Δt stats
  - Δt panel always visible (even "Waiting...")
  - YOLO dots removed (unmanageable RTSP delay)
- **📊 Frontend Δt Stats**: React component + WebSocket sync
  - VideoFeedPanel.jsx collapsible (closed by default)
  - Prevent useless re-renders (check value changed)
- **⚙️ Timing Thresholds Updated**: |Δt| < 1.0s SYNCED, 1.0-2.0s WARNING, >2.0s CRITICAL
  - Updated daemon, yolo track, frontend
- **🔧 Cross-Gate Logic Fix**: Original logic restored identically
  - 4 detection points all cross-gate (L7@G1-L8@G2, L7@G2-L8@G1)
  - Removed redundant `< 5.0s` check
  - Fresh timestamp check: `> self.last_delta_t_time`
- **📁 Centralized Camera Config**: `camera_config.json` at project root
  - `scripts/camera_utils.py` shared loader
  - All scripts updated (tracking, video feed, utilities)
  - README_CAMERA.md setup instructions
- **🔄 z21 Alias Updated**: 3 iTerm2 tabs (backend + frontend + daemon)
- **⚠️ Performance Issue**: Daemon much slower than track_consist_yolo.py standalone
  - Detection every 5 laps vs every lap (yolo track)
  - 10+ seconds delay vs immediate
  - To investigate: WebSocket overhead, frame rate, RTSP buffering
- **🎯 Status**: MVP tracking integrated but performance not acceptable - needs optimization

### 2025-12-31 (evening) - 🎯 **CRITICAL PERFORMANCE FIX**
- **🐛 ROOT CAUSE IDENTIFIED**: Double daemon in conflict!
  - **Problem**: The `z21` alias launched a manual daemon + TrackingManager launched an auto daemon
  - **Conflict**: TWO processes read the same RTSP camera + concurrent YOLO inference
  - **Symptoms**: Missed detections, 10+ second lag, wrong/alternating Δt values
- **✅ SOLUTION**: Removed daemon from the `z21` alias
  - Alias updated: only 2 tabs (backend + frontend)
  - TrackingManager handles the daemon automatically (start/stop with 10s cooldown)
  - No manual daemon needed
- **🚀 RESULT**: Perfect performance restored!
  - Detection **every lap** (no longer every 5 laps)
  - Δt **immediate** (no longer a 10+ second delay)
  - Values **correct** (0.156s, 0.309s SYNCED)
  - Cooldown working (daemon auto-killed after 10s stop)
- **📝 Files modified**:
  - `~/.bash_aliases` - `z21()` function updated (removed 3rd tracking tab)
  - `web/src/components/VideoFeedPanel.jsx` - Video aspect ratio fix (`objectFit: contain`)

### 2026-01-01 (evening - late) - 📋 **PHASE 4D PLANNING: Generic Gate Tracking Refactor**
- **🎯 Goal**: Document the refactoring needed for config-driven multi-consist support
  - Gate tracking currently hardcoded for Consist 11 (8+ `self.c11_*` variables)
  - `gate_config.json` already has the correct structure (`tracking_assignments`)
  - Daemon code does not use this structure → refactor needed
- **📝 Plan file updated**: Phase 4D complete section
  - Refactored architecture: `self.consist_data` dict instead of hardcoded variables
  - Generic `_update_gate_timing(consist_id, lead_pos, rear_pos)` method for ANY consist
  - Dynamic loop over configured consists (no more hardcoding)
  - 7 implementation steps documented
- **📋 CLAUDE.md updated**: Roadmap clarified
  - Task 4.1: Video Performance (frame queue) 🧪 IN TEST
  - Task 4.2: Generic Refactor 📋 BLOCKED BY 4.1
  - Phase 4B/4C: BLOCKED until Task 4.1 and 4.2 are completed
- **⏭️ Next**: Test video lag fix (Task 4.1), then proceed with the refactor (Task 4.2)
- **Estimate**: ~2-3 hours to implement Task 4.2 after tests pass

### 2026-01-01 (evening) - 🎯 **CRITICAL VIDEO LAG FIX**
- **🐛 ROOT CAUSE IDENTIFIED**: Dual VideoCapture RTSP contention
  - **Problem**: 1s+ video freeze when both locos cross a gate (Δt calculation)
  - **Cause**: `tracking_daemon.py` + `video_feed.py` both with `cv2.VideoCapture(RTSP_URL)` on the same stream
  - **Contention**: Tapo camera serves 2 concurrent clients → buffering → unacceptable lag
- **✅ SOLUTION**: Frame Queue Sharing (asyncio.Queue)
  - **Architecture BEFORE**: Daemon (subprocess) + Video Feed → 2 separate VideoCaptures ❌
  - **Architecture AFTER**: Daemon (asyncio.Task) → single VideoCapture → frame queue → Video Feed ✅
  - **TrackingManager Refactor**: From subprocess to in-process asyncio.Task for shared memory
  - **Daemon**: `asyncio.Queue(maxsize=2)` + `queue.put_nowait(frame.copy())` after YOLO
  - **Video Feed**: Removed VideoCapture, converted to async generator, reads from queue with 2s timeout
- **🚀 BENEFITS**:
  - ✅ Zero RTSP contention (single VideoCapture)
  - ✅ Frame read once, used twice (efficient)
  - ✅ Video feed reads from memory queue (not RTSP) → no lag
  - ✅ Backpressure: queue full → skip frame (no lag accumulation)
  - ✅ Immediate startup (no process fork, direct frame_queue access)
- **📊 SUBPROCESS vs ASYNCIO.TASK**:
  - **Subprocess**: separate memory, IPC overhead 5-10ms/frame, crash isolation
  - **Asyncio.Task**: shared memory, zero overhead, GIL not a problem (YOLO/OpenCV release the GIL)
  - **Choice**: asyncio.Task perfect for frame sharing (key requirement)
- **📝 Files modified**:
  - `backend/tracking_daemon.py` - Added `asyncio.Queue(maxsize=2)`, push frame after YOLO
  - `backend/video_feed.py` - Removed VideoCapture, converted to async generator, reads from queue
  - `backend/main.py` - Wire `daemon.frame_queue` to video_feed endpoint, imports cv2/numpy
  - `backend/tracking_manager.py` - From subprocess to asyncio.Task (in-process daemon)
- **🧪 TESTING**: Video does NOT freeze during Δt calculation, only 1 active RTSP connection

### 2026-01-01 (afternoon) - 🔧 **STANDALONE SCRIPT ALIGNMENT**
- **🎯 Aligning yolo track with daemon**: Centralized Δt calculation
  - **Problem**: Standalone had 4 inline Δt calculations (race conditions, multiple values per frame)
  - **Solution**: Refactor to exactly match the daemon architecture
  - **4 detection points**: save ONLY timestamps (no inline calculations)
  - **Centralized function**: `calculate_delta_t_centralized()` - 2 cross-gate checks (not 4!)
  - **Spam reduction**: throttling warnings (Δ>1s or 5s) with `last_ignored_delta_t1/2`
  - **max_delta_t threshold**: 15s loaded from gate_config.json (consistent with daemon)
- **✅ BENEFITS**:
  - Eliminates race conditions (no more mixed timestamps from different laps)
  - Only one Δt calculation per frame (not 4 conflicting ones)
  - Exact behaviour parity between daemon/standalone
  - Correct filtering of impossible values (±19s now ignored)
- **📝 Files modified**:
  - `scripts/track_consist_yolo.py` - Centralized calculation + spam reduction (+86 lines, -64 inline)

### 2025-12-31 (late evening) - ⚙️ **THRESHOLD CENTRALIZATION**
- **🎯 Problem identified**: Timing thresholds hardcoded in 4 different places
  - `backend/tracking_daemon.py` - thresholds for daemon status calculation
  - `scripts/track_consist_yolo.py` - thresholds for standalone script
  - `web/src/components/DeltaTStatsPanel.jsx` - thresholds for React UI
  - `backend/main.py` - thresholds for video overlay callback ← **BUG discovered last!**
- **✅ SOLUTION**: Single source of truth in `gate_config.json`
  - Added `timing_thresholds: {normal: 1.0, warning: 2.0}` section to the config
  - Backend/daemon/script: load from file at startup
  - Frontend: receives thresholds via WebSocket from the daemon
  - Video overlay: uses thresholds loaded at backend startup
- **🔧 Constants refactor**: Defaults centralized in `backend/main.py`
  - `DEFAULT_TIMING_THRESHOLDS` - fallback if gate_config.json is missing
  - `DEFAULT_CONTROLLER` - empty controller template
  - Robust Path pattern: `Path(__file__).parent.parent / 'gate_config.json'`
- **🎯 Tracking Finding**: Works ALWAYS (independent of DCC/Virtual Mode)
  - DCC Mode (CV19 = 11): Δt monitoring active, speed compensation **disabled**
  - Virtual Mode (CV19 = 0): Δt monitoring active, speed compensation **enabled**
  - CV19 toggle tested: values return to 11 correctly
- **📝 UI Decision**: Label "Speed compensation enabled/disabled"
  - Clear to the user: enabled = corrections active, disabled = monitoring only
  - Icon: **`fa-gauge-high`** (speedometer - perfect railway theme)
  - To be implemented in Phase 4B together with Virtual Mode auto-compensation
- **📝 Files modified**:
  - `backend/main.py` - Thresholds loading + constants refactor
  - `gate_config.json` - Added `timing_thresholds` section
  - All 4 components now use the same config → zero duplication!

### 2025-12-30 (afternoon)
- **🎯 Milestone distance-based tracking**: Complete work preserved
  - Commit: `810404b` - "milestone: distance-based tracking v1 (complete)"
  - C11: 217 samples (15.4% co-visibility)
  - Conclusion: works for C11, NOT for C10
- **♻️ Co-visibility tracking refactor**: Strategic pivot from distance to timing
  - Removed distance calculation (-170 lines)
  - Added co-visibility counters (+54 lines)
  - Net: -116 lines, lighter code
- **🎯 Timing-based Strategy REVISED: Co-Presence Timing**
  - **C11**: 2 shared rectangular gates (both locos cross both)
  - Δt = timestamp_loco7 - timestamp_loco8
  - Goal: Δt ≈ 0 (nearly simultaneous passage)
- **⚙️ Reference Loco Strategy** (CRITICAL for Auto CV Adjust)
  - Reference: Loco 8 (stable ESU) - NEVER touch
  - Adjust: Loco 7 (unstable Hornby) - always adjust

### 2025-12-30 (evening)
- **🎯 Phase 4: Gate Timing Detection COMPLETED**: Cross-gate timing implemented for C11
  - Gate 1 position updated: Y 293→213 (moved 80px higher)
  - **Critical Δt fix**: "Fresh timestamps" logic - calculates only with timestamps after the last Δt
  - Session summary on quit: duration, frames, crossing count, last Δt
  - Immediate logs commented out (only periodic summary + 🚪 crossing logs active)
- **🎨 OpenCV color fixes**: Readability problems solved
  - **Rule**: cv2.putText() does NOT support Unicode/emoji - ASCII only
  - Loco 8 marker: blue→bright red (0,0,255 BGR)
  - Δt waiting text: grey→white for readability
- **📦 Gate Config JSON Integration COMPLETED**: Complete data-driven system
  - Removed hardcoded GATE_1/GATE_2, replaced with `self.gates[1]` and `self.gates[2]`
  - Interactive editing: drag & drop, resize 10px, rotation, save with S
  - Pause mode fix: UI always active (P, M, C work)
  - Gate selection fix: click→edit existing gates
  - Save warnings: no auto-save on quit (console log only)
- **✅ Strategic Decision: 2 mandatory gates for EVERY consist**
  - Standardized approach (Option A): co-presence timing + cross-validation
  - C11: already implemented with 2 gates (G1, G2)
  - C10: will use the same approach (gate_ids: [3, 4] to be configured)
  - Advantages: frequent check, robust, uniform code

### 2026-01-02
- **🖥️ GPU Deployment Guide COMPLETED**: Complete Windows deployment documentation
  - Passwordless SSH setup on Windows PC (OpenSSH Server)
  - Configuration for administrator users (`C:\ProgramData\ssh\administrators_authorized_keys`)
  - Network setup: local IP + Tailscale Serve
  - Python + CUDA Toolkit installation guide
  - PowerShell functions: `z21-backend`, `z21-deploy`
  - Git branch strategy: develop (Mac) vs main (PC production)
- **✅ Production Mode Backend**: Conditional frontend serving implemented
  - `backend/main.py`: StaticFiles mount if `web/dist/` exists
  - Development mode (Mac): Vite HMR port 5173, dist/ does NOT exist
  - Production mode (PC): `npm run build` generates dist/, FastAPI serves everything on port 8000
  - Automatic mode detection with console output
  - Route `/` reserved for frontend, API on `/api/status`
- **🔑 Windows PC SSH Setup COMPLETED** (live session):
  - OpenSSH Server installed via Settings GUI
  - Service configured for automatic startup
  - Passwordless SSH working: Mac → PC without a password
  - `administrators_authorized_keys` permissions fix for admin users
  - Connection test: ✅ `ssh user@192.168.1.3` without a password
- **📄 Guide accessible via Tailscale**:
  - File copied to `web/public/GPU_DEPLOYMENT.md`
  - HTML wrapper with markdown rendering: `GPU_DEPLOYMENT.html`
  - Access: `https://hostname.tailXXXXXX.ts.net/GPU_DEPLOYMENT.html`
- **🎯 Status GPU Deployment**: Step 1 (SSH) completed, the rest planned
  - ✅ Step 1: SSH passwordless - COMPLETED
  - ⏳ Step 2: Network/Tailscale (optional, local IP already works)
  - ⏳ Step 3: Python + CUDA installation
  - ⏳ Step 4: Clone repository + dependencies
  - ⏳ Step 5: Production deployment with `z21-deploy`
- **♻️ REFACTOR CONFIG NAMING**: `gate_config.json` → `config.json`
  - More generic name (it contains gates, FPS, thresholds, debug, reference locos, etc.)
  - **Replaced** throughout the project:
    - `GATE_CONFIG_PATH` → `CONFIG_PATH`
    - `load_gate_config()` → `load_config()`
    - `save_gate_config()` → `save_config()`
    - `gate_config` variable → `config`
  - **Files modified**: 5 Python (backend + scripts) + 1 rename (88% similarity)
  - Commit: `28835b0` - "refactor: rename gate_config.json → config.json + debug mode"
- **🔇 DEBUG Mode IMPLEMENTED**: Smart console logging
  - Flag `debug.enabled` in `config.json` (default: false)
  - **ALWAYS visible** (debug=false): startup, gate crossing (🚦🚪), warnings (⚠️), mode changes (🔄⏸️)
  - **Suppressed** (debug=false): YOLO pause/resume verbose (🔇🔊)
  - **Files modified**: `backend/tracking_daemon.py` + `config.json`
  - Goal: clean logs for production, verbose only when needed

### 2026-01-03
- **♻️ COMPLETE CONFIG.JSON REFACTOR**: Structure reorganized for greater clarity
  - **Problem identified**: Fragmented and disorganized configuration
    - Gates at the top (less important)
    - `tracking_assignments` held consists but `reference_locos` was separate
    - Debug at the bottom (it should be a priority)
    - Mix of `_comment` and `notes` (inconsistent)
  - **New hierarchical structure**:
    ```json
    {
      "debug": { ... },           // TOP: priorità massima
      "consists": {               // Consolidato (ex tracking_assignments + reference_locos)
        "10": {
          "name": "...",
          "lead_address": 1,
          "rear_address": 5,
          "gate_ids": [3, 4],
          "virtual_mode": true,
          "auto_compensation_enabled": true,
          "reference": {          // Integrato dentro ogni consist
            "loco": 5,
            "adjust": 1,
            "notes": "..."
          },
          "notes": "..."
        }
      },
      "gates": [ ... ],           // Infrastructure
      "tracking": {               // Grouped settings
        "fps": { ... },
        "timing_thresholds": { ... }
      }
    }
    ```
  - **Path changes** (all files updated):
    - `config['tracking_assignments']` → `config['consists']`
    - `config['reference_locos'][id]` → `config['consists'][id]['reference']`
    - `config['timing_thresholds']` → `config['tracking']['timing_thresholds']`
    - `config['tracking_fps']` → `config['tracking']['fps']`
  - **Files modified** (7 total):
    - `config.json` - structure reorganized
    - `backend/main.py` - all API endpoints updated
    - `backend/roster_loader.py` - load_consists_from_config()
    - `backend/z21_manager.py` - _load_persisted_state() + _save_persisted_state()
    - `backend/tracking_daemon.py` - config loading + reference_locos extraction
    - `backend/video_feed.py` - FPS loading
    - `scripts/track_consist_yolo.py` - standalone script
  - **Advantages**:
    - ✅ Logical order: debug → consists → gates → tracking
    - ✅ Consolidation: reference inside each consist (no more fragmentation)
    - ✅ Semantic grouping: fps + timing_thresholds under "tracking"
    - ✅ Consistent naming: only "notes" (`_comment` removed)
    - ✅ Zero backward compatibility code (config.json in git, synced to PC)
  - **Decision**: NO backward compatibility (config in git and synced to PC)

### 2025-12-30 (morning)
- **🚂 YOLO Training v3 completed**: Custom model for 4 locomotives
  - Dataset: 137 images, 4-minute training on Colab GPU
  - mAP50 = 80.7% accuracy ✅
  - Model deployed: `BiancAlice_v3.pt`
  - Classes: 1_Gr675_017, 5_D645_014, 7_E656_239, 8_E444_056
- **⚠️ CRITICAL**: DCC address (CV1) as class prefix
  - NEVER change CV1 after YOLO training (it breaks everything)
- **📹 Complete YOLO Workflow**: End-to-end pipeline implemented
- **🎯 YOLO Tracking Test Completed**: All 4 locomotives detected ✅
  - Confidence scores: 0.60-0.92
  - Distance measurement: 909.7px average (30 samples)
- **📐 Calibration Decision**: Use pixels directly (no cm conversion)
  - Wide-angle camera with fish-eye distortion
  - Pixel/cm varies with distance
- **✅ SOLUTION: Homography Perspective Correction**
  - Corrected frame: 600x1200px
  - Constant scale: 6 px/cm everywhere
  - Test completed: correction verified

### 2025-12-29 (evening)
- **✅ Phase 2: CV Operations Mode - COMPLETED**
  - CV WRITE implemented and tested ✅
  - CV READ implemented (works with ESU only) ✅
- **🚀 Decision: Adopt YOLO Object Detection**
  - Pure motion detection not sufficient
  - Complete YOLO training process planned

### 2025-12-29 (morning)
- **🎛️ Scalable UI (Phase 1)**: Dynamic controllers implemented
  - [+] button to add a controller
  - Removable controllers, support for N panels
- **🔄 Multi-Device Sync via WebSocket**: Real-time synchronization
- **🐛 Fix WebSocket race condition** (CRITICAL)
  - Solution: 50ms delay between broadcasts
- **⚡ Performance optimizations**: Fix hover lag and scroll glitch

### 2025-12-28
- **🎨 Function button styling refinement**
- **🔴 Color-coded dot indicators**
- **🐛 Safari Mac animation bug FIXED**
  - Root cause: shadow/animation removal from transition-all elements

---

## Recent Changelog (2025-12-25 → 2025-12-27)

### 2025-12-27
- **🔧 E444 056 Decoder Replacement**: ESU LokPilot 5 DCC
- **📝 E656 182 Address Change**: Address 3 → 2

### 2025-12-26 (Boxing Day)
- **🎯 Mobile overflow FIXED**: Definitive dropdown fix
- **✅ Tailscale Serve confirmed permanent**

### 2025-12-25 (Christmas) 🎄
- **Z21 Health Monitoring implemented**
- **Header UI improved**: Font Awesome icons
- **Tailscale HTTPS support**: Dashboard accessible via Tailscale
- **Favicon updated**: Train icon

---

## Failed Experiments Archive

### Phase 3 Experiments (2025-12-29 evening) - SUSPENDED

**Status**: ❌ **Phase 3 SUSPENDED** - pure motion detection approach not feasible

#### Hardware Setup Tested
- **Camera**: Tapo IP camera (192.168.1.4:554/stream2 - 720P)
- **Connection**: RTSP stream via OpenCV (cv2.VideoCapture)
- **Snapshot test**: ✅ Working, layout visible

#### Camera Setup and Perspective

**Camera position**: Short side of the layout (side view, NOT top-down)

**Frame orientation**:
- **BOTTOM of the frame** (bottom, high y) = CLOSE to the camera (foreground)
- **TOP of the frame** (top, low y) = FAR from the camera (background, ~2 meters)

**⚠️ CRITICAL PROBLEM: Perspective Distortion**

A constant physical distance on the layout does NOT correspond to constant pixels:
```
Frame Y=0 (top)    → Lontano dalla camera → 50cm físico = ~500px
          ↓
          ↓ 2 metri profondità
          ↓
Frame Y=720 (bottom) → Vicino alla camera → 50cm físico = ~800px
```

**Consequences**:
- **Pixel measurements NOT reliable** for physical distance without perspective correction
- Locomotives at different frame heights have different px/cm scales
- 909px baseline first test vs 1007px second test could depend on depth in the frame, NOT on starting positions

**✅ SOLUTION IMPLEMENTED: Homography Correction with OpenCV**

**Calibration points measured** (2025-12-30):
```python
# Source points (quadrilatero distorto nel frame originale 1280x720)
SRC_POINTS = np.float32([
    [7, 246],      # Top-left (P1-P2 da prima misura)
    [376, 31],     # Top-right
    [957, 37],     # Bottom-right (P3-P4 da seconda misura - più precisi)
    [257, 718]     # Bottom-left
])
```

**Corrected frame** (perspective transform):
- **Dimensions**: 600x1200 px
- **Scale**: **6 px/cm constant everywhere** in the frame
- **Visible area**: 1m x 2m (includes layout + tracks below)
- **Proportions**: **1:2** (perfect!)

**Extension**: Points P3-P4 are extended by 30% toward Y=720 to include tracks below the layout edge

**Test performed**: ✅ Perspective correction verified as correct
**Script**: `test_perspective_correction.py` - displays original frame + corrected frame with grid

**Residual distortion**: Tapo camera has field curvature (fish-eye) - homography does NOT correct lens radial distortion (only perspective). Estimated residual error: 5-10% (acceptable for drift monitoring).

**Status**: ✅ COMPLETE - ready for integration in track_consist_yolo.py

#### Approaches Tried

**1. Motion Detection with Pattern Analysis** (`track_consist.py`)
- Background subtraction MOG2 + multi-marker scoring
- Roof analysis (brightness), red pantographs, coach patterns
- **Problem**: Too complex, unstable detection
- **Result**: Works only in the bottom-right corner, the rest tracked unreliably

**2. Direction Vector Calculation** (for the oval track)
- Position tracking (5 frames) → compute delta_x, delta_y
- Bounding box end analysis based on movement direction
- LEFT/RIGHT/UP/DOWN → locomotive on the correct edge
- **Problem**: Added complexity without improvements
- **Result**: Detection got worse, too much logic

**3. Background Subtractor Optimizations**
- Tried `varThreshold=60` (less sensitive)
- Tried `learningRate=0.001` (slow update)
- Tried morphology kernel `(11,11)` (aggressive cleanup)
- **Problem**: Some configs caused crashes, no significant improvement

**4. Minimalist Version** (`track_consist_v2.py`)
- Pure motion detection only: MOG2 + area filtering
- Takes the 2 largest objects → dots on the centers
- `varThreshold=60` to reduce noise
- **Result**: Stable but no better than v1, of little use

#### Problems Identified

1. **Motion detection too sensitive**
   - Too much "white" in the debug mask (background noise)
   - Periodic flashes when MOG2 updates the background model
   - Detects houses, buildings, static layout elements

2. **Dot on the tail instead of on the locomotive**
   - Bounding box includes loco + 3 coaches
   - Analyzing only the "first 20%" works only if the train goes to the left
   - On an oval track: multiple directions (LEFT/RIGHT/UP/DOWN)
   - Direction calculation did not solve the problem

3. **Unstable tracking**
   - Works decently only in the bottom-right corner (closest)
   - Rest of the track: detection lost or wrong
   - Unreliable distance measurement (center-to-center vs loco-to-loco)

#### Conclusions

**Motion detection alone is NOT enough** for reliable tracking on the full oval track.

**Reasons**:
- Background subtraction too sensitive to lighting, shadows, static elements
- Impossible to distinguish lead from rear without robust visual features
- Locomotive + coaches = long bounding box, center ≠ locomotive position
- Oval track = multiple directions, complex pattern analysis

**Necessary alternatives**:
- ✅ **ML object detection** (YOLO/MobileNet) - custom training on specific locomotives
- ✅ **Better lighting** - dedicated LED strip above the layout
- ✅ **Physical markers** - QR codes or ArUco markers on the locomotives
- ❌ **Motion detection only** - proven insufficient

**Recommendation**: Suspend Phase 3 until the following are available:
1. Quality USB webcam (Logitech C920/C922)
2. Dedicated lighting setup
3. Time to train a custom YOLO model

**Files created**:
- `scripts/track_consist.py` - complex version (motion + scoring) - does not work
- `scripts/track_consist_v2.py` - minimalist version (motion only) - no improvement
- `scripts/utils/view_camera.py` - RTSP viewer for testing (working)
- `scripts/utils/calibrate_colors.py` - HSV trackbar tool (created but not useful)
- `scripts/utils/pick_colors_from_image.py` - click-to-sample tool (created but not useful)

---

## Web Dashboard MVP Era (2025-12-24)

### 2025-12-24 (Christmas Eve)
- **🎄 Web Dashboard MVP completed**: Modern web interface for locomotive control
  - **Stack**: Vite 6.0 + React 18.3 + Tailwind CSS v3.4 + FastAPI + WebSocket
  - **Timeline**: 1 day (planned 2-3) - faster than expected
  - **Aesthetics**: "Control Room Noir" - dark industrial design with amber accent
- **Frontend implemented** (`/web/`):
  - Vite build tool with Hot Module Replacement
  - React components: `App.jsx`, `ConsistController.jsx`
  - Custom hook `useWebSocket.js` for real-time communication
  - Tailwind CSS v3.4 with custom theme (fonts: Outfit, Manrope, JetBrains Mono)
  - Responsive mobile-first design (desktop/tablet/phone)
  - Touch-optimized controls (slider 48px thumb)
  - Grain texture overlay and signal glow effects
- **Backend implemented** (`/backend/`):
  - FastAPI server with WebSocket endpoint (`/ws`)
  - `z21_manager.py`: Z21 wrapper with consist state management
  - `roster_loader.py`: JMRI XML parser for roster and consists
  - Backend auto-reload with Uvicorn
  - Initial state sync from Z21 (functions, speed, direction)
  - Broadcast updates to all connected clients
- **Working features**:
  - ✅ Speed control slider 0-126
  - ✅ Direction toggle (forward/reverse)
  - ✅ Functions F0-F28 with ON/OFF status indicators
  - ✅ Emergency stop (power on/off with toggle)
  - ✅ Dual consist layout (consist 10 and 11)
  - ✅ Track visualization with train position
  - ✅ Connection status indicator
  - ✅ Multi-device real-time sync via WebSocket
- **Critical fixes resolved**:
  1. **Tailwind CSS v4 incompatibility**: Downgrade to v3.4.0
  2. **Function state sync**: Frontend now uses `functionStates` from backend
  3. **Function routing**: F0→lead+rear, F1-F28→lead (implemented in z21_manager)
  4. **Initial state loading**: Correct parsing of real Z21 states
- **Bash aliases created**: `z21-backend`, `z21-frontend`, `z21-dev`
  - `z21-dev` launches backend and frontend in separate terminals automatically
- **JMRI integration**: Roster XML reading, independent (JMRI not required running)
- **URL**: http://localhost:5173 (local), http://192.168.1.xxx:5173 (network)

### 2025-12-19 (evening)
- **Periodic polling implemented (TODO 3)**: Controller now synced with Z21
  - Polling every 500ms in the background (does not block keyboard input)
  - **Track power**: always synced, detects power on/off from physical Z21 or JMRI
  - **Functions F0-F28**: synced with 2s cooldown after the last command
  - **Speed/direction**: sync disabled (conflict with JMRI Throttle)
  - Automatic sound feedback: Frog.aiff for power OFF, Funk.aiff for power ON
  - Cooldown system to avoid race conditions between local commands and polling
- **Z21 status parser fixed**: `get_status()` in z21.py
- **Momentary function fix**: Restored timed logic
- **Git repository created**: https://github.com/rizal72/z21-Terminal (private)
- **Web Dashboard plan**: Decision and planning

### 2025-12-19 (morning)
- **Unified slider + functions view**: Interface completely redesigned
- **Function control with Shift+letters**: Hotkey system implemented (Shift+A-Z)
- **Full translation to English**: Consistency with README
- **CV read test via Z21 (failed)**: Z21 White does not support POM Read

### 2025-12-18 (evening)
- **Project rename**: **z21-Terminal**
- **Project refocus**: From speed matching tool to Z21 Controller

### 2025-12-18 (morning)
- **Function state reading**: Automatic synchronization implemented
- **Speed percentage fix**: Changed `int()` to `round()`
- **Roster hardware updates**: Loco 6 decoder replaced

### 2025-12-17 (night)
- **Functions menu F0-F28**: Fully implemented
- **z21_test.py → z21.py**: Renamed to a complete library
- **UI improvements**: Fixed status bar at the top with ANSI escape codes

### 2025-12-17 (evening)
- **z21_controller.py controller**: Complete interactive controller implemented
- **Emergency stop**: Toggle with backslash
- **Important discovery**: JMRI and Z21 direct can coexist

### 2025-12-17 (morning)
- **Z21 LAN protocol**: Implemented and successfully tested
- **Script `z21_test.py`**: Complete Z21 protocol library
- **JMRI API**: REST endpoints tested

### 2025-12-16
- Initial project setup
- JMRI Web Server enabled
- Tested JSON API connection
- Read CVs from roster XML file
- Documented complete layout and roster setup
- Created Python scripts `read_cv_from_roster.py` and `read_consists.py`

---

## Changelog 2026-01-14 (Analytics UX & Session Boundaries)

### 2026-01-14 - 🎉 **SESSION BOUNDARY LINE BREAKS - SOLVED!**

**Status**: ✅ **FEATURE COMPLETE** after 10+ failed attempts

Final solution: Segment-based rendering with separate dataKeys (NOT separate arrays!), single shared array with different dataKeys per segment.

**Commits**: `250b863`, `863aa15`, `865387d`, `ed4cccb`, `35ea274` (final solution)

---

### 2026-01-14 - 📊 **BOX-SELECT ZOOM & Y-AXIS IMPROVEMENTS**

**Status**: ✅ **FEATURE COMPLETE** - Interactive zoom, rotated labels, sticky legend

- Box-select zoom in Overview mode, double-click reset
- Y-axis fixes (ReferenceLine visibility, 2-decimal numbers, 5% padding, 180° rotation)
- Sticky legend in Current mode
- Session breaks toggle checkbox

**Total commits**: 15

---

## Changelog 2026-01-13 (Analytics Suite Implementation)

### 2026-01-13 - 🏷️ **ANALYTICS WORKING TAG** (Rollback + Fix)

Context: Analytics panel was already working at commit `acfed1b` (2026-01-12 22:57).

**Issues Fixed**:
- Chart disappeared after session filtering → reverted to `acfed1b`
- Gate crossings stats showed 0 → fixed SQL query (`event_type = 'gate_crossing'` → `'delta_t'`)
- "Detail" naming unclear → renamed to "Current"

**Tag**: `analytics-working` (commit `418fc03`)

---

### 2026-01-13 - 🎯 **DETERMINISTIC SESSION BOUNDARIES**

Implemented `navigator.sendBeacon('/api/close-session')` on page unload.
**Result**: Every page refresh = NEW session (100% deterministic, no timing dependencies).

**Commit**: `f12cee5`

---

### 2026-01-13 - 📈 **ANALYTICS SUITE COMPLETE - YOLO PERFORMANCE MONITORING**

**Status**: ✅ **MILESTONE COMPLETE** (commit `5dd4ed3`) - 3/3 charts implemented

**Third Chart**: YOLO Performance Monitoring (FPS + Confidence)
- DCC address tracking (1, 5, 7, 8) NOT YOLO class
- 5-second logging (~720 events/hour vs 3600)
- Horizontal scroll + auto-scroll to right

**Production Results** (PC Windows + RTX 2060):
- FPS: 50-130 FPS (2-4x faster than 30 FPS target!)
- Confidence: Loco 1,7,8 = 60-75%, Loco 5 = 35%

**Commits**: `4bce745`, `4457541`, `01df6af`, `d2630a3`, `5dd4ed3`

---

### 2026-01-13 - 📊 **TAIL VS SAMPLING STRATEGY + CONDITIONAL DEBUG LOGGING**

**Solution: Tail vs Sampling** (mutually exclusive):
- **Current View** (`?tail=1000`): Last N events at full resolution (no sampling)
- **Overview View** (`?maxPoints=500`): Uniform sampling across entire history

**Conditional Debug Logging**: Log ONLY when `config.json` → `"debug": {"enabled": true}` AND reduction significant (>10% OR >100 events)

**Commit**: `2480eaf`

---

### 2026-01-13 - 📊 **ANALYTICS SESSION-FILTERED CARDS COMPLETE**

**Status**: ✅ **MILESTONE VERIFIED** (commit `33345ba`) - Tested with real locomotive movement

- Current view: Cards filtered per session (Duration, Gate Crossings, Critical Events)
- Overview view: Historical data totals
- Consist filters: All/C10/C11 functional

**Tag**: `analytics-working` (verified at `33345ba`)

---

### 2026-01-13 - 🚂 **LOCOMOTIVE OPERATING TIME TRACKING**

**Status**: ✅ **IMPLEMENTED** - Hybrid approach (Events + Stats tables)

- Database Schema: `locomotive_stats` table
- Backend Tracking: `loco_start_times` dictionary (address → timestamp)
- Migration: One-time backfill from existing sessions (46 events)
- Frontend Chart: Bar chart, ONLY in Overview

**Commits**: `b7c4114`, `2e6bea9`, `a061d49`, `ff40c8b`, `4641995`, `db60bf6`, `6133ca4`, `d791f20`, `b547636`, `5642b8c`, `c79c83c`, `84c048d`

---

### 2026-01-13 - 🗂️ **DATA DIRECTORY REFACTORING**

**Change**: Moved `data/` → `backend/data/`
- Before: `Path(__file__).parent.parent / "data" / "analytics.db"` (2 levels up)
- After: `Path(__file__).parent / "data" / "analytics.db"` (1 level up)

**Commit**: `aa1d172`

---

### 2026-01-13 - ♻️ **ANALYTICSPANEL REFACTORING**

**Motivation**: Eliminate code duplication (~80 lines, 4+ duplications each)

**Constants & Helpers Extracted**: TOOLTIP_STYLES, CHART_AXIS_STYLES, filterEventsBySession, getAddressFilter, getConsistColor

**Result**: ~50 lines reduction, build size 658.74 kB → 658.26 kB

**Commit**: `e610f70`

---

### 2026-01-13 - 🔧 **Z21 HEALTH CHECK GRACE PERIOD**

**Solution**: Require 2 consecutive failures before marking offline (eliminates false positives)

**Detection time**: 10s (2 × 5s checks)

**Commit**: `5428a81`

---

### 2026-01-13 - ♻️ **ANALYTICS REFACTORING & CLEANUP**

**Revert All Idle/Break Line Experiments** (commit `a406909`):
- Double-null strategy failed when consists move independently
- Hard reset to commit `3512f8d` (88 lines deleted)

---

### 2026-01-13 - 🔧 **ANALYTICS UX IMPROVEMENTS**

Multiple improvements (commits `1e44b33`, `a7d88c7`, `e3eaa18`, `d1642d4`, `945b9e8`, `16b1f1f`, `10fee70`):
- Operating Time Chart Filtering (All/C10/C11 consistent)
- Sticky Header Filters (always visible)
- Chart Remount Fix (`key={consistFilter}`)
- Click Outside to Close modal
- X-Axis Improvements for Overview (event numbers instead of timestamps)
- Consist Names Shortened (C10 Interno, C11 Esterno)
- Min Threshold Line Styling (white)

---

### 2026-01-13 - 🚀 **LTTB DOWNSAMPLING WITH CRITICAL EVENT PRESERVATION**

**Motivation**: Analytics reaching >500 events → uniform sampling loses important peaks/valleys

**Implementation**:
- `lttb_downsample()` - Generic LTTB algorithm (~40 lines pure Python)
- `smart_downsample_delta_t()` - ALWAYS includes ALL critical events (|Δt| ≥ 1.5s)

**Performance**: <20ms with <1000 events, ~50-100ms with 5000 events

**Commit**: `683d263`, **Tag**: `analytics-working`

---

### 2026-01-13 - 📚 **README UPDATE & ANALYTICS DOCUMENTATION**

**README.md updated** (commit `207d411`):
- Added Analytics Dashboard section
- Updated Project Structure (`backend/data/`)
- Fixed GPU model (GTX 1050 Ti → RTX 2060)
- Added TensorRT acceleration details

---

### 2026-01-13 - ♻️ **ANALYTICSPANEL REFACTORING PHASE 2**

**DRY cleanup completed** (commit `28882ef`):
- Card 2/3 color logic via helper
- All chart axes use shared constant
- Code eliminated: ~15 lines (Phase 1+2 total: ~65 lines)

---

### 2026-01-13 - 🔄 **DYNAMIC CHART LINE BREAKS (CONFIG-DRIVEN)**

**Backend** (`/api/config/tracking`): Returns `idle_timeout_seconds` from `config.json`
**Frontend**: `breakLineOnIdle()` helper inserts null points when gap > idle_timeout

**Commit**: `c4c536d`

---

### 2026-01-13 - 🐛 **IDLE LINE BREAKS FIX (ALL FILTER)**

**Solution: Double-Null Strategy**:
- Apply `breakLineOnIdle()` separately to C10 and C11, merge chronologically
- Creates double-null idle points (both consists null)
- `connectNulls={true}` connects single nulls (other consist) but NOT double nulls (idle)

**Commit**: `a9ab5d6`

---

### 2026-01-13 - 🎛️ **CONFIG-DRIVEN REFACTORING (DYNAMIC CONSIST SUPPORT)**

**Motivation**: Analytics hardcoded consist IDs 10/11 → adding/renaming required code changes

**Solution**: Dynamic consist support from `config.json`
- Removed hardcoded constants (CONSIST_ADDRESSES, CONSIST_COLORS)
- Added dynamic color palettes (cyclic, up to 6 consists)
- Helper functions (getConsistStrokeColor, getConsistColorClass, getConsistBgClass, getAddressFilter)

**Result**: Support for N consists (2, 3, 5, etc.), zero code changes needed

**Commits**: `658d636`, `3512f8d` (fix missing config load)

---

### 2026-01-13 - 🚧 **IDLE VISUALIZATION IMPROVEMENT (IN PROGRESS)**

**Planned Solution**: Dashed lines for idle periods (dual Line components per consist - active solid, idle dashed)

**Status**: Ready to implement (user approved)


---

## Changelog Archived: 2026-01-13 → 2026-01-15

**Note**: The entries below were moved from CLAUDE.md on 2026-01-15 to keep CLAUDE.md < 40KB

---

### 2026-01-14 - 🔍 **ROOT CAUSE ANALYSIS: Loco 7 Erratic Behavior**

**Investigation**: Analytics historical trend analysis on Consist 11 (30 sessions, 2026-01-12 → 2026-01-14)

**Findings**:
- Loco 7 (Hornby TXS) **chronically unstable** behavior since the first tracked session
- Average dT ranges from -0.06s (BALANCED) to -1.23s (CRITICAL) with no predictable pattern
- Worst session: 2026-01-14 avg -1.23s, only 51.6% SYNCED, range -3.52s to +1.09s (6.6s variability!)
- **There is NO "sudden change"**: the problem already existed when tracking started

**Root Cause Identified**: 🎯 **Micro SMD capacitor (~0.5mm) detached from the loco 7 PCB**
- **Location**: Peripheral side of the PCB (opposite the decoder), near the short edge (loco tail/head)
- **Function**: Smoothing/filtering capacitor for the motor power circuit
- **Impact**: Without the filter → unstable power, electrical noise, undamped spikes
- **Why not fixed**: Capacitor too small for manual soldering, sound decoder too expensive to risk a repair

**Workaround**: ✅ **Virtual Mode active and working**
- The system automatically compensates erratic behavior in real time
- Analytics tracking validates the effectiveness of the compensation
- Acceptable performance for daily operations

**Documentation**: Full details → `docs/CONSIST_ROSTER.md` (loco 7 section - Known Hardware Issue)

**Tools Created**:
- `scripts/utils/analytics_report.py` - Session analysis with dT statistics
- `scripts/utils/c11_trend_analysis.py` - Historical trend C11 (30 sessions max)

**Key Insight**: This hardware problem was the main motivation for developing the YOLO tracking system + Virtual Mode with automatic speed compensation.

---

### 2026-01-14 - 📊 **REPORTS TAB MVP COMPLETE**

**Status**: ✅ **v1.2 MILESTONE** - 3rd tab Analytics Dashboard implemented

**Objective**: Replace CLI scripts (`analytics_report.py`, `c11_trend_analysis.py`) with a web UI accessible from tablet/smartphone for session-by-session analysis.

**Features Implemented**:

1. **Session History Table**:
   - Last 30 validated sessions with dynamic columns (C10/C11 Avg Δt, Synced%)
   - Color-coded avg Δt: green (<1.0s), amber (1.0-1.5s), red (≥1.5s)
   - Consist filter: "All" shows all sessions with N/A for consists not run, "C10"/"C11" filters only relevant sessions
   - Clickable rows → Session Detail Modal

2. **Historical Trend Chart**:
   - LineChart with avg Δt over time (X-axis: date, Y-axis: seconds)
   - Reference lines: 0 (green), ±1.0 (amber), ±1.5 (red)
   - Dynamic lines per consist (color-coded)
   - Clickable points → Session Detail Modal
   - Custom tooltip shows all non-null consists per date

3. **Session Detail Modal**:
   - Session metadata: ID, Date, Duration, Total Events
   - Per-consist breakdown: Total crossings, Avg Δt, Range, Trend, Status distribution (SYNCED/WARNING/CRITICAL)
   - Interpretation guide with bullet points
   - z-index 60 (above the main Analytics modal)

**Backend API**:
- Endpoint: `GET /api/analytics/reports?limit=30&consist_filter=<id>`
- Helper: `format_duration_hms()` (HH:MM:SS formatting)
- Pre-aggregates statistics per session/consist (avg, min, max, status counts, synced%, trend)
- Returns consist IDs as strings in JSON (`"10"`, `"11"`)

**Critical Fixes**:
1. Fragment import (React.Fragment undefined)
2. Rules of Hooks (useMemo inside IIFE)
3. Exclude Overview charts from Reports tab
4. Helper functions null safety (`consistConfig || {}`)
5. TrackingConfig load race condition (spinner during load)
6. Object.keys null safety (7 occurrences with `|| {}`)
7. **Consist ID type mismatch**: Backend strings vs frontend numbers → `String(cid)` conversion required
8. Session filtering by consist (`filteredReportsSessions` useMemo)
9. Custom tooltip to show all consists per date

**Known Limitation**: ✅ RESOLVED
- ~~Multiple sessions same date: Custom tooltip now correctly shows all consists per date~~

**Documentation**:
- `docs/REPORTS_TAB.md` - Complete implementation documentation (architecture, components, API, fixes, testing, future enhancements)

**Testing**: ✅ Manual testing completed on PC Windows + GPU (production environment)

**Commits**: `0f8c6f8` → `f55bc8f` (13 total commits, 6 critical fixes for crash/rendering)

**Next Steps** (future releases):
- v1.3: Speed setting tracking (HIGH PRIORITY)
- v1.3+: Sortable columns, pagination, CSV export, date range filter

---

### 2026-01-15 - 🎉 **MILESTONE 1.2 COMPLETE**

**Status**: ✅ **v1.2 RELEASED** - Analytics UX improvements & data quality fixes

**Features Implemented**:

1. **Delta T Sign Display** (commit `7f63e57`):
   - Added `formatDeltaT()` helper: always show "+" prefix for positive values
   - Applied to ALL 6 display locations: Y-axis, tooltips, Reports table, Historical chart, Session detail modal
   - Semantic clarity: "+" explicitly shows which loco is faster

2. **Locomotive Operating Time Data Fix**:
   - **Problem**: 22 anomalous events (10-14 hour durations) from bad migration showing 22-73 hours instead of minutes
   - **Solution**: Created `fix_loco_events.py` script to delete anomalous events (duration > 3600s)
   - **Result**: Correct data: Loco 1/5: 9.5 min, Loco 7/8: 249 min (4.15 hours over 11 movements)

3. **Operating Time Format** (commits `7cd7efb`, `c240196`):
   - Added `formatOperatingTime()` helper: "Xh Ym" format (e.g., "4h 9m")
   - Changed Y-axis from decimal hours (0.16h) to integer minutes
   - Tooltip shows human-readable "Xh Ym" format
   - Chart title: "Total Operating Hours" → "Total Operating Time"

4. **FPS Average Badge** (commits `344a135`, `fea3714`, `49d3ace`, `a07772f`):
   - Added top-right badge on Inference FPS chart: "FPS avg: XX.X"
   - Visible in both Current and Overview modes
   - **Idle filtering**: Excludes FPS ≤ 10 to measure real tracking performance (not idle 1 FPS)
   - **Session-specific logic**: Current mode shows session average or N/A if not loaded, Overview shows global average

5. **Duplicate Right Y-Axis for FPS Chart** (commits `15a9b58`, `5f26ac9`, `dc4c754`):
   - Added conditional right Y-axis in Current mode (always visible when scrolled right)
   - Matches Δt chart implementation: `yAxisId="left"/"right"`, `allowDataOverflow={true}`
   - Consistent UX across both time-series charts

**Failed Experiments** (7 commits reverted):
- **Date display on X-axis** (commits `f3c40da` → `8037997`, all reverted to `a07772f`):
  - Attempted to show date (DD-MM in amber) at start of each day, followed by times
  - 7 different strategies tried, all failed due to Recharts unpredictable tick sampling
  - Cost: 76 lines of code written and deleted, ~1 hour development time
  - Feature abandoned per user request

**Key Insights**:
- ✅ **Read complete implementation before modifying**: Avoid incremental commits by studying existing code patterns first
- ⚠️ **Files becoming enormous**: `AnalyticsPanel.jsx` 1600+ lines, `main.py` needs refactoring (planned for future milestone)
- 🎯 **Data quality matters**: Bad migration data corrupted statistics, manual cleanup required

**Commits**: `7f63e57` (delta T sign) → `dc4c754` (FPS right Y-axis) - 8 feature commits + 7 reverted experiments

**Next Steps** (v1.3):
- **HIGH PRIORITY**: Speed setting tracking in Analytics
- Refactor `main.py` and `AnalyticsPanel.jsx` (componentization)

---
### 2026-01-15 - 🎉 **SPEED TABLE AUTO-TUNING: Phase 1 MVP COMPLETE**

**Status**: ✅ **PHASE 1 COMPLETE** - Speed correlation analytics live in production

**Implementation Summary**:
- **Time**: ~3 hours (estimate: 8-12h) - optimized thanks to modular architecture
- **Commits**: 5 commits (ba8d9e4 → f8669c7)
- **Deploy**: PC Windows production via `z21-deploy-dev`
- **Testing**: ✅ Live with real data (C10: 52 events, C11: 300 events at speed 70)

**Backend** (3 files modified):
- ✅ `ws_control.py`: Speed event logging in `handle_set_speed()` (logs only if speed changes)
- ✅ `analytics_db.py`: `get_speed_correlation()` with "Next N Events" strategy (default N=10)
- ✅ `routers/analytics.py`: Endpoint `/api/analytics/speed-correlation?consist_id=X`

**Frontend** (4 files: 3 modified, 1 new):
- ✅ `analyticsConstants.js`: `SPEED_STATUS_COLORS` (no hardcoded thresholds!)
- ✅ `analyticsHelpers.js`: 3 helper functions (reference lines, bucket color, recommendations)
- ✅ `SpeedCorrelationChart.jsx`: NEW scatter chart component with error bars + reference lines
- ✅ `AnalyticsPanel.jsx`: 4th tab "Speed Tuning" integrated (187 lines added)

**Features Implemented**:
- ✅ Speed vs Δt scatter chart with error bars (std dev)
- ✅ Dynamic reference lines from config thresholds (SYNCED/WARNING/ACTION)
- ✅ Color-coded points by dominant status (green/amber/red)
- ✅ Summary cards (speed changes, samples, buckets)
- ✅ CV tuning recommendations (text only - Phase 1, manual JMRI adjustment)
- ✅ Consist filter enforcement (must select C10 or C11, not "All")
- ✅ Auto-reload on consist filter change

**Database Migrations** (2 scripts, one-time execution):
1. **Migration 1** (`migrate_add_speed.py`): Added `speed: 70` to 352 historical delta_t events
   - Backup: `analytics.db.backup_20260115_151846.backup`
2. **Migration 2** (`add_historical_speed_events.py`): Created 2 `speed_setting` events (0→70)
   - C10: 52 usable delta_t events
   - C11: 300 usable delta_t events
   - Backup: `analytics.db.backup_20260115_163137.backup`

**Production Results** (2026-01-15 16:30):
- **Consist 10**: Speed 70 → Mean Δt +1.07s (±0.60s) - 50% SYNCED, 30% CRITICAL
- **Consist 11**: Speed 70 → Mean Δt -0.80s (±1.15s) - 60% SYNCED, 30% CRITICAL
- **Status**: Both below the action threshold (1.5s) → "All speeds well synchronized!" ✅

**Critical Fixes Applied**:
- ✅ Exclude speed-tuning from Current/Overview charts rendering (efa54ba)
- ✅ Correct terminology: "Reference/Adjust loco" instead of "Lead/Rear" (f8669c7)
- ✅ Fix recommendation logic: Δt > 0 = adjust slower (not faster)

**Architecture Notes**:
- **No hardcoded thresholds**: All thresholds from `config.json` (dynamic)
- **Modular design**: Reusable chart component, DRY helpers
- **"Next N Events" strategy**: Adaptive to track length (C10: 55s vs C11: 15s lap)
- **Phase 1 scope**: TEXT recommendations only (manual CV adjustment via JMRI)

**Next: Phase 2 Enhancement** (discussed, not implemented):
- Read CV speed table values from JMRI roster (CV67-94)
- JMRI-style step numbering (1-28 instead of CV67-94)
- Specific recommendations: "Step 16 (CV82): 128 → 135 (+7)" instead of generic text
- Before/after preview with exact CV values

**References**:
- Design: `docs/SPEED_TABLE_TUNING.md`
- Plan: `~/.claude/plans/glimmering-sleeping-starfish.md`

---

### 2026-01-15 - 🐛 **SPEED TUNING: 8 Critical Bugs Fixed After Phase 1 Deployment**

**Status**: ✅ **ALL BUGS FIXED** - Speed Tuning fully functional, v1.4 tag created

**Context**: After Phase 1 MVP deployment, extensive testing revealed 8 critical bugs preventing Speed Tuning from working correctly. This debugging session (~6 hours) identified and fixed all issues.

**Critical Bugs Discovered and Fixed**:

1. **🔴 WebSocket Crash - Missing `await` Keyword** (MOST CRITICAL)
   - **Error**: speed_setting events logged to console but NEVER reached database (0 events in DB)
   - **Cause**: `analytics_logger.log_event()` is async but called without `await` in `ws_control.py:184`
   - **Evidence**: 17 delta_t events at speed 126 existed (daemon logging worked), but 0 speed_setting events
   - **Fix**: Added `await` before `analytics_logger.log_event()` call
   - **File**: `backend/websocket_handlers/ws_control.py:184`
   - **Commit**: `9f50436`

2. **🔴 analytics_logger Not Accessible from ws_control.py**
   - **Error**: `AttributeError: 'TrackingManager' object has no attribute 'analytics_logger'`
   - **Cause**: analytics_logger lives in tracking_daemon, not tracking_manager
   - **User symptom**: "the locos start only the first time and then it is no longer possible to stop them"
   - **Fix**: Added analytics_logger to dependencies.py global state pattern
     - tracking_daemon sets it on startup via `dependencies.set_analytics_logger()`
     - ws_control.py gets it via `dependencies.get_analytics_logger()`
   - **Files**: `backend/dependencies.py`, `backend/tracking_daemon.py`, `backend/websocket_handlers/ws_control.py`
   - **Commits**: `cdf5f9c`, `d4c8c60`

3. **🟡 Circular Import - dependencies.py**
   - **Error**: `ImportError: cannot import name 'TrackingManager' from partially initialized module`
   - **Cause**: Import chain: main.py → tracking_manager → tracking_daemon → dependencies → tracking_manager
   - **Fix**: Used `TYPE_CHECKING` pattern in dependencies.py to avoid runtime circular import
     ```python
     from typing import TYPE_CHECKING
     if TYPE_CHECKING:
         from z21_manager import Z21Manager
         from tracking_manager import TrackingManager
     ```
   - **File**: `backend/dependencies.py`
   - **Commit**: `d4c8c60`

4. **🟡 Speed Field Missing in delta_t Events**
   - **Error**: delta_t events had no speed field → correlation algorithm couldn't work
   - **Evidence**: Recent events showed `speed: None` or missing speed field
   - **Fix**: Added `'speed': self.consist_speeds.get(consist_id, 0)` to delta_t event data
   - **File**: `backend/tracking_daemon.py:204`
   - **Commit**: `8d97f24`

5. **🟡 Gate Editor Path Wrong**
   - **Error**: `[Errno 2] No such file or directory: 'C:\\z21-Terminal\\backend\\config.json'`
   - **Cause**: Gate editor tried to save to backend/config.json instead of root
   - **Fix**: Changed to use `get_config_path()` instead of hardcoded path calculation
   - **File**: `backend/routers/config.py:347`
   - **Commit**: `5e04b62`

6. **🟡 Config Paths Not Centralized**
   - **User feedback**: "there are a thousand other places where something saves the config, please check all of them"
   - **Fix**: Systematic search and replace all config.json access with `get_config_path()`
   - **Files**: `backend/routers/config.py`, `backend/z21_manager.py`, `backend/video_feed.py`
   - **Commits**: `5e04b62`, `aaa8db5`

7. **🟡 Error Messages Not Visible in Logs**
   - **User feedback**: "but why didn't I see the error in the log, why wasn't it red?"
   - **Cause**: FastAPI/Starlette WebSocket handler uses print() instead of log()
   - **Fix**: Created `ColoredOutput` wrapper class to intercept sys.stdout.write() and add colored [ERROR]/[WARN] prefix
   - **File**: `backend/log_colors.py:69-112`
   - **Commit**: `0502e73`

8. **🟢 Orange Color for [SPEED] Log Prefix**
   - **User request**: "can we give a color to speed events too? Orange"
   - **Fix**: Added `'\033[38;5;208m'` (orange) to [SPEED] prefix in log_colors.py
   - **File**: `backend/log_colors.py:26`
   - **Commit**: `0a4e3cd`

**Database Migrations** (Historical Data Correction):

1. **Speed 70 → 88 Correction** (`fix_speed_70_to_88.py`):
   - **Context**: User meant 70% of 126 = 88 DCC speed, not literal 70
   - **User feedback**: "when I told you the 333 events were at speed 70, I meant 70% not 70, so speed 88!!!!!"
   - **Results**:
     - 352 delta_t events updated: speed 70 → 88
     - 2 speed_setting events updated: speed_new 70 → 88
   - **Backup**: `analytics.db.backup_20260115_181523.backup`

**Architecture Improvements**:
- ✅ **Global state pattern** in dependencies.py for analytics_logger access
- ✅ **TYPE_CHECKING guard** prevents circular imports
- ✅ **Centralized config path** via get_config_path() across all files
- ✅ **Auto-prefix error wrapper** for better log visibility

**Production Deployment**:
- ✅ All fixes deployed to PC Windows via `z21-deploy-dev`
- ✅ Speed Tuning chart now shows data correctly
- ✅ Speed_setting events logging to database (verified with test session)
- ✅ Orange [SPEED] log prefix visible in console
- ✅ Config.json synced from Mac to PC (gate modifications preserved)

**Final Status**:
- **Tag**: `v1.4` (moved from initial Phase 1 commit)
- **Commits**: `cdf5f9c` → `9f50436` (8 commits)
- **Testing**: ✅ Full verification on PC Windows production
- **User confirmation**: All features working correctly

**Time Investment**: ~6 hours debugging + testing
**Key Insight**: async/await bugs are silent killers - function appears to work (logs print) but never executes (no DB writes)

---

### 2026-01-15 - 🎨 **FRONTEND REFACTORING COMPLETE** (Analytics Dashboard)

**Status**: ✅ **MILESTONE ACHIEVED** - Modular chart components, merged to develop

**Objective**: Reduce AnalyticsPanel.jsx from 1684 lines (monolithic) to modular architecture with extracted chart components + helpers + constants

**Final Results**:
- **AnalyticsPanel.jsx**: 1684 → 1151 lines (-31.6% reduction, -533 lines)
- **Total modular code**: 909 lines across 8 new files
- **Architecture**: 5 Chart Components + 1 Helpers Module + 1 Constants Module + 1 Plan Document
- **Chart compatibility**: 100% - all Current/Overview/Reports view differences preserved
- **Testing**: All features verified on PC Windows production (all charts, session filtering, consist filtering, click interactions)

**Files Created** (8 total):
1. `web/src/components/charts/DeltaTChart.jsx` (282 lines) - Δt Trends with session breaks + box-select zoom
2. `web/src/components/charts/FPSChart.jsx` (162 lines) - Inference FPS with average badge
3. `web/src/components/charts/ConfidenceChart.jsx` (138 lines) - Detection confidence per locomotive
4. `web/src/components/charts/OperatingTimeChart.jsx` (94 lines) - Total operating time (Overview only)
5. `web/src/components/charts/HistoricalTrendChart.jsx` (178 lines) - Session-by-session trend (Reports tab)
6. `web/src/utils/analyticsHelpers.js` (86 lines) - 7 pure utility functions
7. `web/src/constants/analyticsConstants.js` (31 lines) - Shared constants + styles
8. `docs/FRONTEND_REFACTOR_PLAN.md` (1535 lines) - Complete refactoring documentation

**Critical Features Preserved**:
- **DeltaTChart**: 8 Current/Overview differences (XAxis dataKey, scroll, width, dots, stroke, zoom, duplicate Y-axis, auto-scroll)
- **FPSChart**: 5 Current/Overview differences + FPS avg badge (idle filtering)
- **ConfidenceChart**: Snapshot (Current) vs Aggregated (Overview) logic
- **HistoricalTrendChart**: Custom tooltip showing ALL consists + clickable points for Session Detail Modal

**Bugs Fixed During Refactoring**:
1. **ConfidenceChart Overview mode**: Now aggregates all historical events (loco 5 missing fix)
2. **FPSChart dots alignment**: Dots only in Current mode (aligned with DeltaTChart behavior)
3. **DRY improvements**: Eliminated duplicate data prep logic in ConfidenceChart

**Time Investment**: ~6-8 hours across 4 phases
**Commits**: 17 commits (Phase 0 → Phase 4)
**Branch**: `refactor-frontend` → merged to `develop`

**Benefits**:
- ✅ Single Responsibility: Each chart component ~90-280 lines (manageable)
- ✅ Reusability: Charts can be used independently
- ✅ Testability: Isolated components easier to test
- ✅ Maintainability: Future chart additions follow established pattern
- ✅ DRY: Shared constants/helpers eliminate duplication
- ✅ Scalability: Adding SpeedCorrelationChart (v1.4) now straightforward

**Deployment**: Tested on PC Windows production after each phase (same workflow as backend refactoring)

**Git Workflow**:
- Merged: `refactor-frontend` → `develop` (--no-ff, preserve history)
- Tagged: `frontend-refactor-complete`
- Branch deleted: Local and remote cleaned up

**Production Deployment**: ✅ **VERIFIED** (2026-01-15)
- Deployed via `z21-deploy-dev` on PC Windows
- All 5 chart components working perfectly
- No regressions, all features functional
- User confirmed: "la perfezione!" 🎯

---

### 2026-01-15 - 🎉 **BACKEND REFACTORING COMPLETE** (Phase 4)

**Status**: ✅ **MILESTONE ACHIEVED** - Modular architecture complete, merged to develop

**Objective**: Reduce main.py from 2340 lines (monolithic) to modular architecture with routers + services + WebSocket handlers

**Final Results**:
- **main.py**: 2340 → 742 lines (-68.3% reduction, -1598 lines)
- **Total modular code**: 3162 lines across 11 new files
- **Architecture**: Routers (4) + Services (4) + WebSocket Handlers (2) + Dependencies system
- **Endpoint compatibility**: 100% - all 27 endpoints functional, zero breaking changes
- **Testing**: All features verified on PC Windows production (locomotive control, tracking, YOLO, analytics, gate editor)

**Files Created** (11 total):
1. `backend/dependencies.py` (230 lines) - Global state dependency injection
2. `backend/routers/analytics.py` (226 lines) - 6 analytics endpoints
3. `backend/routers/config.py` (378 lines) - 7 config/consist/gate endpoints
4. `backend/routers/roster.py` (110 lines) - 3 roster endpoints
5. `backend/routers/status.py` (125 lines) - 2 status/telemetry endpoints
6. `backend/services/analytics_db.py` (435 lines) - SQLite analytics queries
7. `backend/services/broadcast.py` (237 lines) - WebSocket broadcast utilities
8. `backend/services/config_manager.py` (172 lines) - Configuration access helpers
9. `backend/services/downsampling.py` (149 lines) - LTTB + smart Δt downsampling
10. `backend/websocket_handlers/ws_control.py` (394 lines) - Real-time locomotive control (10 message types)
11. `backend/websocket_handlers/ws_tracking.py` (192 lines) - YOLO tracking daemon handler (3 message types)

**Critical Bugs Fixed During Refactoring**:
1. **Namespace Collision**: Renamed `websockets/` → `websocket_handlers/` (uvicorn conflict)
2. **WebSocket Crash**: Fixed `get_full_roster()` import from `routers.roster`
3. **Tracking Broken**: Synced `tracking_daemon_ws` with `dependencies.set_tracking_daemon_ws()`
4. **Video Panels Missing**: Updated `get_tracked_consist_ids()` to use `gate_ids` field (config schema change)
5. **YOLO Bbox Gone**: Changed video feed callback to use `dependencies.get_yolo_detections()`
6. **Dead Code**: Removed unused globals `tracking_daemon_ws` and `yolo_detections` (final cleanup)

**Architecture Achieved**:
```
backend/
├── main.py (742 lines - minimal delegation, FastAPI app)
├── dependencies.py (global state injection)
├── routers/
│   ├── analytics.py (6 endpoints)
│   ├── config.py (7 endpoints)
│   ├── roster.py (3 endpoints)
│   └── status.py (2 endpoints)
├── services/
│   ├── analytics_db.py (SQLite queries)
│   ├── broadcast.py (WebSocket utilities)
│   ├── config_manager.py (config helpers)
│   └── downsampling.py (LTTB + smart sampling)
└── websocket_handlers/
    ├── ws_control.py (10 control messages)
    └── ws_tracking.py (3 tracking messages)
```

**Benefits for Future Development**:
- ✅ **Maintainability**: Single responsibility per file (~150-400 lines each)
- ✅ **Testability**: Each router/service can be tested independently
- ✅ **Scalability**: New features (Speed Table Auto-Tuning v1.3) require zero main.py changes
- ✅ **Collaboration**: Multiple developers can work on different routers without conflicts
- ✅ **Debugging**: Clear separation of concerns, easier to locate bugs

**Time Investment**: ~10-12 hours total (4 phases, incremental testing after each)
**Rollback Safety**: Git tag created after each phase (rollback ready if needed)

**Commits**: `10d0bfd` → `0502e73` (14 commits across 4 phases)

**Documentation Updated**:
- `backend/README.md` - Project structure section
- `docs/REFACTOR_PLAN.md` - Complete implementation guide
- `CLAUDE.md` - This changelog entry

**Next Steps** (v1.3 Speed Table Auto-Tuning):
- Add `routers/speed_tuning.py` (clean separation)
- Extend `AnalyticsDB` with speed correlation queries
- Add CV write operations in `services/cv_manager.py`

---

### 2026-01-15 - ♻️ **BACKEND REFACTORING: Phase 2.2 Complete + Venv Documentation**

**Status**: ✅ **Config Router Extracted** - 7 endpoints migrated to `backend/routers/config.py`

**Phase 2.2 Implementation**:

1. **Config Router Created** (`backend/routers/config.py`, 378 lines):
   - GET `/api/consists` - List all consists with state and gates
   - POST `/api/consists` - Create new consist with CV19 write (Virtual/DCC mode)
   - PUT `/api/consists/{address}` - Update consist (mode switching, gate assignments)
   - DELETE `/api/consists/{address}` - Delete consist (writes CV19=0 if DCC mode)
   - GET `/api/config/tracking` - Get tracking configuration (idle_timeout, thresholds, consists)
   - GET `/api/gates` - Get current gate configuration
   - POST `/api/save-gates` - Save gate configuration from web editor

2. **Key Features**:
   - **CV19 Operations**: Automatic CV write for Virtual Mode (CV19=0) vs DCC Mode (CV19=consist_address)
   - **Global State Management**: Uses dependency injection via `dependencies.get_consist_data()`, `dependencies.get_z21_manager()`
   - **Broadcast Integration**: Updates global state and broadcasts to all connected clients after CRUD operations
   - **Backup Creation**: Gate editor creates `config.json.backup` before saving

3. **Testing Results** (PC Windows production):
   - ✅ GET `/api/consists` → 2 consists, 4 gates
   - ✅ GET `/api/gates` → 4 gates
   - ✅ GET `/api/config/tracking` → idle_timeout 10s, 2 consists

**Refactoring Progress**:
- **main.py**: 2340 → 1227 lines (-1113 lines, **-47.5%** reduction)
- **Routers extracted**: analytics.py (228 lines), config.py (378 lines)
- **Total endpoints migrated**: 13/27 (48%)

**Critical Documentation Added**:
- **Plan file updated** with **"⚠️ CRITICAL: Development Environment Requirements"** section
- **Emphasizes**: ALWAYS use venv on both Mac AND PC, every time calling python3
- **Includes**: Practical examples for Mac (`source venv/bin/activate`) and PC (`.\venv\Scripts\Activate.ps1`)
- **Explains**: Why it matters (dependency isolation, version control, reproducibility)
- **Warns**: What happens if forgotten (ModuleNotFoundError, wrong Python version, conflicts)

**Files Modified**:
- `backend/routers/config.py` (NEW - 378 lines)
- `backend/main.py` (removed 7 config endpoints, -334 lines)
- `~/.claude/plans/glimmering-sleeping-starfish.md` (venv requirements section added)

**Next Steps**: Phase 2.3 - Extract locomotives router (8 endpoints)

**Commits**: `cbd1e60` - Phase 2.2: Extract config router + Plan file venv documentation

---
---

## Archived Changelog Entries (Moved from CLAUDE.md 2026-01-17)

These entries were moved to keep CLAUDE.md under 40KB.
Only v1.0.0 JMRI Independence, Speed Table Phase 2, and Phase 1 remain in main file.

---

## ⛔ KNOWN ISSUES / FAILED EXPERIMENTS

**🚫 DO NOT TRY THESE APPROACHES AGAIN - ALREADY TESTED AND FAILED**

### 1. ⛔ Start-Process for Detached Windows (Windows)
**Attempted**: 2026-01-09 + 2026-01-11
**Problem**: `Start-Process pwsh.exe -WindowStyle Hidden/Normal` does NOT create truly detached processes
- Process stays tied to the SSH session
- Close SSH → process terminates
- Reopen SSH → backend dead
- The window does not appear or closes immediately

**Working solution**: ✅ **Windows Task Scheduler**
- `Register-ScheduledTask` + `Start-ScheduledTask`
- Process truly detached from the operating system
- Survives: SSH close, logout, reboot
- Currently used in `z21-start` function

**References**: CHANGELOG_ARCHIVE.md lines 299-335

---

### 2. ⛔ Pure Motion Detection for Locomotive Tracking
**Attempted**: 2025-12-29 (Phase 3 suspended)
**Problem**: MOG2 background subtraction NOT sufficient for reliable tracking
- Too sensitive to: lighting, shadows, static layout elements
- Impossible to distinguish lead from rear locomotive without ML
- Bounding box includes loco + coaches → center ≠ real locomotive position
- Oval track = multiple directions → pattern analysis too complex

**Failed approaches**:
- Motion detection with pattern analysis (roofs, pantographs, scoring)
- Direction vector calculation from bounding box end
- Background subtractor optimizations (varThreshold, learningRate, morphology)
- Minimalist version (area filtering only)

**Working solution**: ✅ **YOLO Custom Training**
- YOLOv8 nano trained on 4 specific locomotives
- Roboflow dataset with manual annotations
- mAP50 = 93.1% (standard) / 91.7% (OBB)
- Robust detection at all distances and angles

**References**: CHANGELOG_ARCHIVE.md lines 1364-1497

---

### 3. ⛔ PowerShell 7 Task Scheduler with ANSI Colors
**Attempted**: 2026-01-11
**Problem**: PS7 UTF-8 encoding vs Task Scheduler console codepage 850/1252
- **PlainText mode** (`$PSStyle.OutputRendering = 'PlainText'`): Works but B/W only, no colors
- **Ansi mode** (`$PSStyle.OutputRendering = 'Ansi'`): Shows raw ANSI codes `[97m[INIT][0m` instead of colors
- The Task Scheduler console does not interpret ANSI codes correctly

**Working solution**: ✅ **Hybrid Configuration**
- **SSH**: PowerShell 7 (better syntax, commands succeed on the first try)
- **Task Scheduler**: PowerShell 5.1 (perfect colors, native Windows-1252 encoding)
- `start-backend.ps1` has PS7 encoding fix (inactive with PS5.1, ready if needed)

**References**: CLAUDE.md 2026-01-11 changelog

---

### 4. ⛔ Idle Line Breaks Visualization in Δt Chart (Recharts Limitation)
**Attempted**: 2026-01-13 (5 different approaches, all failed)
**Problem**: Recharts does not support visual line breaks based on time gaps in datasets with natural nulls
- Each event has ONE consist only (gate crossing = single consist per timestamp)
- Dataset naturally has: `{delta_t_c10: value, delta_t_c11: null}` OR vice versa
- Recharts `connectNulls` prop handles ONLY consecutive nulls, not time gaps

**Failed approaches** (all reverted via git reset --hard):

1. **Segment-based + separate data arrays** (commit `f3c40da`)
   - Multiple Line components, each with its own data array
   - Problem: All segments overlapping on the left of the chart (no correct timeline)
   - Duplicated legend (7+ entries per consist instead of 2)

2. **Unified dataset + null boundaries** (commit `615f68e`)
   - Unified dataset with null points inserted at gap boundaries
   - connectNulls={false} to break the lines
   - Problem: Only 2-3 point mini-segments (breaks on EVERY null, natural ones included)

3. **Selective null boundaries** (commit `63e508e`)
   - Nulls ONLY for consists with a gap, not all consists
   - Problem: Same as #2 (every natural null breaks the line)

4. **Double-null strategy + connectNulls=true** (commit `f470b53`)
   - connectNulls={true} to connect single (natural) nulls
   - Double nulls (all consists) at gap boundaries
   - Problem: Recharts completely IGNORES double-null points → no line break

5. **Segment-based + numeric XAxis** (commit `8037997`)
   - XAxis type="number" with timestamp domain
   - Multiple Line components with separate data
   - DISASTROUS problem:
     - Points aligned vertically (scale compression)
     - Legend with 1000+ entries ("delta" repeated)
     - Overview chart unreadable (legend fills the screen)
     - No line at all (very rare cases)

**Root Cause** (Recharts design limitation):
- Recharts has no concept of "time gap" between points
- `connectNulls` only handles presence/absence of values, not timing
- Numeric XAxis with separate data does not share the domain correctly
- Multiple Line with data props generate duplicate legend entries

**Decision**: ✅ **FEATURE ABANDONED**
- Hard reset to commit `19d227e` (last stable version)
- 5 commits fully reverted
- Analytics Dashboard works perfectly WITHOUT idle line breaks
- Continuous lines = acceptable (user can see gaps in the stats cards)

**Alternatives considered BUT not pursued**:
- Custom SVG paths (too complex, reinventing Recharts)
- Switch to a different library (Plotly, Victory) → huge breaking change
- Dashed lines during idle → already tried in the past, same problem

**References**: Git commits f3c40da → 8037997 (all reverted)

---


**💡 GENERAL RULE**: If an approach is in the archive as "FAILED" or "SUSPENDED", do NOT try it again without a specific new technical reason (e.g. new software version, different hardware).

---


---

### 2026-01-17 - 🎉 **v1.0.0 - Production Release**

**Status**: ✅ **PRODUCTION READY** - Complete locomotive control system with AI-powered speed optimization

**Milestone**: First production release with full feature set:
- ✅ Dual consist control (C10, C11) with real-time WebSocket sync
- ✅ YOLO-based computer vision tracking (4 locomotives, OBB model, TensorRT GPU acceleration)
- ✅ Automatic speed compensation via Virtual Consist Mode
- ✅ Interactive Speed Table Viewer with direct CV write to decoder (POM)
- ✅ JMRI-compatible checkpoint interpolation with float precision
- ✅ Cumulative intelligent CV recommendations with auto-clear on fix
- ✅ Session tracking with running session display (green badge in Reports)
- ✅ Analytics dashboard with intelligent downsampling (LTTB algorithm)
- ✅ Mobile-first PWA design with Tailscale HTTPS access

**What's New in v1.0.0**:
- **Speed Table Viewer Phase 2** complete:
  - Interactive editing with checkpoint-based interpolation
  - Direct CV write to decoder via Z21 POM (28 CVs in ~2.8s)
  - Dual-button workflow (Apply & Write vs Export Only)
  - Visual feedback for modifications (blue borders, asterisks)
  - Float precision state (prevents rounding loss)
- **Analytics Downsampling Fix**: Fixed critical bug (673→500 events in Overview mode)
- **Running Sessions**: Visible in Reports tab with green border + "RUNNING" badge
- **Deployment Workflow**: Skill created for Mac → PC automation
- **Documentation**: Consolidated (CLAUDE.md, skills, comprehensive guides)

**Technical Stack**:
- Backend: FastAPI + WebSocket + SQLite + YOLO v8 nano OBB + TensorRT
- Frontend: React 18.3 + Vite 6.0 + Tailwind CSS
- Hardware: Roco Z21 Bianca, Tapo IP camera 720P, PC Windows 11 + GPU

**Production Deployment**: PC Windows (hostname) via z21-deploy-dev

**Production Testing**: CV write verified on loco 7 (CV86: 80→82, confirmed via Hornby app)

**Next Phase**: v1.1.0+ (optional enhancements - system is feature-complete)

---

### 2026-01-17 - 🐛 **Fix: Running Sessions in Reports Tab**

**Status**: ✅ **FIXED AND DEPLOYED**

**Bug**: Running sessions (end_time = NULL) were excluded from Reports list due to SQL filter.

**Impact**: Current active session invisible in Reports tab despite UI supporting green badge.

**Fix**:
- Removed `AND end_time IS NOT NULL` filter in `get_reports_data()` query
- Calculate duration using `time.time()` if `end_time` is NULL (shows elapsed time)
- Added missing `import time` for time module

**Result**: Running sessions now visible in Reports with:
- Green border (`border-green-500/50`)
- Green background (`bg-green-900/10`)
- "RUNNING" badge (green)
- Real-time duration updates on refresh

**Commit**: `54d7e7d` - fix(reports): include running sessions in Reports tab

**Deployed**: Backend restarted on PC production

---

### 2026-01-17 - ⚙️ **Speed Table Viewer: Phase 2 Interactive Editing** (Complete)

**Status**: ✅ **DEPLOYED TO PRODUCTION** - JMRI-compatible checkpoint-based editing with float precision

**Objective**: Transform read-only speed table into fully interactive editor with automatic smoothing via checkpoint interpolation.

**Implementation Time**: ~2 hours (9 tasks)

**Features Implemented**:

1. **Float Precision State** (`cvValuesFloat`):
   - Stores CV values as floats internally (e.g., 146.333...)
   - Rounds only on display (UI shows integers)
   - Rounds only on export (JMRI CSV compatibility)
   - Prevents gradual adjustment propagation loss
   - Example: Adjust CV86 by -1, four times → adjacent CVs smoothly update (no "stuck" values)

2. **Checkpoint System**:
   - Default 10 checkpoints at operational speeds: `[3, 6, 9, 12, 15, 17, 20, 23, 26, 28]` (10%-100%)
   - Checkboxes under all 28 bars (user can customize)
   - Minimum 2 checkpoints enforced (interpolation requires bounds)
   - Toggle on/off with visual feedback

3. **Linear Interpolation**:
   - Auto-recalculates non-checkpoint steps when checkpoint modified
   - Formula: `value = valueA + (valueB - valueA) * (stepX - stepA) / (stepB - stepA)`
   - Interpolates both zones: prev→modified, modified→next
   - Pure float math (no rounding until display/export)

4. **Interactive Editing**:
   - Click checkpoint value (blue bold) → numeric input appears
   - Click checkpoint bar → same input
   - Type new value (0-255), Enter to save, Escape to cancel
   - Keyboard navigation, auto-focus, validation
   - Non-checkpoints: gray text, read-only (auto-interpolated)

5. **Recommendations Approval Workflow**:
   - Checkbox per recommendation (default all checked)
   - Select All / Deselect All buttons
   - "Apply N Selected" button (disabled if 0 selected)
   - Visual feedback: unchecked recommendations opacity 50%
   - Apply → calls `applyInterpolation()` for each selected CV
   - Selection clears after apply

6. **CSV Export Updated**:
   - Phase 1: Exported original + suggested recommendations
   - Phase 2: Exports current `cvValuesFloat` (includes all user edits + applied recommendations)
   - JMRI-compatible format unchanged (CV,value)

**UI/UX Enhancements**:
- Checkpoint values: **blue bold, cursor pointer** (click to edit)
- Non-checkpoint values: gray (auto-interpolated, read-only)
- Percent labels: shown only on checkpoints
- Tooltips: "Click to edit" vs "Auto-interpolated"
- Smooth Tailwind transitions on all changes

**Technical Details**:
- State: `cvValuesFloat` (CV67-94 as floats), `checkpoints` (Set), `editingStep`, `selectedRecommendations` (Set)
- Functions: `interpolate()`, `applyInterpolation()`, `startEditing()`, `saveEdit()`, `toggleCheckpoint()`, `toggleRecommendation()`
- Safety: CV range validation (0-255), minimum 2 checkpoints
- Real-time: interpolation on every checkpoint modification

**Commit**: `db1196a` - feat(speed-table): implement Phase 2 interactive editing (+295 lines, -57 lines)

**Deployment**:
- Deployed to PC production (z21-deploy-dev)
- Frontend rebuilt (Vite 7.3.0, 3.88s)
- Backend restarted (Task Scheduler)

**Skill Update**: Added "Complete Workflow (Mac → PC)" section to `z21-deployment` skill:
- Step 4 reminder: **MUST deploy to PC after push**
- Clarified: Mac = development, PC = production environment

**Testing**: Ready for user validation in production environment.

**Next Phase**: Phase 2B (future) - Direct POM write via Z21 (optional, alternative to CSV export).

---

### 2026-01-17 - 🧹 **CLAUDE.md Cleanup + Deployment Skill Creation**

**Status**: ✅ **COMPLETED** - Documentation consolidation and skill-based workflow enforcement

**Objective**: Eliminate duplication between CLAUDE.md and new deployment skill, enforce correct workflow usage

**Trigger**: I manually executed deployment commands instead of using PowerShell aliases. User corrected: "but you didn't run the alias!!! You did everything by hand"

**Implementation**:

1. **Created Deployment Skill** (`.claude/skills/z21-deployment/SKILL.md` - 314 lines):
   - Deployment decision tree (docs/backend/frontend → correct command)
   - PowerShell aliases (z21-deploy-dev, z21-deploy, z21-restart, z21-stop, z21-log)
   - 8 CRITICAL rules (venv, CV test mode, git workflow, frontend rebuild, secrets, SSH protocol, encoding, README language)
   - Pre-deploy checklist (7 items)
   - Config files behavior (config.json vs config.local.json)
   - PC info (SSH, paths, shell, logs)

2. **Consolidated Skill** (404 → 314 lines, 22% reduction):
   - Removed CRITICAL Rule #9 (PowerShell Aliases) - redundant with dedicated section
   - Removed CRITICAL Rule #10 (SSH Username) - evident from examples
   - Removed Common Scenarios - redundant with Decision Tree
   - Removed Quick Reference Table - redundant with PowerShell Aliases

3. **Simplified CLAUDE.md** (~73 lines removed):
   - Python Virtual Environment section: 56 lines → 8 lines
   - Production Deployment section: 35 lines → 10 lines
   - Replaced with references to `.claude/skills/z21-deployment/SKILL.md`

**Benefits**:
- ✅ Single source of truth (skill file)
- ✅ Auto-triggered on deployment requests
- ✅ Prevents manual command execution
- ✅ CLAUDE.md cleaner, more maintainable
- ✅ Zero duplication

**User Feedback During Creation**:
- "where possible I'd use one-line commands"
- "a bare SSH hostname gives you an error, the username is always needed"
- "there are other aliases on the PC you could use in other scenarios, z21-log above all"
- "recently we decided to put claude and other md files in git too, so you have to remove that part"
- "did you check whether some rules are duplicated?"

**Files Created**:
- `.claude/skills/z21-deployment/SKILL.md` - Complete deployment workflow

**Files Modified**:
- `/Users/<username>/Documents/projects/z21-Terminal/CLAUDE.md` - Simplified deployment sections

---

### 2026-01-17 - 🔄 **SPEED TABLE VIEWER: Cumulative Intelligent Recommendations** (v0.9.0)

**Status**: ✅ **MILESTONE ACHIEVED** - Iterative testing workflow with intelligent "fixed" detection

**Objective**: Transform single-session recommendations into cumulative historical analysis that persists across sessions but auto-clears when speeds are proven OK.

**Implementation Time**: ~6-8 hours (14 commits with multiple iterations on auto-select logic)

**Major Changes**:

1. **Cumulative Historical Data** (Backend):
   - `get_critical_events_by_speed()` now aggregates ALL sessions (removed `session_id` parameter)
   - Cumulative CRITICAL/WARNING counts provide complete problem picture
   - Commit: `08353ce`

2. **Intelligent "Fixed" Detection** (Backend):
   - Speed considered fixed if last tested session has ≥3 Δt events AND <20% CRITICAL rate
   - Fixed speeds excluded from recommendations (problem resolved)
   - Enables iterative workflow: adjust CV → retest → recommendation auto-disappears
   - Commit: `08353ce`

3. **Fixed ±1 CV Adjustment** (Backend - CRITICAL FIX):
   - **Bug**: Cumulative scaling caused massive adjustments (CV86 80→48 = -32!)
   - **User Insight**: "CV misconfiguration error is CONSTANT regardless of CRITICAL count"
   - **Fix**: Changed from `(critical_count // 5) * 2` to fixed `adjustment_magnitude = 1`
   - **Reasoning**: More CRITICALs = more confirmation, NOT bigger CV error
   - **Result**: Conservative iterative approach (adjust -1, retest, repeat)
   - Commits: `9729422`, `fc7b313`

4. **Non-Validated Session Display** (Frontend):
   - Show UI even when session not validated (was blocking entire UI)
   - Added amber badge "WAITING FOR FIRST ΔT" when session exists but no events yet
   - Backend returns latest session regardless of validation state
   - Commits: `6b8116a`, `7b89eab`

5. **Summary Cards Redesign** (Frontend):
   - **Removed**: "Problematic Speeds" card (redundant with Recommendations)
   - **Added**: "Fixed Speeds" card (positive feedback, green theme)
   - **Result**: Card 2 = actionable (what to do), Card 3 = success feedback (what you fixed)
   - Commit: `7e3f6a0`

6. **Step Prominence** (Frontend):
   - "Step 20 (CV86)" format with Step in white font-semibold
   - CV index secondary in gray parentheses
   - Horizontal layout preserved (user preference)
   - Commits: `880ab5a`, `0dd9b98`

7. **Auto-Select Consist** (Frontend - Multiple Iterations):
   - **Goal**: Avoid extra click when opening Speed Tuning tab
   - **Challenge**: Race conditions + wrong data source (cumulativeData has ALL history)
   - **Final Solution**: Use ONLY `reportsData.sessions[0].consists` (last validated session)
   - **Result**: Auto-selects whichever consist(s) ran most recently
   - Commits: `3602259`, `37a8966`, `77c5822` (debug), `0190c1a` (fix), `5118e21` (cleanup)

**Key User Insights Captured**:
- "if the adjustment keeps piling up on a single CV only, the smoothing problem remains" → Phase 2 requirement documented
- "manually I always go + or - 2 at most" → informed ±1 conservative approach
- "I liked the all-horizontal view from before!" → UI preference preserved

**Testing Results**:
- ✅ Cumulative recommendations aggregate historical data correctly
- ✅ Fixed detection works (speed 70% cleared after good session)
- ✅ Non-validated sessions show UI with amber badge
- ✅ Auto-select picks correct consist from last session
- ✅ ±1 adjustment prevents massive CV changes

**Documentation Updated**:
- `docs/SPEED_TABLE_VIEWER.md` - Added "🆕 2026-01-17 Updates" section
- Workflow example showing 3-session iterative testing
- Phase 2 smoothing requirement documented

**Commits**: 14 total (`08353ce` → `5118e21`)

**Files Modified**:
- `backend/services/analytics_db.py` - Cumulative queries + fixed detection
- `backend/services/speed_table_helpers.py` - Fixed ±1 adjustment
- `backend/routers/speed_table.py` - Latest session (any state)
- `web/src/components/charts/SpeedTableViewer.jsx` - UI improvements
- `web/src/components/AnalyticsPanel.jsx` - Auto-select consist logic
- `docs/SPEED_TABLE_VIEWER.md` - Feature documentation
- `CLAUDE.md` - This changelog entry

**Versioning Decision**: Tagged as **v0.9.0** (not v1.4)
- Current: Feature-complete Phase 1 (Speed Table Viewer read-only)
- Future v1.0.0: Phase 2 Auto CV Adjust with smoothing (full automation)
- Reasoning: 0.x = "stable but evolving", 1.0 = production-ready auto-tuning

---

### 2026-01-17 - 📄 **CSV Export JMRI-Compatible + Phase 2 Design Documentation**

**Status**: ✅ **COMPLETED**

**Objective**: Finalize Phase 1 CSV export for seamless JMRI DecoderPro import workflow + comprehensive Phase 2 design documentation

**Implementation Time**: ~3-4 hours (research JMRI import, refactor CSV export, write extensive Phase 2 docs)

---

#### Part 1: CSV Export JMRI-Compatible

**Research**: JMRI DecoderPro CSV import capabilities
- ✅ Confirmed: JMRI supports CSV import via File → Import → CSV
- ✅ Format required: Simple 2-column `CV,value` (no extra metadata)
- ⚠️ Historical bug: Quoted headers caused import failures (fixed in JMRI 5.x+)

**Changes**:
```javascript
// OLD (multi-column, not importable):
'JMRI Step,CV Index,Current Value,Suggested Value,Delta,Critical Count,Warning Count,Notes\n'
'20,86,128,126,-2,12,5,"Needs adjustment"\n'

// NEW (JMRI-ready):
'CV,value\n'
'86,126\n'
```

**Logic Update**:
- If CV has recommendation → use **suggested value** (optimized)
- If CV is OK → use **current value** (no change)
- Result: CSV contains speed table ready to apply directly

**UI Changes**:
- Button label: "Export CSV" → **"Export for JMRI"**
- Filename suffix: `_JMRI.csv` (clarifies purpose)
- Tooltip: Added JMRI menu path "(File → Import → CSV)"

**User Workflow** (zero friction):
1. Click "Export for JMRI" in Speed Table Viewer
2. Download `speed_table_consist_11_loco_7_JMRI.csv`
3. JMRI DecoderPro → File → Import → CSV → Select file
4. Write to decoder (ops mode or programming track)

**Commits**:
- Frontend: `web/src/components/charts/SpeedTableViewer.jsx` (lines 48-77, 237-241, 293)

---

#### Part 2: Phase 2 Design Documentation (Comprehensive)

**Documented in**: `docs/SPEED_TABLE_VIEWER.md` (new section ~400 lines)

**Topics Covered**:

1. **JMRI Checkpoint System** (How It Works)
   - Checkbox-based fixed points (user controls which steps)
   - Automatic linear interpolation between checkpoints
   - Edit behavior (modify checkpoint → all intermediate steps recalculate)
   - Mathematical formula with examples

2. **Checkpoint Strategy: Operational Speed Percentages**
   - **Key Insight**: Checkpoints should match controller usage (10%, 20%, ..., 100%)
   - **Default checkpoints**: Steps `[3, 6, 9, 12, 15, 17, 20, 23, 26, 28]`
   - **Rationale**: Users never command intermediate steps directly (only used by decoder during acceleration)
   - Mapping table: Percentage → DCC Speed → JMRI Step → CV Index

3. **The Rounding Problem** (Critical Design Decision)
   - **Issue**: Integer-only math prevents gradual adjustments from propagating
   - **Example**: Adjusting step 20 by -1 requires -3 to -4 iterations before adjacent steps change
   - **Solution**: Float precision internally, round only on display/export
   - **Benefits**: Mathematically accurate, gradual propagation works correctly, JMRI-compatible

4. **Implementation Plan** (Detailed)
   - UI changes: Checkpoint checkboxes, interactive editing, real-time preview
   - Data structure: Float precision state (`cvValuesFloat`)
   - Interpolation algorithm: Linear between checkpoints (code examples)
   - Edge cases: First/last checkpoint handling
   - Backend changes: Minimal (endpoint already complete)

5. **Features Roadmap**
   - Core (required): Checkpoint editing, float precision, interactive adjustment
   - Optional: Auto-apply to decoder, validation, undo/redo, preset curves

6. **Timeline Estimate**: 12-16 hours total effort

**Code Examples**: Complete JavaScript/JSX snippets for all major functions

**Benefits**:
- ✅ Zero ambiguity for future implementation
- ✅ Captures JMRI workflow understanding
- ✅ Documents float precision rationale (critical decision)
- ✅ Ready for Phase 2 kickoff (no rework needed)

---

**Files Modified**:
- `web/src/components/charts/SpeedTableViewer.jsx` - CSV export refactor
- `docs/SPEED_TABLE_VIEWER.md` - Phase 2 section (~400 lines added)
- `CLAUDE.md` - This changelog entry

**Key Insight Captured** (from user):
> "The active checkpoints by default must always be the ones corresponding to the speed percentages 10 20 30 40 etc, because when moving the locos we always use the percentage steps, which is what we always do, so we only interpolate the intermediate values"

**Result**: Phase 1 finalized (JMRI-ready export), Phase 2 fully designed and documented. Ready to implement when user validates Phase 1 in production.

---

### 2026-01-17 - 🎯 **Phase 2 User Approval Workflow Design**

**Status**: ✅ **DOCUMENTED**

**Objective**: Define semi-automatic CV adjustment workflow with user approval

**User Request**:
> "I prefer option 2 but I'd like the preview to be real-time on the bars anyway and then a final approve, option one is too granular, it's not rocket science"

**Approach Finalized**: Checkboxes + Real-Time Preview + Final Approval

---

#### Design Decisions

**What User Wanted**:
- ✅ Batch approval (not per-CV granular)
- ✅ Real-time preview on bars (visual feedback immediate)
- ✅ Single final approval (not rocket science)

**How It Works**:

1. **Recommendations List** (with checkboxes)
   - Default: All recommendations checked (opt-out model)
   - User unchecks recommendations they don't want to apply
   - Select All / Deselect All buttons

2. **Real-Time Preview** (on speed table bars)
   - Checked recommendation → Bar changes color immediately (blue → orange)
   - Checkpoint bars: Solid orange (direct modification)
   - Interpolated bars: Light orange (auto-calculated)
   - Unchecked → Bar reverts to blue (no change)
   - Tooltip: "Current: 128 → New: 127 (float: 126.67)"

3. **Impact Summary**
   - "2 checkpoints + 8 interpolated = 10 CVs will change"
   - User sees EXACTLY what will be modified before approval

4. **Final Approval Button**
   - "Apply 2 Selected Changes"
   - Disabled if no checkboxes selected
   - Opens confirmation dialog with summary

5. **Confirmation Dialog**
   - Summary: "2 checkpoint values, 8 interpolated, Total: 10 CVs"
   - Choose method: Export to JMRI CSV OR Write via POM (Z21)
   - Cancel button always available

**Benefits**:
- ✅ Not too granular (single approval, not per-CV)
- ✅ Visual feedback (bars change in real-time)
- ✅ Safe (confirmation dialog before write)
- ✅ Flexible (user can select/deselect)
- ✅ Simple ("not rocket science")
- ✅ WYSIWYG (bars show exact effect)

**Implementation Details**: Full code examples in `docs/SPEED_TABLE_VIEWER.md` (~200 lines added)
- State management (selected recommendations, projected CV values)
- Checkbox handlers (toggle, select all, deselect all)
- Real-time preview calculation (useEffect on selection change)
- Bar rendering with color coding (checkpoint vs interpolated)
- Apply button handler (confirmation dialog + export/write)

**Safety Features**:
- Visual validation (color-coded bars)
- Tooltip precision (shows float values)
- Confirmation dialog (summary before write)
- Optional warnings (monotonicity, large jumps, range check)
- Undo capability (reset to original values)

**User Experience Flow**: 5 steps documented
1. View recommendations (all checked by default)
2. Adjust selections (uncheck unwanted, bars update real-time)
3. Review visual preview (hover for exact values)
4. Click "Apply Selected Changes" (confirmation dialog)
5. Choose method (Export CSV or POM write)

**Files Modified**:
- `docs/SPEED_TABLE_VIEWER.md` - User Approval Workflow section (~200 lines)
- `CLAUDE.md` - This changelog entry

**Key Insight Captured**: Batch approval with real-time preview strikes optimal balance between safety and usability. Per-CV approval is overkill for simple CV adjustments.

**Recommendation Persistence Clarified**:
- Recommendations are **persistent** (calculated on-the-fly from cumulative historical data)
- Cancel button does NOT consume recommendations (they remain until resolved)
- Two resolution paths:
  1. Manual: User applies changes via JMRI/POM
  2. Automatic: New test session shows speed FIXED (< 20% CRITICAL rate)
- Iterative workflow: Apply -1 → test → if still problematic, apply -1 again
- Database: No changes on Cancel, recommendations recalculated from same historical events

**Files Modified**:
- `docs/SPEED_TABLE_VIEWER.md` - Recommendation Persistence section (~80 lines)
- `CLAUDE.md` - This clarification

---

## 📋 TODO / Future Enhancements
