#!/usr/bin/env python3
"""PostToolUse: after an edit, syntax-check .py files and scan for secrets; feed problems back to the agent."""
import py_compile
import re
import sys
from pathlib import Path

sys.path.insert(0, __file__.rsplit("scripts", 1)[0] + "scripts")
from _common import collect_paths, emit, is_edit_tool, read_payload, tool_input, tool_name  # noqa: E402

SECRETS = [
    r"AKIA[0-9A-Z]{16}", r"ghp_[A-Za-z0-9]{36}", r"github_pat_[A-Za-z0-9_]{50,}",
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"(?i)(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]",
]


def main():
    p = read_payload()
    if not is_edit_tool(tool_name(p)):
        return
    problems = []
    for path in set(collect_paths(tool_input(p))):
        f = Path(path)
        if not f.is_file() or f.stat().st_size > 1_000_000:
            continue
        if f.suffix == ".py":
            try:
                py_compile.compile(str(f), doraise=True)
            except py_compile.PyCompileError as e:
                problems.append(f"Syntax error in {path}: {str(e).splitlines()[-1]}")
        text = f.read_text(encoding="utf-8", errors="ignore")
        for pat in SECRETS:
            if re.search(pat, text):
                problems.append(f"Possible secret in {path} (matches {pat[:28]}...). Remove it and use an env var.")
                break
    if problems:
        emit("PostToolUse", additionalContext="SDLC hook findings - fix before continuing:\n- " + "\n- ".join(problems))


if __name__ == "__main__":
    main()
