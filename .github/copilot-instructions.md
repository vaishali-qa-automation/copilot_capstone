# GitHub Copilot Repository Instructions

## Repository behavior
- Use the repository's existing structure, conventions and tools. Read applicable files under `.github/instructions/` before editing matching paths.
- For SDLC pipeline requests, use the matching custom agent in `.github/agents/` rather than reproducing its workflow in this file.
- Use the relevant repository skill when one exists (`checkpoint-protocol` for state, `sdlc-templates` for SDLC documents).
- Never invent facts. Write the literal text `Not Found` for missing story, repository or API data.
- Never print, log, write or commit secrets, tokens, passwords, keys or `.env` contents. Use environment variables and `.env.example`.

## Defaults
- Python 3.11+, pytest, ruff, type hints, `src/` layout, tests in `tests/`, no network calls in unit tests.
- Architecture documents may override these defaults when requirements justify it.
