# Agentic SDLC - Automated Documentation Sync

This repository is delivered through GitHub Copilot agent mode. Agents do the work; the human approves every phase.

## Pipeline (8 phases, 2 orchestrators)
| Orchestrator | Phases | Artifacts (all under `docs/stories/<STORY-ID>/`) |
|---|---|---|
| `planning-orchestrator` | 1 Requirements -> 2 Architecture -> 3 Design Review -> 4 Implementation Planning | `requirements.md`, `architecture.md`, `design-review.md`, `impl-plan.md` |
| `delivery-orchestrator` | 5 Implementation -> 6 Review -> 7 Verify -> 8 PR | code in `src/`, tests in `tests/`, `code-review.md`, `verification-report.md`, `pr-description.md`, `CHANGELOG.md` |

## Non-negotiable rules
1. **Human gate after every phase.** Never start the next phase until the human has explicitly approved the current one.
2. **Checkpoints** live in `docs/stories/<STORY-ID>/checkpoint.json` and are changed ONLY with `python scripts/checkpoint.py ...` (see the `checkpoint-protocol` skill). Never hand-edit the JSON.
3. **Iteration limits** are enforced by `checkpoint.py iterate`. When it exits with code 3, stop and escalate to the human.
4. **Read only what you need.** Each agent reads only the inputs listed in its own definition - not every earlier document.
5. **Never invent facts.** Anything missing from the story, repo or API response is written as the literal text `Not Found`.
6. **No secrets**: never print, log, write or commit tokens, passwords, keys or `.env` contents. Use env vars and `.env.example`.
7. **Approved documents are frozen.** Change them only through their owning agent (REVISE mode) and re-approval.
8. **Git**: work on `feature/<STORY-ID>-doc-sync`; Conventional Commits (`docs(ID): ...`, `feat(ID): ...`, `test(ID): ...`); never push to `main`; never force-push.

## Worker result contract
Every worker agent ends its reply with exactly this block so orchestrators can parse it:
```
RESULT
status: DONE | NEEDS_INPUT | BLOCKED
files: <comma-separated paths written/changed, or none>
summary: <max 8 lines>
questions: <numbered list, only when status is NEEDS_INPUT>
```

## Defaults (architecture.md may override)
Python 3.11+, pytest, ruff, type hints, `src/` layout, tests in `tests/`, no network calls in unit tests.
