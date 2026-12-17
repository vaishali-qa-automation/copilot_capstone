#!/usr/bin/env python3
"""SessionStart: tell the agent where each story stands so orchestrators can resume."""
import sys

sys.path.insert(0, __file__.rsplit("scripts", 1)[0] + "scripts")
from _common import emit, read_payload, story_checkpoints  # noqa: E402


def main():
    read_payload()
    lines = []
    for story, cp in story_checkpoints():
        nxt = next((ph for ph, x in cp["phases"].items() if x["status"] != "approved"), None)
        state = "all phases approved" if nxt is None else f"next/open phase: {nxt} ({cp['phases'][nxt]['status']})"
        lines.append(f"- {story}: {state}")
    if lines:
        emit("SessionStart", additionalContext="SDLC checkpoints found:\n" + "\n".join(lines) +
             "\nOrchestrators resume from the first phase that is not approved.")


if __name__ == "__main__":
    main()
