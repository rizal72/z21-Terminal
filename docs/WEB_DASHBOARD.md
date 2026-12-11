# Web Dashboard

Mobile-first dashboard for controlling locomotives over the Z21 LAN protocol. In
production the PC serves everything from port 8000; on the Mac, Vite and the backend stay
separate in development. HTTPS exposure and deployment are covered in
`docs/GPU_DEPLOYMENT.md`.

## Development startup

```bash
z21              # backend (8000) e Vite (5173) in due pane tmux
z21-backend      # solo backend
z21-frontend     # solo Vite
z21-kill         # chiude la sessione
z21-terminal     # controller CLI
```

The aliases live in `~/.bash_aliases`. `z21` creates a tmux session (`z21`) with the
backend on top and the frontend below: `Ctrl-b d` detaches, `z21` reattaches, `z21-kill`
closes it. It works in any terminal, Ghostty included, because it does not depend on
iTerm2.

Addresses: `http://localhost:5173` locally, `http://<ip-lan>:5173` from an iPad or phone.

## Development and restarts

- Frontend (`.jsx`, `.css`): Vite HMR updates on its own, no restart needed.
- Backend (`.py`): the backend must be restarted; HMR does not touch it.

With `--reload` active and a video viewer open, the reload hangs on "Waiting for
connections to close", because the MJPEG stream never closes: the backend has to be
stopped and started again by hand. Stopping it loses the open session that has no Δt yet.

## Stack

Frontend: Vite, React 18, Tailwind CSS 3.4, fonts Outfit (display), Manrope (body),
JetBrains Mono (numbers). Backend: FastAPI, WebSocket, Uvicorn, the project's Z21 library
for the protocol.

Tailwind stays on 3.4: version 4 (the `@tailwindcss/postcss` plugin) did not work with
this configuration and 3.4 is enough.

## Why the backend port stays 8000

2026-11-09. The only reason to move it was the 404 line that vLLM discovery leaves in the
log when it probes `127.0.0.1:8000`; the rule that keeps that discovery off neutralises
it, so there is no functional problem.

Measured cost of a move: seven places between code and config (`App.jsx` builds the URLs
by hand, the three `vite.config.js` proxies, `start-backend.ps1`,
`scripts/pc/z21-profile.ps1`, `backend/main.py` and `backend/tracking_daemon.py`), two
lines in `~/.bash_aliases`, one firewall rule on the PC, four `tailscale serve` mappings
(two on the PC, two on the Mac), plus the PWA and bookmarks tied to the `:8000` origin.

It reopens only if a real service contends for the port. In that case the work is the
single-source refactor (port in the stored configuration, read by the backend, Vite and the
aliases, with `App.jsx` deriving the origin from `window.location`), not replacing the
number in seven places.

## Structure

```
backend/    main.py, z21_manager.py, routers/, services/, websocket_handlers/, tracking/
web/src/    App.jsx, components/, hooks/useWebSocket.js, index.css
```

`App.jsx` is the main component with the controller layout; `ConsistController.jsx`
controls one consist; `useWebSocket.js` holds the connection and the reconnection.

## Control

- speed 0-126 with a touch slider (48 px thumb) and forward/reverse direction
- F0-F28 with ON/OFF state; F0 goes to lead and rear, F1-F28 to the lead only
- lockable and momentary functions (auto-release after 800 ms)
- emergency stop (track power on/off)
- initial state sync from the Z21 and broadcast to all connected clients
- auto-reconnect with exponential backoff

The function state shown on reload comes from the backend, not from a local copy: the
backend re-reads it from the Z21 every 2 s while a browser is open, so a function pressed
from another throttle shows up by itself within that time (details in
`docs/JMRI_INTEGRATION.md`).

## Locomotive selector

Locomotives and consists are chosen from a single control that shows the image, the name
and a chevron; on a phone the list becomes a full-screen sheet. The native `<select>` has
disappeared from every selector, because an `<option>` can only contain text. Components
and assets: `docs/LOCO_IMAGES.md`.

## Gate Editor

