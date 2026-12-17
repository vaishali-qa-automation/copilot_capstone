---
name: checkpoint-protocol
description: How orchestrators track phase state, approvals and iteration limits for a story using scripts/checkpoint.py. Use at the start of every phase and whenever a human approves or requests changes.
---

# Checkpoint protocol

State for each story lives in `docs/stories/<STORY-ID>/checkpoint.json`. **Only** change it through the CLI.

## Phases and statuses
Phases: `requirements, architecture, design_review, planning, implementation, review, verify, pr`
Statuses: `pending -> in_progress -> awaiting_approval -> approved` (or `changes_requested`, `blocked`).

## Commands
```bash
python scripts/checkpoint.py init <STORY>                         # idempotent
python scripts/checkpoint.py status [<STORY>]                     # where are we?
python scripts/checkpoint.py set <STORY> <PHASE> --status in_progress
python scripts/checkpoint.py set <STORY> <PHASE> --status awaiting_approval --output docs/stories/<STORY>/requirements.md
python scripts/checkpoint.py set <STORY> <PHASE> --status approved
python scripts/checkpoint.py iterate <STORY> <PHASE>              # call on each revision loop; exit 3 = limit exceeded
python scripts/checkpoint.py require <STORY> requirements architecture design_review planning   # exit 1 if any not approved
python scripts/checkpoint.py task <STORY> T-001 --status done     # implementation task tracking
```

## Phase loop (orchestrator)
1. `set ... in_progress` -> invoke the worker subagent.
2. Validate the worker's `RESULT` block and that the output file exists.
3. `set ... awaiting_approval --output <file>` -> present a short summary and ask the human: **Approve / Request changes / Stop**.
4. Approve -> `set ... approved` -> commit the artifact -> next phase.
5. Request changes -> `set ... changes_requested` -> `iterate`. If exit code is 3, STOP and ask the human how to proceed. Otherwise re-invoke the worker in REVISE/FIX mode with the human's feedback verbatim.

## Iteration limits (default)
requirements 3 (clarification rounds + revisions), architecture 2, design_review 2, planning 2, implementation 3 (per fix cycle), review 3, verify 3, pr 2.

## Resuming
On every start run `status`; resume at the first phase that is not `approved`. A phase left `in_progress` or `awaiting_approval` is re-presented to the human, not silently redone.
