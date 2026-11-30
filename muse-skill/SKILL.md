# Agent HQ dashboard

Build and maintain a Space that shows the user's agents, side chats, and scheduled jobs on one board. Follow the full specification in [the Agent HQ spec](references/SPEC.md) for the data model, the snapshot JSON, and every rule marked HARD.

## Gather the user's real state first

- Read the user's current chats with `chat.list`, recent and active agent runs with `subagent.list`, and scheduled jobs with `cron.list` and `cron.status` before you design anything.

- Identify the user's primary recurring agent, if one exists, and the supervisor or watchdog job that respawns it, because that pair gets the dedicated tile at the top of the Running lane.

- Find the user's external work queue, such as a GitHub Issues queue worked by an agent, and note the pickup order and the epic or parent grouping.

- Build the first snapshot only from state you actually checked, and stamp it with the time you checked it.

## Build the Space

- Create the dashboard as a fullstack Space with `artifact.create_web_fullstack`, in the sidebar, with a glanceable widget target.

- Declare the actions from section 4 of the spec, including `getDashboard`, `saveSnapshot`, `refreshSnapshot`, `setDisposition`, `updateSessionDetails`, and `requestSideChat`.

- Store dispositions in their own table, separate from the snapshot tables, and apply them at read time so no refresh can undo a clear, a defer, or a note.

- Refuse a snapshot save that carries no coordinator or primary-agent object, so a partial refresh cannot blank the tile.

- Seed the board from your checked snapshot through the save action, never with invented stand-in items.

## Wire the refresh

- Set the Space to refresh on open when the snapshot is older than 5 minutes, deduped on the client and the server, with a visible status strip that shows the snapshot time, its age, and whether a refresh is running.

- Add one hourly background rebuild as a floor, fired by the runtime scheduler as a Space action, and leave that cadence alone in later edits unless the user asks.

- Talk the user out of a faster background timer, because every refresh is an agent run and running state changes on the rhythm of their own agents, so refresh on open beats any fixed cadence.

- Write the refresh instructions so every refresh rechecks live state, writes a grounded type for every item, rewrites the primary-agent tile from that same check, and records what it checked in plain words.

## Get the classification right

- Put an item in Needs You only when it needs a decision, a credential, or a physical action from the user.

- Put items that are merely waiting on a date, a quota reset, or another system in Scheduled with a Waiting status label, even when they first appear next to genuine blockers.

- Correct a misclassification in the data and in the refresh instructions together, so the next refresh does not drift the item back.

## Verify before you call it done

- Open an item's detail sheet and use each control once, then run a full snapshot save and confirm the clear, the defer date, and the note all survived.

- Check the timeline at phone width and confirm the axis labels sit inside the chart, running bars reach the Now edge, and timeless items sit under the off-clock heading instead of a guessed position.

- Verify the whole Space at 390px wide, confirm zero horizontal overflow, 44px controls, and sheets that cap at 92dvh with a sticky action footer and safe-area padding.
- Check Recently Done: the first card is the completed item with the latest recorded completion time, untimestamped items sit after timestamped ones, and with more than 10 completed items the lane pages at 10 per page with a total count, a page indicator, and Previous and Next controls that disable at the ends.

- Test the primary-agent tile with a stale running phase and confirm it falls back to the idle view instead of showing an elapsed longer than 15 minutes.

- Check Recently Done with more than 10 completed items: the first item has the latest grounded completion time, later pages continue in newest-first order, and the pagination footer reports the matching total and page count without overflowing at 390px wide.

- Report what you verified, what is still seeded or unpopulated, and the snapshot time, in plain words.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Offer the in-chat widget version first when the user only wants to test whether they will look at a dashboard at all, and promote it to a Space only when they ask to open it outside the chat.

- Point the user at the mechanical collector in `scripts/collect_snapshot.py` when they ask for more frequent sync without token use, and explain which parts a script can collect and which parts still need an agent, per section 9 of the spec.
