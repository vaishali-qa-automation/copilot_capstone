#!/usr/bin/env python3
"""PreToolUse guard: blocks dangerous commands, secret-file edits, and code edits before planning is approved."""
import re
import sys

sys.path.insert(0, __file__.rsplit("scripts", 1)[0] + "scripts")
from _common import (collect_paths, emit, is_edit_tool, read_payload, story_checkpoints,  # noqa: E402
                     tool_input, tool_name)

DANGEROUS_CMDS = [
    (r"git\s+push\b.*(--force|--force-with-lease|\s-f\b)", "force-push is blocked"),
    (r"git\s+push\b.*\b(main|master)\b", "pushing directly to main/master is blocked - use a feature branch and a PR"),
    (r"git\s+add\b.*\.env\b(?!\.example)", "never stage .env files"),
    (r"rm\s+-rf\s+(/|~|\$HOME)(\s|$)", "destructive delete is blocked"),
    (r"(curl|wget)\b.*\|\s*(sh|bash|python3?)\b", "piping downloads into a shell is blocked"),
    (r"chmod\s+-R?\s*777", "chmod 777 is blocked"),
]
SECRET_FILES = re.compile(r"(^|/)(\.env(\..+)?|id_rsa|id_ed25519|credentials|.*\.pem|.*\.key)$")
SECRET_OK = re.compile(r"\.env\.(example|sample|template)$")
CODE_DIRS = re.compile(r"(^|/)(src|tests)/")


def deny(reason: str):
    emit("PreToolUse", permissionDecision="deny", permissionDecisionReason=reason)
    sys.exit(0)


def planning_approved() -> bool:
    return any(cp["phases"]["planning"]["status"] == "approved" for _, cp in story_checkpoints())


def main():
    p = read_payload()
    name, ti = tool_name(p), tool_input(p)

    cmd = ti.get("command")
    if isinstance(cmd, str):
        for pat, why in DANGEROUS_CMDS:
            if re.search(pat, cmd):
                deny(f"Blocked by SDLC guard: {why}.")

    if is_edit_tool(name):
        for path in collect_paths(ti):
            if SECRET_FILES.search(path) and not SECRET_OK.search(path):
                deny(f"Blocked by SDLC guard: '{path}' looks like a secrets file. Use .env.example with placeholders.")
            if CODE_DIRS.search(path) and not planning_approved():
                deny("Blocked by SDLC guard: no story has an approved implementation plan yet. "
                     "Finish phases 1-4 with planning-orchestrator (python scripts/checkpoint.py status) before writing code.")


if __name__ == "__main__":
    main()
