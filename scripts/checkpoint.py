#!/usr/bin/env python3
"""Checkpoint manager for the agentic SDLC pipeline (stdlib only).

One checkpoint file per story: docs/stories/<STORY-ID>/checkpoint.json
Agents MUST use this CLI instead of hand-editing the JSON.

  python scripts/checkpoint.py init <STORY>
  python scripts/checkpoint.py status [<STORY>]
  python scripts/checkpoint.py get <STORY> [<PHASE>]
  python scripts/checkpoint.py set <STORY> <PHASE> --status S [--output PATH ...] [--note TEXT]
  python scripts/checkpoint.py iterate <STORY> <PHASE>        # exit 3 when over the limit
  python scripts/checkpoint.py require <STORY> <PHASE> [<PHASE> ...]   # exit 1 if not approved
  python scripts/checkpoint.py task <STORY> <TASK_ID> --status pending|in_progress|done|blocked
"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

PHASES = ["requirements", "architecture", "design_review", "planning",
          "implementation", "review", "verify", "pr"]
STATUSES = ["pending", "in_progress", "awaiting_approval",
            "changes_requested", "approved", "blocked"]
TASK_STATUSES = ["pending", "in_progress", "done", "blocked"]
# Max revision loops per phase before the orchestrator must escalate to the human.
DEFAULT_LIMITS = {"requirements": 3, "architecture": 2, "design_review": 2, "planning": 2,
                  "implementation": 3, "review": 3, "verify": 3, "pr": 2}


def root() -> Path:
    return Path(os.environ.get("SDLC_DOCS_ROOT", "docs/stories"))


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def cp_path(story: str) -> Path:
    return root() / story / "checkpoint.json"


def load(story: str) -> dict:
    p = cp_path(story)
    if not p.exists():
        sys.exit(f"No checkpoint for {story}. Run: python scripts/checkpoint.py init {story}")
    return json.loads(p.read_text(encoding="utf-8"))


def save(story: str, data: dict) -> None:
    data["updated"] = now()
    p = cp_path(story)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def check_phase(phase: str) -> None:
    if phase not in PHASES:
        sys.exit(f"Unknown phase '{phase}'. Valid: {', '.join(PHASES)}")


def cmd_init(a):
    p = cp_path(a.story)
    if p.exists():
        print(f"Checkpoint exists: {p}")
        return
    data = {
        "story": a.story, "created": now(), "updated": now(),
        "phases": {ph: {"status": "pending", "iterations": 0, "limit": DEFAULT_LIMITS[ph],
                        "outputs": [], "note": "", "updated": None, "approved_at": None}
                   for ph in PHASES},
        "tasks": {},
    }
    save(a.story, data)
    (root() / a.story / "input").mkdir(parents=True, exist_ok=True)
    print(f"Created {p}")


def cmd_set(a):
    check_phase(a.phase)
    d = load(a.story)
    ph = d["phases"][a.phase]
    ph["status"] = a.status
    ph["updated"] = now()
    for o in a.output or []:
        if o not in ph["outputs"]:
            ph["outputs"].append(o)
    if a.note is not None:
        ph["note"] = a.note
    ph["approved_at"] = now() if a.status == "approved" else None
    save(a.story, d)
    print(f"{a.story}/{a.phase} -> {a.status}")


def cmd_iterate(a):
    check_phase(a.phase)
    d = load(a.story)
    ph = d["phases"][a.phase]
    ph["iterations"] += 1
    ph["updated"] = now()
    over = ph["iterations"] > ph["limit"]
    if over:
        ph["status"] = "blocked"
    save(a.story, d)
    print(f"ITERATION {ph['iterations']}/{ph['limit']} for {a.phase}" + ("  LIMIT_EXCEEDED" if over else ""))
    sys.exit(3 if over else 0)


def cmd_require(a):
    d = load(a.story)
    missing = [p for p in a.phases if (check_phase(p) or d["phases"][p]["status"] != "approved")]
    if missing:
        print("NOT APPROVED: " + ", ".join(missing))
        sys.exit(1)
    print("OK: all required phases approved")


def cmd_task(a):
    d = load(a.story)
    d["tasks"][a.task_id] = {"status": a.status, "updated": now()}
    save(a.story, d)
    print(f"{a.story}/{a.task_id} -> {a.status}")


def cmd_get(a):
    d = load(a.story)
    if a.phase:
        check_phase(a.phase)
        d = d["phases"][a.phase]
    print(json.dumps(d, indent=2))


def cmd_status(a):
    stories = [a.story] if a.story else sorted(p.parent.name for p in root().glob("*/checkpoint.json"))
    if not stories:
        print("No stories yet.")
        return
    for s in stories:
        d = load(s)
        print(f"\n{s}")
        for ph in PHASES:
            x = d["phases"][ph]
            print(f"  {ph:<14} {x['status']:<18} loops {x['iterations']}/{x['limit']}")
        if d["tasks"]:
            done = sum(1 for t in d["tasks"].values() if t["status"] == "done")
            print(f"  tasks: {done}/{len(d['tasks'])} done")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init"); s.add_argument("story"); s.set_defaults(f=cmd_init)
    s = sub.add_parser("status"); s.add_argument("story", nargs="?"); s.set_defaults(f=cmd_status)
    s = sub.add_parser("get"); s.add_argument("story"); s.add_argument("phase", nargs="?"); s.set_defaults(f=cmd_get)
    s = sub.add_parser("set"); s.add_argument("story"); s.add_argument("phase")
    s.add_argument("--status", required=True, choices=STATUSES)
    s.add_argument("--output", action="append"); s.add_argument("--note"); s.set_defaults(f=cmd_set)
    s = sub.add_parser("iterate"); s.add_argument("story"); s.add_argument("phase"); s.set_defaults(f=cmd_iterate)
    s = sub.add_parser("require"); s.add_argument("story"); s.add_argument("phases", nargs="+"); s.set_defaults(f=cmd_require)
    s = sub.add_parser("task"); s.add_argument("story"); s.add_argument("task_id")
    s.add_argument("--status", required=True, choices=TASK_STATUSES); s.set_defaults(f=cmd_task)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
