"""Shared helpers for SDLC hooks (stdlib only). Hooks receive JSON on stdin."""
import json
import sys
from pathlib import Path

PATH_KEYS = {"filepath", "path", "file", "files", "uri", "target", "filename"}
EDIT_HINTS = ("edit", "create_file", "createfile", "write", "replace_string", "apply_patch", "insert")


def read_payload() -> dict:
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def tool_name(p: dict) -> str:
    return str(p.get("tool_name") or p.get("toolName") or "")


def tool_input(p: dict) -> dict:
    ti = p.get("tool_input") or p.get("toolInput") or {}
    return ti if isinstance(ti, dict) else {}


def is_edit_tool(name: str) -> bool:
    n = name.lower()
    return any(h in n for h in EDIT_HINTS)


def collect_paths(obj, key=""):
    """Yield path-like strings from a tool_input structure."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from collect_paths(v, k.lower())
    elif isinstance(obj, list):
        for v in obj:
            yield from collect_paths(v, key)
    elif isinstance(obj, str) and key in PATH_KEYS:
        s = obj.replace("\\", "/")
        if s.startswith("file://"):
            s = s[7:]
        yield s


def story_checkpoints():
    for p in sorted(Path("docs/stories").glob("*/checkpoint.json")):
        try:
            yield p.parent.name, json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue


def emit(event: str, **fields):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **fields}}))
