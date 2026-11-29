# agent-hq

A personal dashboard for tracking your AI agents, chats, and scheduled jobs: what needs you, what is running and on what, what is queued, and what finished and when.

Agent HQ started as a Space inside Muse. This repo is its harness-agnostic home: the Muse version is one distribution, and the data model and snapshot format are designed to outlive any single harness.

## The idea in one paragraph

Every agent harness keeps its state in a different place, so "is my agent still working, and on what?" has no single answer. Agent HQ defines one snapshot format (see `spec/SPEC.md`, section 3) that any collector can emit: sessions in lanes (Needs You, Running, Scheduled, Queued, Done), a primary-agent status tile, a work queue, and timeline events with real start and end times. Anything that can produce that JSON can feed the dashboard, with no LLM in the loop for the mechanical layer.

## Screenshots

Demo data only — a fictional workspace, seeded into a throwaway demo instance. No real data appears in these captures.

![Agent HQ board, desktop](docs/images/board-desktop.png)

![Agent HQ timeline, 24 hour lookback with Now at the right edge](docs/images/timeline-desktop.png)

![Agent HQ board, iPhone](docs/images/board-iphone.png)

## Use it with Muse today

1. Copy the `muse-skill/` folder into your Muse custom skills folder as `~/workspace/custom-skills/agent_hq_dashboard/` (the folder must contain `SKILL.md` and `skill.yaml` at its top level).
2. Ask your Muse to build your Agent HQ.
3. Your Muse gathers your real chats, agent runs, and scheduled jobs, builds the Space against your own environment, and wires refresh on open plus an hourly background floor.

Nothing in this repo contains anyone's personal data. Each user gets their own instance built against their own agents.

## Repo layout

- `spec/SPEC.md` — the full specification: data model, snapshot JSON v1, refresh protocol, presentation and mobile rules. Harness-neutral.
- `muse-skill/` — the installable Muse skill (build recipe) plus its copy of the spec.
- `scripts/collect_snapshot.py` — a reference zero-token collector that assembles the mechanical layer of a snapshot (job definitions, phase ranges from logs, goals) from plain files. Read its output before relying on it; layouts differ per machine.

## Roadmap

- Now: Muse distribution (Space plus skill), snapshot schema v1.
- Next: adapters for other harnesses (session log files, issue tracker APIs, system schedulers) emitting the same snapshot JSON.
- Later: a local-first standalone web app that renders any conforming snapshot, so the dashboard runs with no Muse involved.

## License

To be decided.
