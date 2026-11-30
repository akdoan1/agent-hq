# Agent HQ — Specification v1

A portable spec for a personal agent-operations dashboard inside Muse. An implementation is a fullstack Space (web artifact) plus one hourly scheduler job. Everything below was extracted from a working instance built and iterated on 2026-11-28, and each rule marked HARD was learned from a real defect in that build.

## 1. Purpose and non-goals

- Purpose: answer three questions at a glance. What needs the user. What is running right now, and on what. What finished, and when.
- Non-goal: a live feed. The board is a snapshot with an honest as-of time, refreshed on open and hourly. Do not promise real-time state.
- Non-goal: controlling agents from the page. The page requests actions (refresh, side chat) and Muse fulfils them. Label every such control as a request.

## 2. Data model

### sessions (one row per board item)

- `id` — stable slug, keyed to the item's source identity. Stability matters because dispositions key off it.
- `title` — short user-facing name.
- `lane` — one of `needs_you`, `running`, `scheduled`, `done`.
- `type` — one of `chat`, `phase`, `scheduled_job`, `release`, `benchmark`, `action_item`. HARD: type must be grounded in the item's actual source, never guessed. The refresh writes it for every row it saves.
- `status_label` — short state text shown on the card, for example "Waiting, resets Dec 1".
- `detail` — one to three sentences shown in the detail sheet, plus a `source` line naming where the item came from and, for chats, the exact sidebar chat name to look for.
- `started_at`, `ended_at`, `due_at`, `next_at` — ISO timestamps, all optional. HARD: never invent a time. An item with no recorded time is shown as a point marker or listed off-axis, never given a fabricated duration.

### dispositions (separate store, keyed by session id)

- `state` — one of `cleared`, `deferred`, or null.
- `deferred_until` — date, when deferred.
- `status_override` — user-set status label from the Update control.
- `note` — user note from the Update control.
- HARD: dispositions live in their own table and snapshot saves never touch it. A refresh replaces sessions wholesale and the board applies dispositions on top at read time. A cleared item must never reappear in Needs You after a refresh, a deferred item returns on its own when its date lapses, and both cleared and deferred items stay visible in their own sections with Restore and Un-defer.

### timeline_events

- `id`, `label`, `kind` (same type vocabulary as sessions), `started_at`, `ended_at`, plus `lane` for coloring.
- One row per completed or running unit of work with a real start and end. Releases and benchmark runs are events too, labeled with their result where one exists, for example a recall score.

### coordinator_status (single row, the primary-agent tile)

- `populated` — false until a live refresh has written the tile.
- `as_of` — the tile's own timestamp, distinct from the board snapshot time.
- `status` — `running`, `idle`, or `unknown`.
- `current_issue`, `current_title`, `current_activity`, `phase_started_at` — the running phase's task, in one line.
- `last_completed_label`, `last_completed_at` — for the idle presentation.
- `watchdog_last_run_at`, `watchdog_last_result` (including failures), `watchdog_next_run_at`.
- HARD: every snapshot save must include a coordinator object, and its fields must come from that same refresh's live check of the agent records and the watchdog job status. Seed or carried-over values must never render as current. Before the first live write the tile shows a plainly worded "Not yet refreshed" state.
- HARD: elapsed sanity cap. Agent phases on a roughly 10 minute watchdog cycle run about 3 to 6 minutes. If a supposedly running phase shows an elapsed over 15 minutes, treat it as finished, fall back to the idle presentation, and never display multi-hour elapsed for a phase. Enforce at save time, at read time, and in the client.

### queue_items

- `kind` — `bran_queue` style work-queue rows generalized as `work_queue`, plus `upcoming_run` and `deferred`.
- Work queue rows: `title`, `source_ref` (for example an issue number), `group_label` (the epic or parent), `position` in pickup order, `is_next` flag on exactly one row.
- Upcoming run rows: `title`, `source_ref` (the schedule name), `fires_at`.
- Presentation rule: a queue, not an inbox. Ordered, next-up first, each row only title, source, and when it moves. No per-item prose summaries.

### side_chat_requests

- `id`, `title`, `context`, `status` (`pending`, `done`, `dismissed`), `created_at`.
- Created by the Request side chat control. Muse polls or is told about pending rows, creates the side chat with `chat.create` seeded with the context, and marks the row done.

### snapshot_meta (single row)

- `as_of` — when the current snapshot was taken.
- `checked_state` — one short paragraph of what the refresh actually checked, in plain words.

## 3. Snapshot JSON (the portable seam)