It opens with the E key or from the toolbar. Gates are dragged by the centre, rotated from
the handle above and resized from the four corners (the opposite corner stays fixed, the
displacement calculation accounts for rotation, minimum size 20 px). The coordinate space
is the camera's (1280x720, aligned with YOLO tracking) and the video dimensions exclude the
letterbox bars. Saving writes to the database, no file. Desktop and tablet only: hidden
below 768 px. Component: `web/src/components/GateEditor.jsx`.

## Video

- toolbar with descriptive buttons: "Δt Panel", "Debug", "Edit", "Audio"
- "Audio" turns on the camera microphone, off on every page load
  (`docs/REMOTE_VIDEO.md`, "Camera audio")
- image height capped at 70% of the viewport (`maxHeight: 70vh`), so it fits on screen
  together with the header; a taller window, for example full screen without the browser
  toolbar, shows it bigger
- Debug toggle (D key) synced with the backend: the backend is the source of truth, so it
  does not get out of sync

## Assistant

A floating button at the bottom right opens a chat panel that answers questions about the layout
(a CV, a decoder reset, a manual, the notes on a locomotive) with its sources. It only reads. The
chat service, the agent and the model key live in the sibling project `z21-OpenSearch`, on the
Mac; the dashboard knows two endpoints of it, `/health` and `/chat`, and nothing else. Components:
`web/src/components/ChatWidget.jsx`, `web/src/utils/chatClient.js`, `web/src/utils/chatKeyGuard.js`.

