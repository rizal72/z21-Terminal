# Analytics

The event log behind the Analytics dashboard: what the tracker records, how a session is defined, and
how the dashboard turns thousands of events into readable charts.

## Data flow

```
YOLO tracking -> gate crossing -> AnalyticsLogger (async, buffered)
                                        |
                                        v
                           Postgres (pi4), sessions + events
                                        |
                                        v
                          frontend, on demand (no push)
```

`AnalyticsLogger.log_event()` only appends to a `deque` of 1000: it never awaits the database on the
tracking path. The buffer is flushed at 100 events and by a background loop every 10 s. A flush takes
the batch and empties the buffer before writing, under a lock, because two concurrent flushes would read
the same batch and write it twice. Events and the session's `event_count` are written in one
transaction, so a retry after a failure cannot duplicate a batch. A failed flush puts the events back at
the front of the buffer and logs `Event flush failed, N events kept`; the newest give way only if the
buffer is full.

The database is optional for running trains: when it is unreachable, events queue up, analytics
endpoints return an error instead of blocking the UI, and train control keeps working
(`DATABASE_POSTGRES.md`).

## What a session is

A session is one continuous run, and it is the unit of validation. A page load opens one; a refresh, a
disconnect or a long idle closes it.

- The daemon creates an `AnalyticsLogger` when it starts, and the logger creates the session row at
  once with `validated = 0`. The session id is the local timestamp, `YYYYMMDD_HHMMSS`.
- The session becomes valid at the first Δt calculation, meaning both locomotives of a consist passed
  their gates. This is the only signal of a real coordinated run.
- Closing a session writes `end_time`; a session that never validated is deleted with its events,
  because brief movements and false starts are noise, not history.
- The session closes when the last dashboard client disconnects, when the daemon stops, and when it
  stays idle for `analytics.session_idle_timeout_minutes` (default 30). The idle check runs every
  minute: a validated session counts from its last Δt, an unvalidated one from its start. A closed
  session is followed immediately by a new logger, so the next event belongs to a fresh session.
- The lock holder is the writer. On a host that lost the advisory lock, the logger does nothing at
  all: no session, no events (`DATABASE_POSTGRES.md`, "One writer").

**A running backend with no client has no session.** The tracking daemon, and with it the logger and
its session row, starts when the first dashboard client connects (`TrackingManager.should_track()` is
"at least one WebSocket client"), not when the backend starts. So a backend left on with nobody
connected records nothing: no session, no events, no tracking, and nothing to clean up later. The
idle timeout above applies only while a client is connected and quiet. When the last client
disconnects the daemon stops and the session closes at once, and an unvalidated one is deleted; the
next client connection starts a new daemon and a new session.

**A page refresh is a session boundary**, deliberately. `App.jsx` posts
`navigator.sendBeacon('/api/close-session')` on `beforeunload`; the endpoint stops tracking, which
closes the session, and the reloaded page opens a new one. Fetch or XHR would be cancelled during
unload, so the boundary would depend on how fast the WebSocket reconnected: sometimes the old session
continued, sometimes a new one appeared. sendBeacon is queued by the browser and delivered anyway, so
the boundary is deterministic. One session = one page load, from open to refresh or close.

**Orphan cleanup happens at creation, not at close.** Before inserting its row, `_create_session()`
finds every session with `end_time IS NULL`, closes and validates the ones that have Δt events, and
deletes the ones that do not. This is what makes the single-open-session guarantee structural instead
of timing-dependent: a power loss, a `kill -9` or a network drop leaves an orphan that the next start
repairs, and valid data is recovered rather than lost. Cleanup at session creation also fixes the earlier
startup-cleanup attempt, which deleted the session the logger had just created.

## The data model

Two tables, `sessions` and `events`, plus an aggregates table for locomotive hours. The DDL, the JSON
shape of each event type and the query recipes live in `DATABASE_SCHEMA.md`.

| Table | Holds |
|---|---|
| `sessions` | one row per run: start, end, `validated`, `event_count` |
| `events` | timestamped rows, `event_type` plus a `jsonb` payload: `delta_t`, `speed_setting`, `loco_operating_time`, `yolo_performance` |
| `locomotive_stats` | running total of operating seconds and sessions per DCC address, updated at each stop, unbuffered |

The status thresholds (SYNCED / WARNING / CRITICAL) and the session idle timeout are configuration
values: they live in the stored configuration document, edited from the dashboard, not in code.

## Endpoints

All under `/api/analytics`, except the unload hook.

| Route | Purpose |
|---|---|
| `GET /current` | metadata of the running session, cheap enough to poll |
| `GET /session/{id}` | one session with all its events |
| `GET /cumulative` | every validated session, aggregate stats, and all events; `?tail=N` or `?maxPoints=N` |
| `GET /reports` | per-session aggregates for the Reports tab; `limit`, `consist_filter` |
| `GET /locomotive-stats` | operating hours per locomotive |
| `GET /speed-correlation` | Δt statistics bucketed by DCC speed (Speed Tuning) |
| `DELETE /events/{id}` | delete one `delta_t` event (YOLO false positive); other types are refused |
| `POST /api/close-session` | stop tracking, called by sendBeacon on unload |

