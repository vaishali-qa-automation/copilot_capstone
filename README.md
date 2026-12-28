# Agentic SDLC - Automated Documentation Sync (GitHub Copilot Agent Mode)

Open this folder in VS Code (GitHub Copilot Chat, agent mode). Two orchestrators drive the 8-step capstone pipeline; every phase ends in a human approval gate.

| Orchestrator | Phases | Workers (subagents) | Artifacts in `docs/stories/<ID>/` |
|---|---|---|---|
| `planning-orchestrator` | 1 Requirements, 2 Architecture, 3 Design Review, 4 Planning | session-manager, requirements-analyst, architect, design-reviewer, planner | requirements.md, architecture.md, design-review.md, impl-plan.md |
| `delivery-orchestrator` | 5 Implementation, 6 Review, 7 Verify, 8 PR | implementer, code-reviewer, verifier, pr-author | code in `src/` + `tests/`, code-review.md, verification-report.md, pr-description.md, CHANGELOG.md |

## Setup (5 minutes)
1. VS Code with the GitHub Copilot + Copilot Chat extensions, signed in. Use a recent VS Code (custom agents, subagents, skills and hooks are newer features; hooks are in preview).
2. Python 3.11+ and `pip install -r requirements.txt` (pytest, ruff, pip-audit). `uvx` (from `uv`) for the Jira MCP server.
3. `git init`, create a GitHub repo, `git remote add origin ...`. Make an initial commit on `main`.
4. Settings (already in `.vscode/settings.json`): `chat.useAgentSkills`. Hooks load from `.github/hooks/`; if your build gates them behind a setting, enable agent hooks in Settings.
5. `.vscode/mcp.json` defines `atlassian` (Jira via `mcp-atlassian`, prompts for URL + PAT) and `github`. Start both from the MCP view (Chat: **MCP: List Servers**).
6. In the Chat model picker choose the model you want; the agents don't pin one.

## Run
1. Chat -> agent picker -> **planning-orchestrator** (or type `/1-start-planning`). Give it the story ID and source (Jira key, Confluence URL, or a .docx/.md/.txt path).
2. Answer clarifying questions, then approve/request changes at each gate. Approved docs are committed to `feature/<ID>-doc-sync`.
3. When phase 4 is approved use the **Start Delivery** handoff button (or `/2-start-delivery`) to run **delivery-orchestrator**: implement task by task (approve each), review, verify, then draft and open the PR (two confirmations before pushing).
4. `/pipeline-status` shows where every story stands. Both orchestrators resume from `checkpoint.json`.

## Generate the local documentation index

From the repository root, run:

```sh
python -m docsync
```

This local-only command discovers direct `.md` files in `docs/`, uses each file's first H1 as its label, and replaces the index between the `<!-- docsync:start -->` and `<!-- docsync:end -->` markers in `README.md`. It requires no network access or credentials.

Run it from the repository root so `docs/` and `README.md` resolve to the repository-local files. For empty or missing docs, it prints exactly `Not Found: no Markdown files found in docs/` to stdout, leaves README unchanged, and exits 0. For invalid markers and a missing or unreadable README, it fails safely with a fixed stderr error and exit 1, leaving README unchanged. Secret-like values cause the fixed `Error: secret-like value detected` stderr message, exit 1, and no README change.

## No Jira access? Fallbacks
- Word/markdown: pass the file path; `scripts/extract_story.py` converts `.docx` to stdout (stdlib only).
- Jira REST: `export JIRA_URL=... JIRA_PAT=...` then `python scripts/fetch_jira_story.py KEY-123` to print current story text.
- Or paste the story text into chat and tell the orchestrator the source is that text.

## How it fits together
- **Agents** (`.github/agents/`): 2 orchestrators + 8 phase workers + 1 session manager. Orchestrators can call only the agents listed in their `agents:` field. Agents return a `RESULT` block; they cannot talk to you, so orchestrators relay questions.
- **Session manager**: `session-manager` fingerprints source/output state and records append-only, integrity-protected session evidence in `docs/stories/<ID>/session-events.jsonl`. It writes resumable state to `session-state.json`, supports chronological replay, and restores safe context from snapshots plus `checkpoint.json`. It does not replay commits, pushes, or PR creation automatically. Jira/Confluence identifiers are always fetched for current content.
- **Copilot instructions**: `.github/copilot-instructions.md` contains repository-wide behavior for GitHub Copilot.
- **Agent instructions**: `.github/agents/*.agent.md` contains each custom agent's workflow, input/output contract and phase rules.
- **Path instructions**: `.github/instructions/*.instructions.md` applies docs, Python and test rules by file type.
- **Prompts** (`.github/prompts/`): `/1-start-planning`, `/2-start-delivery`, `/pipeline-status`.
- **Skills** (`.github/skills/`): `checkpoint-protocol` (state + iteration limits), `sdlc-templates` (all document templates).
- **Hooks** (`.github/hooks/`): `SessionStart` shows pipeline state; `PreToolUse` blocks force-push / push to main / `.env` edits and blocks writing `src/` or `tests/` before planning is approved; `PostToolUse` syntax-checks edited Python and scans for secrets.
- **Scripts** (`scripts/`): `checkpoint.py`, `session_manager.py`, `extract_story.py`, `fetch_jira_story.py`, `check_doc_quality.py`.
- **Controls**: human gate after every phase; iteration limits (requirements 3, architecture/design review/planning 2, implementation/review/verify 3); each agent reads only the inputs it needs.

## Session evidence and restore

Use the session manager to append evidence, save resumable state, replay the event stream, or restore safe context:

```text
python scripts/session_manager.py record STORY-ID --event-type prompt_received --actor human --payload-json '{"prompt":"..."}'
python scripts/session_manager.py snapshot STORY-ID --state-json '{"current_phase":"requirements","phase_status":"in_progress","current_task":"T-001","pending_human":null,"last_completed_step":"...","resume":{"next_action":"..."}}'
python scripts/session_manager.py replay STORY-ID
python scripts/session_manager.py restore STORY-ID
```

`restore` only returns context and warnings. It never commits, pushes, creates a PR, or executes other irreversible actions.
## Tuning
Edit the `description`/`tools`/`handoffs` in the `.agent.md` files; add `model:` to pin a model per agent. Tool names that your VS Code version doesn't know are ignored, so if a worker lacks a capability, open the Chat tools picker and enable it. Limits live in `scripts/checkpoint.py` (`DEFAULT_LIMITS`).
