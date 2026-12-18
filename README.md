# Agentic SDLC - Automated Documentation Sync (GitHub Copilot Agent Mode)

Open this folder in VS Code (GitHub Copilot Chat, agent mode). Two orchestrators drive the 8-step capstone pipeline; every phase ends in a human approval gate.

| Orchestrator | Phases | Workers (subagents) | Artifacts in `docs/stories/<ID>/` |
|---|---|---|---|
| `planning-orchestrator` | 1 Requirements, 2 Architecture, 3 Design Review, 4 Planning | requirements-analyst, architect, design-reviewer, planner | requirements.md, architecture.md, design-review.md, impl-plan.md |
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

## No Jira access? Fallbacks
- Word/markdown: pass the file path; `scripts/extract_story.py` converts it (stdlib only).
- Jira REST: `export JIRA_URL=... JIRA_PAT=...` then `python scripts/fetch_jira_story.py KEY-123`.
- Or paste the story text into `docs/stories/<ID>/input/story.md` and tell the orchestrator the source is that file.

## How it fits together
- **Agents** (`.github/agents/`): 2 orchestrators + 8 workers. Orchestrators can call only the workers listed in their `agents:` field. Workers return a `RESULT` block; they cannot talk to you, so orchestrators relay questions.
- **Instructions**: `copilot-instructions.md` (global rules) and `instructions/*.instructions.md` (docs, Python, tests via `applyTo`).
- **Prompts** (`.github/prompts/`): `/1-start-planning`, `/2-start-delivery`, `/pipeline-status`.
- **Skills** (`.github/skills/`): `checkpoint-protocol` (state + iteration limits), `sdlc-templates` (all document templates).
- **Hooks** (`.github/hooks/`): `SessionStart` shows pipeline state; `PreToolUse` blocks force-push / push to main / `.env` edits and blocks writing `src/` or `tests/` before planning is approved; `PostToolUse` syntax-checks edited Python and scans for secrets.
- **Scripts** (`scripts/`): `checkpoint.py`, `extract_story.py`, `fetch_jira_story.py`, `check_doc_quality.py`.
- **Controls**: human gate after every phase; iteration limits (requirements 3, architecture/design review/planning 2, implementation/review/verify 3); each agent reads only the inputs it needs.

## Tuning
Edit the `description`/`tools`/`handoffs` in the `.agent.md` files; add `model:` to pin a model per agent. Tool names that your VS Code version doesn't know are ignored, so if a worker lacks a capability, open the Chat tools picker and enable it. Limits live in `scripts/checkpoint.py` (`DEFAULT_LIMITS`).