Deleting a Δt event decrements the session `event_count` and invalidates the session if it was the
last one, then the Speed Table recommendations are recalculated on their next load.

## Downsampling

A year of running produces hundreds of thousands of events; a chart cannot draw them and a reader does
not need them. `GET /cumulative` takes one of two mutually exclusive parameters, both fed by
`analytics.max_chart_events` in the stored configuration (Settings, Analytics tab, hot reload):

- **Current view, `?tail=N`**: the last N events at full resolution. Recent data is what the owner is
  watching, so nothing is thrown away there.
- **Overview view, `?maxPoints=N`**: LTTB across the whole history. LTTB keeps the points that form the
  largest triangles, so peaks and valleys survive where uniform sampling flattened them.

Δt downsampling is not plain LTTB: `smart_downsample_delta_t()` removes every event with |Δt| ≥ 1.5 s
first, then spends the remaining budget on LTTB. **A CRITICAL event is never lost to sampling**, which
is the point of the chart. YOLO FPS uses plain LTTB; the operating-time chart is left alone because it
is an aggregate, not a timeline.

The counts used by the statistics cards are saved **before** downsampling, and the response carries
`total_delta_t_events` from that original count. Sampling is a rendering concern; a card that claims
"2 critical events" must not be computed from the sampled array. The frontend never learns that
sampling happened, so any new event type added to the endpoint must be sampled there too.

Reduction is logged only when it is significant (more than 10 percent or more than 100 events) and
only under debug, except for LTTB, whose line is always emitted when it fires: a silent 90 percent
drop is exactly the kind of thing that looks like missing data.

## The dashboard

Four tabs: **Current**, **Overview**, **Reports**, **Speed Tuning** (the last one is
`SPEED_TABLE_VIEWER.md`). `A` opens and closes the panel, the left and right arrows cycle through the
first three, and a consist filter (All / C10 / C11, from the configured consists) applies to cards and
lines. Colors come from a fixed cyclic palette indexed by the consist's position in the configured
order, so adding a consist shifts the colors of the ones after it. The panel is a desktop surface:
below 1024 px it warns and degrades.

### Cards are session-scoped, the Δt chart is not

The load-bearing design rule: **cards filter by session, the chart is one continuous timeline**.

In Current view the cards describe the running session and start from zero; in Overview they are
all-time totals. The Δt chart, in both views, shows all events of all sessions, scrollable back to the
first one and auto-scrolled to the newest, with the consist filter showing or hiding lines rather than
removing points. The reason is that the chart answers "how has this consist behaved over time", which
is a question with no session boundary.

Applying the session filter to the chart as well was tried and reverted: Current view then showed five
points from the last session, the chart stopped being scrollable, and auto-refresh attempts crashed the
WebSocket. Auto-refresh itself was dropped (manual Refresh only): a timer plus `ResponsiveContainer`
plus live data produced re-render loops, and an open socket is not a reason to recompute the chart.

### Chart structure

- **X axis**: wall-clock time in Current (`HH:MM:SS`, date labels in amber when the day changes), event
  index in Overview. Report dates are formatted `DD-MM-YYYY` for an Italian reader.
- **Tick density**: about 100 ticks (1 percent of the events), plus one forced at every day change.
  Fewer labels ("5 percent is still too little, only one clock time visible") was the original
  complaint; more than that only crowds the axis.
- **Tooltip**: exact date and time first, then Δt, status, gate pair and speed. Ticks cannot be placed
  on every event, so the tooltip is the only place where the exact time of most events is readable.
- **Horizontal scroll**: Current view draws the chart at 40 px per event inside an `overflow-x: auto`
  container, so it scrolls like a page instead of needing a zoom widget.
- **Y axis**: Δt in seconds, positive meaning the lead is ahead. The reference lines at 0, ±1.0 and
  ±1.5 are the status zones.
- **Session breaks**: optional, off by default. Each break costs extra `Line` components, and box-select
  zoom gets choppy with them on, so the fast path (one line per consist) is the default.

### YOLO performance charts

FPS over time is a time-series (all sessions, like the Δt chart). The confidence bar chart is a
snapshot: Current shows the running session only, Overview the latest data globally, and an empty chart
in Current simply means no `yolo_performance` event yet. A snapshot of history would be meaningless, so
the two chart kinds get opposite filtering rules.

Confidence is keyed by **DCC address, never by YOLO class id**: the class ids differ between the OBB and
standard models, and the owner switches models for testing, so class-keyed history would silently
break at every switch. Performance is logged every 5 s, not every frame: about 720 rows an hour instead
of 108000, with the same insight.

## Reports

Reports answers "when did this consist's behaviour change, and by how much": a session-by-session view
instead of a continuous timeline.

- **Session history table**: the last N validated sessions (N selected in the UI: 30, 50, 100 or 200;
  running sessions excluded). One row per session with duration, gate crossings, and per configured
  consist an average Δt (green below 1.0 s, amber to 1.5, red above) and a synced percentage. Clicking
  a row opens the detail modal. The consist filter removes sessions that did not run that consist,
  instead of showing empty cells.
