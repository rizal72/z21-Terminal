Historical, kept as a record. Not current.

# Log Refactoring - Final Design

**Date**: 2026-01-09
**Status**: ✅ **COMPLETED** (commit 99d46cf, merged to main 040458e)

## Goal
Full refactoring of the logging system from a "low-level" approach (imported constants) to a centralized design pattern with PREFIX → COLOR mapping.

## Final Design Pattern

### File `backend/log_colors.py`:

```python
"""
ANSI color codes for log output prefixes and status keywords.
Compatible with dark and light terminal backgrounds.
Centralized mapping for easy maintenance.
"""

# Mapping PREFIX → COLOR (single source of truth)
PREFIXES = {
    '[INIT]': '\033[97m',    # White bright - startup (importante, alta visibilità)
    '[SHUT]': '\033[35m',    # Viola/Magenta normale - shutdown
    '[ERROR]': '\033[91m',   # Red bright - errori critici (file not found, connection failed, etc.)
    '[WARN]': '\033[93m',    # Yellow bright - warnings
    '[STOP]': '\033[91m',    # Red bright - emergency/stop commands
    '[CV]': '\033[91m',      # Red bright - operazioni CV critiche
    '[COMP]': '\033[95m',    # Magenta bright - auto-compensation
    '[VIRT]': '\033[36m',    # Cyan normale - virtual mode speed updates (frequente, tecnico)
    '[SYNC]': '\033[92m',    # Green bright - sync operations
    '[DETECT]': '\033[96m',  # Cyan bright - YOLO detection/tracking (era [TRACK])
    '[GATE]': '\033[94m',    # Blue bright - gate crossings
    '[WS]': '\033[34m',      # Blue normale - websocket connections
    '[OVFL]': '\033[95m',    # Magenta bright - overflow
}

RESET = '\033[0m'

# Status keyword colors (unchanged)
STATUS_GREEN = '\033[92m'   # SYNCED
STATUS_YELLOW = '\033[93m'  # WARNING
STATUS_RED = '\033[91m'     # CRITICAL

def log(prefix, message):
    """
    Centralized logging with colored prefix.

    Args:
        prefix: One of the keys in PREFIXES dict (e.g., '[ERROR]', '[INIT]')
        message: Log message text

    Example:
        log('[ERROR]', 'File not found')
        log('[INIT]', 'Backend starting...')
    """
    color = PREFIXES.get(prefix, '')
    print(f"{color}{prefix}{RESET} {message}")

def colorize_status(text: str) -> str:
    """
    Colorize status keywords in text (SYNCED, WARNING, CRITICAL).
    Unchanged from current implementation.
    """
    text = text.replace('SYNCED', f'{STATUS_GREEN}SYNCED{RESET}')
    text = text.replace('WARNING', f'{STATUS_YELLOW}WARNING{RESET}')
    text = text.replace('CRITICAL', f'{STATUS_RED}CRITICAL{RESET}')
    return text
```

### Usage in the files:

```python
# Opzione 1: Import funzione
from log_colors import log

log('[ERROR]', 'File not found')
log('[INIT]', 'Backend starting...')

# Opzione 2: Import modulo (SE serve accesso a RESET, colorize_status, etc.)
import log_colors

log_colors.log('[WARN]', 'Camera disconnected')
```

## Advantages of the new design

1. ✅ **Single source of truth**: Change a color in 1 single place (PREFIXES dict)
2. ✅ **Add a prefix easily**: Just add an entry to the dict
3. ✅ **Simpler import**: `from log_colors import log` instead of importing N constants
4. ✅ **Maintainability**: Future changes in 1 file instead of 5+ files
5. ✅ **Consistency**: Impossible to use the wrong colors for a prefix

## Changes compared to the current state

### New prefixes:
- **[ERROR]** - For critical errors (file not found, JSON invalid, connection failed)
  - Currently marked as [WARN] but they are real errors
  - Color: Red bright (91m) - high visibility

- **[STOP]** - For emergency stop and stop commands
  - Currently marked as [COMP] but they are not compensation
  - Color: Red bright (91m) - critical safety

### Renames:
- **[TRACK] → [DETECT]** - YOLO detection/tracking
  - Reason: "Track" is ambiguous (tracking vs track/railway track)
  - [DETECT] clearer and more understandable (loco detection)

### Changed colors:
- **[INIT]**: Cyan dim → **White bright** (97m)
  - Reason: Startup messages are important, high visibility on dark/light terminal

- **[SHUT]**: Cyan dim → **Purple** (35m)
  - Reason: Differentiate from other prefixes, shutdown is a special event

- **[WS]**: Cyan dim → **Blue normal** (34m)
  - Reason: Differentiate from other prefixes, network-related

- **[WARN]**: Cyan dim → **Yellow bright** (93m) ✅ ALREADY DONE
  - Reason: Warning must be visible, standard yellow

## Files to modify

