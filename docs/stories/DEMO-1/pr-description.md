# feat(DEMO-1): add local documentation index sync

## Summary
This change adds a local-only `python -m docsync` command that discovers direct Markdown files in `docs/`, derives labels from first H1 headings, and updates only the marked section in `README.md`. It keeps the command network-free, preserves README bytes outside the markers, and provides unit and integration coverage for normal and failure behavior.

## Changes Made
- `CHANGELOG.md` - modified: records the DEMO-1 documentation-index sync change under Unreleased.
- `README.md` - modified: documents the local command and generated documentation-index section.
- `docs/stories/DEMO-1/architecture.md` - added: defines the local pipeline, components, data flow, errors, security, testing, risks, and requirement traceability.
- `docs/stories/DEMO-1/checkpoint.json` - added: records the DEMO-1 SDLC checkpoint state.
- `docs/stories/DEMO-1/code-review.md` - added: records the APPROVE code-review verdict and evidence.
- `docs/stories/DEMO-1/design-review.md` - added: records the APPROVE design-review verdict and agreed decisions.
- `docs/stories/DEMO-1/impl-plan.md` - added: defines the dependency-ordered implementation tasks and acceptance criteria.
- `docs/stories/DEMO-1/input/story.md` - added: preserves the source story for DEMO-1.
- `docs/stories/DEMO-1/requirements.md` - added: specifies FR-001 through FR-007, NFR-001 through NFR-003, interfaces, assumptions, and out-of-scope items.
- `docs/stories/DEMO-1/verification-report.md` - added: records the PASS verification verdict, test output, traceability, and defects.
- `src/docsync/__init__.py` - added: establishes the `docsync` package.
- `src/docsync/__main__.py` - added: provides the fixed `python -m docsync` module entry point.
- `src/docsync/cli.py` - added: composes the pipeline and maps typed failures to fixed non-zero CLI messages.
- `src/docsync/discovery.py` - added: discovers only direct regular `.md` files and sorts repository-relative paths.
- `src/docsync/headings.py` - added: extracts the first H1 outside fenced code and falls back to the filename.
- `src/docsync/render.py` - added: renders sorted Markdown bullet links with link-significant character escaping.
- `src/docsync/updater.py` - added: validates the exact marker pair and atomically replaces only the marked README section.
- `tests/test_cli.py` - added: verifies CLI success, fixed error mapping, and unchanged README behavior.
- `tests/test_discovery.py` - added: verifies direct-only discovery, sorting, and empty/unreadable directory behavior.
- `tests/test_docsync_integration.py` - added: verifies end-to-end generation, exact output, failure preservation, idempotency, and secret exclusion.
- `tests/test_documentation.py` - added: verifies README command documentation and the changelog entry.
- `tests/test_headings.py` - added: verifies first-H1 extraction, filename fallback, and typed source-read errors.
- `tests/test_render.py` - added: verifies sorted links and Markdown escaping.
- `tests/test_updater.py` - added: verifies exact marker validation, byte preservation, atomic replacement, and temporary-file cleanup.

## Test Evidence
```
pytest -q --maxfail=20:
ERROR collecting tests/test_fetch_jira_story.py
ModuleNotFoundError: No module named 'scripts'
1 error during collection

pytest --cov=src --cov-report=term-missing:
ERROR collecting tests/test_fetch_jira_story.py
ModuleNotFoundError: No module named 'scripts'
1 error during collection

pytest -m integration -q:
ERROR collecting tests/test_fetch_jira_story.py
ModuleNotFoundError: No module named 'scripts'
25 deselected, 1 error during collection

python -m pytest -q --maxfail=20:
................................... [100%]
35 passed in 0.83s

python -m pytest -m integration -q:
......... [100%]
9 passed, 26 deselected in 0.74s

python -m pytest --cov=src --cov-report=term-missing:
TOTAL 139 statements, 10 missed, 93% coverage
35 passed in 0.91s

Fixture command:
- [Alpha](docs/a.md)
- [Bravo](docs/b.md)

Empty fixture command:
Not Found: no Markdown files found in docs/
exit code: 1

Document: C:\temp\docsync-verification\fixture\README.md  words=103  sections=10  'Not Found' fields=0
RESULT: PASS
```
Verification report: `docs/stories/DEMO-1/verification-report.md`

## Known Limitations
- No unresolved `Not Found` facts or open MINOR/NIT review findings remain.
- The console-script `pytest` executable invocation fails collection because the repository root is absent from `sys.path`; the architecture-prescribed `python -m pytest` invocation passes all 35 tests.
- Repository-wide Ruff reports 12 unrelated pre-existing violations outside the DEMO-1 diff; no Ruff finding was identified in the reviewed source or tests.
- Out of scope: scanning nested `docs/` Markdown files; updating README content outside the marker pair; network/API integrations; changing marker text or adding marker pairs; and any documentation-index format other than the accepted default.

## Reviewer Checklist
- [x] Requirements in `requirements.md` are all implemented or listed under Known Limitations
- [x] Architecture matches `architecture.md` (deviations explained)
- [x] No secrets in code, tests, docs or output
- [x] Error handling covers API failures, missing files and empty repos
- [x] Tests cover happy path and 'Not Found' / missing-field cases; CI is green
- [x] No known-vulnerable dependencies
- [x] Code is readable and free of duplicated logic
- [x] CHANGELOG.md entry is accurate
- [x] Docs updated
- [x] Discovery scans only regular `.md` files directly inside `docs/` and sorts repository-relative paths
- [x] The first H1 outside fenced code is used, with filename fallback when no H1 exists
- [x] Generated labels and paths are escaped for valid Markdown links
- [x] Exactly one start/end marker pair is required and only bytes between markers change
- [x] Repeated execution is byte-for-byte idempotent
- [x] The command remains local-only and emits no secret-like source content