- **Optional, and off by default.** The widget exists only when `VITE_CHAT_URL` is set in
  `web/.env.local` (the service's base URL on the tailnet). The file is ignored by git because the
  repository is public. Without the variable nothing is drawn and the dashboard is unchanged. It is
  read at build time, so a host that serves a built page needs it in its own `web/.env.local`
  before `npm run build`.
- **No key in the dashboard, ever.** A `VITE_` variable is compiled into the page and readable by
  anyone who opens it, so the widget sends no credential: the service holds the model key.
- **Off is visible.** The button turns grey when `/health` does not answer `ready` within 3 s (checked
  on load, every 30 s while the tab is visible, after a failed question) and says how to start the
  service. With the Mac asleep or the search block stopped, nothing else changes.
- **One question at a time.** The answer arrives whole, in about 8 s, and the widget gives up
  after 70 s. A failed question goes back into the input for a retry, unless something else was
  typed there meanwhile. Collapsing the panel keeps the conversation; a reload loses it.

### Keyboard while the panel is open

The dashboard binds letters, digits, Tab and the arrows to trains and test mode, so a sentence typed
into the chat would otherwise act on them. While the panel is open, wherever the focus is, **no
dashboard shortcut fires and Escape closes the panel**: it is the key people press to close a
window, so it must not cut the track power at the same time. The stop button in the header is the way
to stop. Collapsed, the keyboard behaves as before, Escape as emergency stop included.

- **One listener, before the dashboard's.** A capture-phase `keydown` listener on `window` asks the
  guard (`chatKeyGuard.js`) and stops the event before `App.jsx`, `ConsistController.jsx` and
  `AnalyticsPanel.jsx` see it. Keys typed inside the widget are stopped at its own root instead, so
  the input still receives them, and only while the panel is open: after Escape closes it the focus
  stays on the round button, and the next Escape must still reach the emergency stop. Nothing in `App.jsx` knows about the widget: an earlier version
  made Escape the emergency stop from the chat input too, and the contract changed.
- **A held Escape never reaches the stop.** The press that closes the panel starts key repeats that
  arrive after the panel is gone; the guard swallows them (`event.repeat`) until a fresh press
  arrives. It does not wait for the key release, because a lost release would leave the emergency
  stop disabled.
- **The panel does not use `useEscapeToClose`.** The guard closes it, and it is also closed with
  its button, which gives the focus back to the assistant button.
- **Synthetic keys pass.** The Test button dispatches a synthetic `T`; only real key presses
  (`isTrusted`) are stopped.
- **Checked offline** by `node test/check_chat_widget.mjs` (guard and client logic, no browser). The
  real propagation in a browser has to be tried by hand: with the panel open, type a sentence with
  digits, press Tab and the arrows (nothing moves), then Escape, tapped and held (the panel closes
  and the track stays powered); closed, Escape cuts the power as before.

## Design "Control Room Noir"

Palette in `tailwind.config.js`: `control-black` `#0a0a0a` background, `control-dark`
`#1a1a1a` panels, `control-grey` `#2a2a2a` borders, `signal-amber` `#ff9500` accent,
`signal-red` `#e63946` danger, `signal-green` `#06d6a0` active state, `track-steel`
`#64748b` secondary text. Grain texture on the panels, glow on the amber indicators, 48 px
touch targets, staggered fade-in.

### Scrollbar

`::-webkit-scrollbar` in `web/src/index.css` is the main implementation, not a fallback:
8 px, `track-steel` thumb, `signal-amber` hover. Measured contrast: 3.66:1 on
`control-dark`, 4.16:1 on `control-black`, 7.92:1 on hover (WCAG 1.4.11).

The standard `scrollbar-color` / `scrollbar-width` properties were measured and discarded
(2026-11-14, Chromium 152, not tried on Safari): `scrollbar-color` alone is enough for the
WebKit rules to be ignored and the bar to go back to the macOS overlay one (gutter 0,
visible only while scrolling, no hover), and `scrollbar-width` only accepts
`auto | thin | none`, so the 8 px cannot be declared. For the same reason
`html { overflow-y: scroll }` stays: it is what keeps the layout steady when a modal locks
the body.

To be reopened only if a browser stops supporting `::-webkit-scrollbar`: the bar goes back
to the native one, without breakage.

## Solved traps

- **Safari on Mac does not animate with `transition-all` if shadow and animation
  disappear**: removing `shadow-lg` and `animate-glow` from `.status-indicator` made the
  transition jump (a delay of ~1 s and then a snap), while Chrome and Safari iOS did not
  suffer from it. Fix: always keep `shadow-lg` on the element and `animate-glow` on its
  `.on` state. Even if the values do not change, they must be present.
- **Horizontal overflow on iPhone 13 mini**: the cause was the `<select>` with long options
  ("Consist 10: ...") widening the content beyond the viewport, not the overall layout.
  Fix: `overflow-hidden` on the flex container, `min-w-0` and `max-w-full` on the select,
  `text-ellipsis` and `width: 100%`. The `transform: scale(0.6)` that was there before
  masked the symptom.
- **Shortcut text overflowing**: a single text block replaced by `whitespace-nowrap`
  chunks inside a `flex-wrap`.

## Decisions and dead ends

- **Two controllers side by side (consist 10 and 11)** instead of a single selector: that
  is the real use case, iPad on one consist and phone on the other, and the dual layout
  stays.
- **Function state read from the backend, not the client**: the alternative, a local copy,
  came back OFF on reload and got out of sync between devices.
- **Functions on the consist, not the locomotive**: F0 to lead and rear, F1-F28 to the
  lead. Explanation and rationale in `docs/CONSISTS.md`.
- **`scale(0.6)` to fit the layout on iPhone**: discarded. It treated the symptom (the
  dropdown), not the cause.
- **`overflow-x: hidden` on the container**: discarded, it hid the overflow but broke the
  sticky header.
- **Reduced padding and scattered `max-w-full`/`min-w-0`**: no effect, because the
  container was still 166% wide.
- **Negative percentage margins**: they do not compensate for the phantom space of a
  `transform`.
- **Frontend deploy**: always requires `npm run build` on the PC, because `dist/` is never
  in git (`docs/GPU_DEPLOYMENT.md`).
- **`tailscale serve`** exposes the dashboard over HTTPS; frontend and WebSocket on
  different ports (`docs/GPU_DEPLOYMENT.md`).

## Dashboard or JMRI

The two are complementary, not alternatives. JMRI/DecoderPro for configuration
(programming track, CVs, creating a locomotive); the dashboard for daily use (control,
automation, mobile view). The dashboard does not require JMRI to be on: it reads the
stored configuration. Details: `docs/JMRI_INTEGRATION.md`.