- **Historical trend chart**: one line per consist of average Δt per session, on an **index X axis**
  with dates in the tick label. Dates as the axis key looked correct and was wrong: two sessions on the
  same day collapsed onto one X coordinate and the tooltip could only ever show one of them, so each
  session now has its own position. Points are clickable and open the same modal.
- **Session detail modal**: metadata, and per consist the crossings, average Δt, min/max range, a trend
  badge (LEAD FASTER above +0.2 s, REAR FASTER below -0.2 s, BALANCED between) and the status
  distribution with percentages. The thresholds are deliberately tighter than the SYNCED bounds: this
  badge answers "which end is running faster", not "was the run acceptable".
- **Aggregation lives in the backend** (`DataDB.get_reports_data`): per-session means, ranges, status
  counts and the trend are computed there from the rows, not in the browser, so the frontend only maps
  sessions to chart data. 30 sessions is roughly 15 to 30 KB of JSON and a few dozen SVG elements.

Two traps in this tab are worth remembering. The backend returns consist ids as **strings** (they are
`jsonb` keys), while `trackingConfig.consists` keys are numbers after `Object.keys().map(Number)`, so a
lookup with the numeric id silently returns `undefined` and the table shows N/A for every consist.
Convert one side. And the event count shown for a session is the sum of the per-consist gate crossings,
not the row count of `events`: the session also holds `yolo_performance`, `speed_setting` and
operating-time rows, and counting those made the column meaningless.

Still open, none of them planned: sortable columns, pagination or a load-more for the table, CSV export
of the table, tracking the speed setting alongside the Δt of each session, a date-range filter, and
side-by-side session comparison.

## Decisions and dead ends

- **Recharts Brush for zoom and pan**: state reset on every parent re-render, and controlling it from
  state was buggy and complex. Dropped for horizontal scroll. The actual cure was memoisation
  (`React.memo` + `useMemo` around filtered events, chart data and width), which also made the Brush
  work later; the lesson is that the re-render was the bug, not the Brush.
- **Plotly migration** to get independent traces: a test page worked, real data did not. Sparse events
  over 30 hours of timeline drew a vertical spike pattern, the chart was illegible, and the bundle was
  5.5 MB against Recharts' 658 KB. Reverted; session-boundary breaks were not worth a chart nobody can
  read.
- **Line breaks at session boundaries, eight attempts**: separate `data` arrays per `Line` (all
  segments stacked on the left, legend duplicated), a unified dataset with null boundaries, double
  nulls, numeric X axis with segments, markers with `undefined`, markers with `NaN`, and
  `connectNulls={false}` (which also broke lines on the other consist's natural nulls). The root cause
  is architectural: every `Line` must read the parent `LineChart`'s single `data` array, so Recharts
  cannot tell "null because it is the other consist" from "null because the session ended".
- **The working shape for session breaks**: one shared data array with a per-segment dataKey
  (`delta_t_c10_seg0`, `delta_t_c10_seg1`, …), and one `Line` per consist and segment;
  `legendType="none"` on segments after the first keeps the legend to one entry per consist. Separate
  dataKeys on one array are supported, separate data props are not. It shipped, then became an optional
  toggle because ten-plus `Line` components made box-select drag choppy.
- **Box-select zoom**: Recharts ignores `domain` on a categorical X axis, so zoom filters the displayed
  data rather than setting a domain; mouse-move is throttled to 50 ms or every `Line` re-renders at
  screen rate. A second Y axis (Current view) requires an explicit `yAxisId` on **every** reference
  line and area, or they vanish. Rotated axis labels cannot be nudged with `offset` (it moves them
  horizontally, the wrong direction) and `dx`/`dy` are pixel-based and not responsive: default
  positioning was accepted as good enough.
- **Clickable chart points must use `activeDot`, not `dot`**: the delete-event interaction hangs off the
  active dot. The event `id` also has to travel in the chart data, or the click has nothing to name.
- **Uniform "one event every N" sampling** was replaced by LTTB plus critical-event preservation; it
  flattened exactly the peaks the chart exists to show. `sample_events()` survives unused.
- **Auto-refresh and live session duration** were rejected as too complex: WebSocket churn and
  `ResponsiveContainer` re-render loops for a refresh button the owner can press.
- **Chart width must stay a number, not a string**, for the scrollable Current view: `ResponsiveContainer`
  resizes a string width to the parent and kills the horizontal scroll.
- **A startup zombie cleanup** deleted the session the logger had just created; the race is why cleanup
  moved to the end of `close_session()` and then, more robustly, to the start of `_create_session()`.
- **An un-awaited async log call drops everything silently**: a `log_event()` call without `await` in
  the WebSocket handler printed its data to the console and wrote zero rows, which read like a broken
  database. `await` at the call site, or the call never happens.
- **One configuration document**: the dashboard writes one complete document to the database and reads
  it back whole; merging the seed back in at read time would resurrect deleted entries
  (`DATABASE_POSTGRES.md`, "Configuration").