A refresh produces one JSON object. Any collector, agent or plain script, that can emit this shape can feed the dashboard. This is the format to standardize for non-Muse harnesses.

```json
{
  "as_of": "2026-11-28T15:25:00-08:00",
  "checked_state": "Checked chats, agent runs, and job status at 3:24 PM PT.",
  "sessions": [
    {
      "id": "coordinator-phase-1519",
      "title": "Coordinator phase",
      "lane": "running",
      "type": "phase",
      "status_label": "Running",
      "detail": "Working the issue queue in priority order.",
      "source": "Watchdog run, 3:19 PM PT",
      "started_at": "2026-11-28T15:19:11-08:00",
      "ended_at": null,
      "due_at": null,
      "next_at": null
    }
  ],
  "timeline_events": [
    {
      "id": "phase-1119",
      "label": "Coordinator phase, #89 multi-hop analysis",
      "kind": "phase",
      "lane": "done",
      "started_at": "2026-11-28T11:19:11-08:00",
      "ended_at": "2026-11-28T11:29:04-08:00"
    }
  ],
  "coordinator": {
    "status": "running",
    "current_issue": "#12",
    "current_title": "Benchmarks",
    "current_activity": "Running the per-category breakout.",
    "phase_started_at": "2026-11-28T15:19:11-08:00",
    "last_completed_label": "Phase, #93 fusion sweep",
    "last_completed_at": "2026-11-28T15:12:00-08:00",
    "watchdog_last_run_at": "2026-11-28T15:13:42-08:00",
    "watchdog_last_result": "success",
    "watchdog_next_run_at": "2026-11-28T15:29:11-08:00"
  },
  "queue_items": [
    {
      "kind": "work_queue",
      "title": "Benchmarks",
      "source_ref": "#12",
      "group_label": "#57 Beat the benchmark epic",
      "position": 1,
      "is_next": true,
      "fires_at": null
    }
  ]
}
```

## 4. Actions the Space declares

- `getDashboard` — returns snapshot meta, sessions with dispositions applied, timeline events, coordinator status, queue items, and pending side chat requests.
- `saveSnapshot` — replaces sessions, timeline events, and queue items wholesale from a snapshot JSON. Rejects a payload with no coordinator object. Never touches dispositions or side chat requests.
- `refreshSnapshot` — the rebuild itself. In the reference implementation this spawns a background agent task that checks live state (chats, agent runs, job status, the work queue) and calls `saveSnapshot`. The scheduler and the page both call this one action, so every refresh path is identical.
- `setDisposition` — sets or clears a session's cleared or deferred state, with a date for defer.
- `updateSessionDetails` — sets a session's status override and note.
- `requestSideChat` — inserts a pending side chat request from a title and context.
- `updateRequestStatus` — marks a side chat request done or dismissed. Called by Muse after fulfilling it.

## 5. Refresh protocol

