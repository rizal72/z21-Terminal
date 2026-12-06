# Backend Conventions and Traps

The rules the backend code follows, and the mistakes that have cost the most time. Each one
is cheaper to respect than to debug.

## Layout

```
backend/
  main.py              app, lifespan, background tasks, WebSocket endpoints
  dependencies.py      shared runtime state, read through getters
  routers/             one APIRouter per subject (status, config, roster, analytics, ...)
  services/            business logic and the database layer
  websocket_handlers/  ws_control.py, ws_tracking.py
  tracking/            YOLO and RTSP
  log_colors.py        the one prefix-to-colour map
```

Routers declare an `APIRouter` and are mounted in `main.py`; they never import `main`. Shared
state is reached through `dependencies.py`.

## Logging

Every log line goes through `log(prefix, message)` from `log_colors.py`. The prefix-to-colour
map lives there and nowhere else: changing a colour is one line in the `PREFIXES` dict and
every file follows. Never import an ANSI escape directly, and never invent a prefix (`[OK]`,
`[ERROR]`, `[WARN]`, `[WS]`, `[DETECT]`, `[GATE]`, `[SPEED]`, `[SETTINGS]`, ... are in the
map).

A `ColoredOutput` wrapper on `sys.stdout` prepends `[ERROR]` or `[WARN]` to a `print()` that
mentions those words and has no prefix already, which is why a stray `print()` still comes
out readable but slightly wrong. Prefer `log()`.

## ASCII only

Log messages, backend output and OpenCV overlays are ASCII. Two independent reasons:

- the Windows Task Scheduler console runs codepage 850, so UTF-8 comes out as mojibake; the
  startup script forces the codepage, but that only covers what it can control;
- OpenCV's `HERSHEY` font has no Unicode glyphs: an arrow, a delta or a checkmark drawn on
  the frame comes out as a box.

So: `[OK]` instead of a checkmark, `delta-t` instead of `Δt`, no emoji anywhere in backend
code or logs. Emoji are fine in the frontend JSX.

## Import cycles

Type-only imports go behind `TYPE_CHECKING` and runtime access goes through
`dependencies.py`. The pattern:

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from z21_manager import Z21Manager

_z21_manager: Optional["Z21Manager"] = None
```

`dependencies.py` imports the manager modules only under `TYPE_CHECKING`, so it can be
imported from anywhere (`routers/`, `websocket_handlers/`, `tracking_daemon.py`) while the
managers import it at runtime. Without the guard, `import dependencies` inside the manager
would close the loop and the app would fail at import time with a partially initialised
module.

State is read with `get_*()` and written with `set_*()` or `init_dependencies()`, called from
the lifespan. Routers take them with `Depends(get_...)`.

## The missing `global`

An assignment to a module-level name inside a function makes that name local for the whole
function unless the function declares `global`. The error is an `UnboundLocalError` on the
read before the assignment, and inside a WebSocket handler it is swallowed by the connection
loop: the socket closes and there is no traceback in the log, which looks like a client
problem.

This happened in `websocket_endpoint()` with `tracking_daemon_ws`: `global tracking_daemon_ws`
was missing, the handler crashed, and the tracking daemon stopped receiving speed updates
while locomotives were moving. Adding the declaration was the whole fix.

Rules:

- prefer passing state as a parameter (that is why `ws_control.handle_ws_control` takes the
  maps by argument) over mutating a module global;
- when a module global must be assigned, declare `global` at the top of the function, in the
  same form as the existing ones (`health_check_z21` does this for the three health-check
  variables);
- if a WebSocket closes for no visible reason, check for this first, then for an un-awaited
  coroutine.

## Background tasks

The Z21 health check, the function-state poll and the tracking daemon are asyncio tasks
started in the lifespan. They hold their own state and log through `log()` with a prefix in
the map.

- The health check requires two consecutive failures before declaring the Z21 offline; one
  timeout is not an outage.
- Blocking I/O (an RTSP open, a `.read()`) on the event loop delays every command, stop
  included. `tracking_daemon.py` still does this; `docs/FUTURE_IDEAS.md` has the plan.
- `uvicorn --reload` with a video viewer open hangs at "Waiting for connections to close",
  because the MJPEG stream never ends. Restart by hand instead.

## Decisions and dead ends

- **One log helper, one colour map**: before, each module imported the colour constants it
  needed, and changing a prefix meant editing five files. The dict replaced it, and no module
  should reintroduce a local colour.
- **Dependencies through getters instead of importing `main`**: importing `main` from a
  router creates a cycle and makes the router untestable.
- **Passing state into a WebSocket handler as arguments**: the alternative, mutating module
  globals in the handler, is exactly the bug above.
- **ASCII everywhere in output**: Unicode in logs and overlays looked better on the Mac and
  broke on Windows and on the video. Not worth it.
