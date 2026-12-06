# Consist Manager UI

The dashboard screen that lists, creates, edits and deletes consists without JMRI and without
editing a file. It writes the `consists` document of the stored configuration (Postgres `config`
table, see `DATABASE_POSTGRES.md`); this page covers how the screen and its API behave, not what
the fields mean, which is `CONSISTS.md`.

## Header and mobile menu

On desktop the header keeps inline actions, including the Consists button. Below 768 px the header
shrinks to logo, hamburger, emergency STOP and the three status icons, and the secondary actions
(Consist Manager, Add Controller, Reload Roster, Keep Screen Awake) move into a right-hand
slide-in panel (`MobileMenu.jsx`).

The split is the decision: STOP and the status icons must never be behind a menu, everything else
can be. STOP sits in the middle of the mobile header so it stays where the thumb expects it, and
the menu closes on backdrop click.

## The modal

`ConsistManagerModal.jsx` loads `GET /api/consists` when it opens and renders one
`ConsistCard.jsx` per consist: lead and rear names, the assigned tracking gates, a mode badge
(Virtual / DCC), an auto-compensation badge, and the current Δt when tracking is running. Create
and edit share `ConsistForm.jsx`.

Fields in the form:

- Consist address (the DCC address that names the consist and, in DCC mode, becomes CV19).
- Lead and rear locomotive, picked from the roster by address.
- Tracking gates: which gates this consist crosses.
- Advanced, gate tracking mode: reference locomotive (lead or rear) and, when the gates are two
  distinct crossings rather than a symmetric pair, which of them is the reference gate and which
  the adjust gate. Clearing either selector to "all" returns the consist to symmetric timing.
  This is the control that writes `gate_assignment` in the config.
- Advanced, recommendation threshold: how many current-session events the speed-table
  recommendations need before trusting the current session over history. The form suggests a
  lower value for asymmetric gates, since they produce one crossing per lap instead of two.
- Virtual mode: the mode described in `VIRTUAL_CONSIST_MODE.md`.

## API

- `GET /api/consists` returns each consist merged with its runtime state, plus `gates` and two
  compatibility views (`tracking_assignments`, `reference_locos`) built from the same document so
  older callers keep working.
- `POST /api/consists`, `PUT /api/consists/{address}`, `DELETE /api/consists/{address}` write the
  config document, write CV19 when the mode changes, refresh the shared roster in place and
  broadcast the new initial state to every client. They do not restart anything.
- `POST /api/restart-daemon` stops and starts the tracking daemon. The UI calls it after a save
  because the YOLO tracker reads the consist document at daemon start: a change to addresses or
  gates needs the restart, a mode-only change does not.

Two details that are easy to break:

- The refresh mutates `main.consist_data` and `main.locomotive_data` in place (clear and update)
  instead of rebinding them, because broadcast, WebSocket handlers and dependencies all hold the
  same object. Rebinding leaves every consumer on the stale copy.
- After a CRUD the manager's own state is reconciled field by field, keeping runtime values
  (speed, direction, Δt, function states): a save must not stop the train.

Creation requires both a lead and a rear address. The config schema and the tracker tolerate a
`rear_address` of null, but the API refuses it, and a lone locomotive does not need a consist
entry: it is driven from its own panel.

## Decisions and dead ends

- **A modal with cards, not inline editing in the header**: the consist set changes rarely, the
  header is permanent and already crowded.
- **Hamburger menu on mobile rather than a second header row**: nine elements did not fit, and a
  wrapping header pushed STOP away from its place.
- **Config document instead of `gate_config.json`, no reload prompt**: the old flow edited a JSON
  file and asked the user to restart the daemon to apply it; the save now reaches the database and
  the restart is issued by the UI itself.
- **"Single locomotive" entries** were planned as consists with a null rear and dropped: every
  consumer (consist data, gate timing, mode toggle) assumes two locomotives.