- Primary: refresh on open. When the Space mounts and the snapshot is older than 5 minutes, fire `refreshSnapshot` once. Dedupe on the client (once per mount, never while one is pending) and on the server (a refresh started under 10 minutes ago is returned, not duplicated).
- Floor: one hourly scheduler job fires `refreshSnapshot` so the board never drifts more than about an hour while unopened. The runtime scheduler dispatches Space actions deterministically, so the floor job is a `space_action` cron, not an agent cron.
- HARD: do not raise the background cadence. A faster timer is pure token overhead because each refresh is an agent run, and running state changes on the watchdog rhythm of the user's own agents, so no fixed timer beats refresh on open.
- Manual: the Request refresh button calls the same action. Label it as a request, since fulfilment is a background task, not an instant reload.
- Each refresh checks, at minimum: chat list and status, recent and active agent runs, status of every user-owned scheduled job (last run, result, next run), the primary coordinator or agent and its watchdog or supervisor job, and the external work queue if one exists (for example GitHub Issues through the user's own scripts or connector).

## 6. Board presentation

- Two tabs. Board first, Timeline second. Search, lane filter, and sort sit above both tabs and apply to whichever is showing, with per-tab state kept separately.
- Board lanes in order: Needs You, Running (primary-agent tile pinned at its top), Scheduled, Queued / Upcoming, Recently Done, then Deferred and Cleared sections.
- Classification rule: Needs You holds only items that need a decision, a credential, or a physical action from the user. Things merely waiting on a date, a reset, or another system belong in Scheduled with a "Waiting" status label. Getting this wrong trains the user to ignore the lane.
- Sorting, different per tab. Board: priority (Needs You first), most recently active, due soonest, alphabetical. Timeline: start newest, start oldest, longest duration, by lane, alphabetical.
- Recently Done ordering and pagination (HARD): the Done lane is always sorted by grounded completion time, most recently completed first — the item's recorded completion or finish time (the session's recorded last activity for completed work, or the matching timeline event's end time). The board-wide sort select does not reorder this lane. An item with no recorded completion time sorts after every timestamped item, keeping its existing relative order among untimestamped items; never invent a completion time to place one. The lane is paginated at 10 items per page with a compact footer showing the total completed count, the current page and total pages, and Previous and Next controls (Previous disabled on page 1, Next disabled on the last page); the footer appears only when more than one page exists. Search and the lane and type filters filter the completed set before sorting and pagination. The page resets to 1 whenever a new snapshot lands or the search or filter state changes, and clamps to the last valid page if the completed set shrinks.
- Recently Done ordering: the Recently Done lane is always sorted by grounded completion time, newest first, regardless of the general Board sort. Use the item's verified completed, finished, or closed timestamp (or the end of its matching timeline event); never invent a completion time. Completed items with no grounded completion timestamp sort after timestamped items, keeping their existing relative order.
- Recently Done pagination: show 10 completed items per page so the lane cannot grow unbounded. When more than 10 completed items match the active search and filters, show a compact pagination footer with the matching total, the visible range, the current page and page count, and Previous and Next controls. Apply search and filters before sorting and pagination, reset to page 1 when the search, filters, or snapshot change, and clamp the current page when the matching set shrinks.
- Filtering on both tabs: multi-select lane chips, multi-select type chips, text search, all composing with sort, plus a show and hide toggle for Deferred and Cleared on the Board and a one-tap clear-all whenever filters are active.
- Item controls on every card and in the detail sheet: Update, Defer (tomorrow, next week, or a picked date), Clear, and Request side chat.
- Detail sheet: full detail, source line, the sidebar chat name for chat items, and the item's type.

## 7. Timeline presentation

- One clock for all work, not only completed work. Completed items are bars spanning their real start to end. Running items are bars from their start to the right edge, with a visually distinct in-progress cap. Items with only a point time (most Needs You and Scheduled items) are diamond markers at that moment. Items with no time inside the window are listed under a "Not on this clock" heading, never placed by guesswork.
- Axis: a lookback ending at now. Now is the right edge and is labeled with the snapshot time. Views are Last 24 hours and Last 7 days, meaning trailing windows ending at the snapshot time, not calendar days or weeks.
- Rows colored by lane with a legend. The lane filter and search filter rows. Scheduled items in the future fall outside a lookback view, which is expected and needs no warning.

## 8. Mobile requirements (verified on iPhone, 390 by 844)

- HARD: page scroll width must equal the viewport width, zero horizontal overflow. Clip overflow at the page level and keep every fixed-width element inside its container.
- Timeline axis labels must sit fully inside the chart. Drop a tick label rather than let two labels collide or clip at the edges.
- Every control at least 44px tall. Header action buttons go full width on phones.
- Sheets (detail, update, defer, side chat) cap at 92dvh with internally scrolling content, bottom padding that respects the safe-area inset, and a sticky footer holding the primary actions so they are reachable without scrolling.
- Test at 390px wide before calling any layout work done. A desktop-only check missed every defect above in the reference build.

## 9. Mechanical collection (optional, zero-token layer)

- A plain script can collect part of the snapshot with no model involved: scheduled job definitions from their projected files, coordinator or agent phase ranges parsed from daily memory or log files, goal titles, and issue close times from the user's issue tracker scripts.
- A reference collector ships with the skill at `scripts/collect_snapshot.py`. Run it once and read its JSON before relying on it, since file layouts differ per user.
- Known limits, verified 2026-11-28: live running state and job last and next run times have no script-readable source in Muse, and Spaces expose no script-callable write path. A script therefore prepares snapshot fragments, and an agent or the Space's own scheduler-fired action still performs the save. Do not promise a fully script-driven sync.

## 10. Packaging notes

- For Muse users: distribute this spec plus the companion skill. Each user builds their own instance against their own chats, jobs, and queues. A built Space does not transfer between users, because its actions, schedules, and data bind to one environment, and fullstack Spaces cannot be published to a public link.
- For non-Muse use: keep the data model and the snapshot JSON, replace the collectors with adapters per harness (session log files, issue tracker APIs, system schedulers), and serve the same board as a local-first web app. The snapshot JSON in section 3 is the integration seam.
