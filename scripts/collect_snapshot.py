#!/usr/bin/env python3
"""No-token mechanical snapshot collector for Agent HQ (spike POC).
Reads ONLY plain files a shell script can reach:
  - cron projection .md files (frontmatter: id/title/enabled/owner/schedule)
  - ~/memory/YYYY-MM-DD.md coordinator phase reports (text, regex-parsed)
  - ~/workspace/goals/*/GOAL.md (goal titles)
Writes snapshot.json. No agent tools, no LLM, no network.
"""
import json, re, sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

HOME = Path.home()
PT = ZoneInfo("America/Los_Angeles")
today = datetime.now(PT).strftime("%Y-%m-%d")

# --- 1. Cron projections ---
cron_files = []
for root in [HOME/"workspace/cron.d", HOME/"workspace/system-cron.d"]:
    cron_files += list(root.rglob("*.md"))
for g in (HOME/"workspace/goals").glob("*/crons"):
    cron_files += list(g.rglob("*.md"))
crons, seen = [], set()
for f in cron_files:
    if "_archive" in str(f):
        continue
    txt = f.read_text(errors="replace")[:2000]
    m = dict(re.findall(r"^(id|title|enabled|owner):\s*(.+)$", txt, re.M))
    if not m.get("id") or m["id"] in seen:
        continue
    seen.add(m["id"])
    every = re.search(r"every:\s*(\S+)", txt)
    daily = re.search(r"schedule_key:\s*(\S+)", txt)
    crons.append({"id": m["id"], "title": m.get("title", ""), "enabled": m.get("enabled") == "true",
                  "owner": m.get("owner", ""), "cadence": (every.group(1) if every else (daily.group(1) if daily else ""))})

# --- 2. Coordinator phases from today's memory log (start from heading, end from 'complete HH:MM') ---
phases = []
log = HOME/f"memory/{today}.md"
if log.exists():
    for line in log.read_text(errors="replace").splitlines():
        h = re.search(r"coordinator phase.*?(\d{2}:\d{2}) PT", line, re.I)
        if h:
            end = re.search(r"complete[d]?\s+(\d{2}:\d{2}) PT", line, re.I)
            phases.append({"label": "Bran coordinator phase", "start": h.group(1),
                           "end": end.group(1) if end else None,
                           "summary": line.strip()[:160]})

# --- 3. Goals ---
goals = []
for g in sorted((HOME/"workspace/goals").glob("*/GOAL.md")):
    first = g.read_text(errors="replace").splitlines()[0].lstrip("# ").strip()
    goals.append({"slug": g.parent.name, "title": first})

snap = {"generated_at_local": datetime.now(PT).isoformat(timespec="seconds"),
        "source": "plain python script (filesystem only, no agent tools, no LLM)",
        "counts": {"cron_jobs_active_projections": len(crons), "cron_jobs_enabled": sum(c["enabled"] for c in crons),
                   "coordinator_phases_today_in_memory_log": len(phases), "goals": len(goals)},
        "crons": crons, "coordinator_phases_today": phases[-6:], "goals_sample": goals[:5]}
out = Path(__file__).parent / "snapshot.json"
out.write_text(json.dumps(snap, indent=1))
print(json.dumps(snap["counts"], indent=1))
print("sample cron:", json.dumps(crons[0]) if crons else None)
print("sample phase:", json.dumps(phases[-1])[:220] if phases else None)
print("wrote", out)