### Backend files:
1. `backend/log_colors.py` - Full refactor with the new design
2. `backend/main.py` - Replace all print statements
3. `backend/z21_manager.py` - Replace all print statements
4. `backend/tracking_daemon.py` - Replace all print statements + [TRACK]→[DETECT]
5. `backend/tracking_manager.py` - Replace all print statements
6. `backend/config_loader.py` - Replace all print statements
7. `backend/video_feed.py` - Replace all print statements + errors → [ERROR]
8. `backend/tracking/yolo_tracker.py` - Replace all print statements + [TRACK]→[DETECT]
9. `backend/tracking/rtsp_handler.py` - Replace all print statements + errors → [ERROR]

### Pattern to replace:
```python
# OLD (low-level)
from log_colors import CYAN, CYAN_DIM, YELLOW, RESET
print(f"{CYAN}[TRACK]{RESET} message")
print(f"{YELLOW}[WARN]{RESET} message")

# NEW (centralized)
from log_colors import log
log('[DETECT]', 'message')
log('[WARN]', 'message')
```

### Special cases - Emergency stop:
```python
# OLD
print(f"{MAGENTA}[COMP]{RESET} Emergency stop: all consists stopped (compensation reset)")
print(f"{MAGENTA}[COMP]{RESET} STOP: both locos set to 0 (compensation reset)")

# NEW
log('[STOP]', 'Emergency stop: all consists stopped (compensation reset)')
log('[STOP]', 'STOP: both locos set to 0 (compensation reset)')
```

### Special cases - Critical errors:
```python
# OLD
print(f"{YELLOW}[WARN]{RESET} ERROR: Camera config not found")
print(f"{YELLOW}[WARN]{RESET} ERROR: Invalid JSON")
print(f"{YELLOW}[WARN]{RESET} Failed to connect to Z21")

# NEW
log('[ERROR]', 'Camera config not found')
log('[ERROR]', 'Invalid JSON in camera config')
log('[ERROR]', 'Failed to connect to Z21')
```

## Time estimate
- **Refactor log_colors.py**: ~5 minutes
- **Replace pattern in 9 files**: ~15 minutes
- **Manual test**: ~2-3 minutes
- **TOTAL**: ~20-25 minutes

## Important notes
- **White (97m)** works on dark/light terminal:
  - Dark terminal: bright white ⚪ (high visibility)
  - Light terminal: black/dark ⚫ (auto-converted for readability)

- **[VIRT]** stays Cyan normal (36m):
  - Very frequent log (every speed change)
  - Must not be too visible (technical, low priority)

- **colorize_status()** stays unchanged:
  - SYNCED/WARNING/CRITICAL keywords colored as before
  - Used for Δt status in COMP/SYNC logs

## Implementation priority
1. ✅ Refactor `log_colors.py` with the new design
2. ✅ Replace pattern in all 9 files
3. ✅ [TRACK] → [DETECT] rename
4. ✅ Emergency stop → [STOP]
5. ✅ Critical errors → [ERROR]
6. ✅ Manual test of log output

---

## ✅ Implementation Completed (2026-01-09)

### Results

**Files refactored** (9 total):
- ✅ `backend/log_colors.py` - NEW file with PREFIXES mapping + log() helper
- ✅ `backend/config_loader.py`
- ✅ `backend/main.py`
- ✅ `backend/tracking/rtsp_handler.py`
- ✅ `backend/tracking/yolo_tracker.py`
- ✅ `backend/tracking_daemon.py`
- ✅ `backend/tracking_manager.py`
- ✅ `backend/video_feed.py`
- ✅ `backend/z21_manager.py`

**Commit**: `99d46cf` - refactor: centralized logging system with PREFIX→COLOR mapping
**Merged to main**: `040458e`

### Changes Made

1. **New centralized design**:
   - Single source of truth: `PREFIXES = {[PREFIX]: COLOR}` dict
   - Helper function: `log(prefix, message)`
   - Simplified import: `from log_colors import log`

2. **New prefixes**:
   - `[ERROR]` - Critical errors (Red bright 91m)
   - `[STOP]` - Emergency stop (Red bright 91m)

3. **Renames**:
   - `[TRACK]` → `[DETECT]` - Clearer for YOLO detection

4. **Updated colors**:
   - `[INIT]`: White bright (97m) - High startup visibility
   - `[SHUT]`: Purple (35m) - Distinctive for shutdown
   - `[WS]`: Blue (34m) - Network operations
   - `[WARN]`: Yellow bright (93m) - Standard warning

5. **Additional fixes**:
   - Auto-compensation toggle now saves to config.json
   - Log always visible (no longer under debug_enabled)
   - Prefix `[COMP]` for consistency

### Actual Time

**Estimated**: 20-25 minutes
**Actual**: ~25 minutes (using sed for speed + fixing syntax errors)

### Testing

- ✅ Backend restarted with uvicorn --reload
- ✅ All logs visible with the new colors
- ✅ Auto-compensation toggle with log and persistence
- ✅ Python syntax check passed on all files

### Confirmed Benefits

- ✅ Maintainability: change a color in 1 place instead of 5+ files
- ✅ Consistency: impossible to use the wrong colors for prefixes
- ✅ Scalability: adding a new prefix = 1 line in the dict
- ✅ Clean imports: 1 import instead of N constants

---

**Final decision**: Approved for implementation → ✅ COMPLETED
**Next step**: Proceed with the full refactoring → ✅ DONE
