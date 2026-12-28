# feat(EPMCDMETST-80773): sync documentation index

## Summary
This change adds the local `python -m docsync` command to discover direct-child Markdown files under `docs/`, derive labels, and update only the README section between the DocSync markers. It also adds fail-safe handling for empty repositories, invalid markers, README failures, secrets, and byte-for-byte idempotency.

## Changes Made
- `CHANGELOG.md` - modified: records the local-only DocSync feature and its approved behavior.
- `README.md` - modified: documents the local DocSync command and generated README marker section.
- `docs/stories/DEMO-1/architecture.md` - added: captures the prior demo architecture artifact included in the comparison range.
- `docs/stories/DEMO-1/checkpoint.json` - added: captures the prior demo checkpoint artifact included in the comparison range.
- `docs/stories/DEMO-1/code-review.md` - added: records the prior demo code-review artifact included in the comparison range.
- `docs/stories/DEMO-1/design-review.md` - added: records the prior demo design-review artifact included in the comparison range.
- `docs/stories/DEMO-1/impl-plan.md` - added: records the prior demo implementation plan included in the comparison range.
- `docs/stories/DEMO-1/input/story.md` - added: captures the prior demo story input included in the comparison range.
- `docs/stories/DEMO-1/pr-description.md` - added: records the prior demo PR description included in the comparison range.
- `docs/stories/DEMO-1/requirements.md` - added: records the prior demo requirements included in the comparison range.
- `docs/stories/DEMO-1/verification-report.md` - added: records the prior demo verification artifact included in the comparison range.
- `docs/stories/EPMCDMETST-80773/architecture.md` - added: documents the approved DocSync architecture.
- `docs/stories/EPMCDMETST-80773/checkpoint.json` - added: records the story checkpoint state.
- `docs/stories/EPMCDMETST-80773/code-review.md` - added: records the approved code-review verdict and resolved findings.
- `docs/stories/EPMCDMETST-80773/design-review.md` - added: records the design-review result.
- `docs/stories/EPMCDMETST-80773/impl-plan.md` - added: defines the dependency-ordered implementation tasks and acceptance criteria.
- `docs/stories/EPMCDMETST-80773/requirements.md` - added: captures FR-001–FR-007 and NFR-001–NFR-002.
- `docs/stories/EPMCDMETST-80773/session.json` - added: records the implementation session metadata.
- `docs/stories/EPMCDMETST-80773/verification-report.md` - added: records PASS verification evidence and test output.
- `src/docsync/__init__.py` - modified: exposes the package version.
- `src/docsync/__main__.py` - modified: wires `python -m docsync` to the CLI.
- `src/docsync/cli.py` - modified: orchestrates discovery, heading extraction, rendering, README updates, and exact CLI behavior.
- `src/docsync/discovery.py` - modified: discovers direct-child, case-insensitive Markdown files in alphabetical order.
- `src/docsync/headings.py` - modified: extracts the first H1 or falls back to the filename and reports typed source failures.
- `src/docsync/render.py` - modified: renders sorted escaped Markdown bullet links and rejects secret-like index text.
- `src/docsync/secrets.py` - added: provides central fail-closed secret detection.
- `src/docsync/updater.py` - added: validates exact ordered markers and performs safe atomic README updates.
- `tests/test_cli.py` - added: verifies exact CLI success, failure, empty-data, and preservation behavior.
- `tests/test_discovery.py` - added: verifies direct-child discovery, sorting, case-insensitive `.md`, and missing data.
- `tests/test_docsync_integration.py` - added: verifies subprocess behavior, failures, idempotency, and secret rejection.
- `tests/test_documentation.py` - added: verifies README and changelog documentation.
- `tests/test_headings.py` - added: verifies ATX/Setext H1 extraction, filename fallback, and typed failures.
- `tests/test_render.py` - added: verifies sorted rendering and Markdown escaping.
- `tests/test_secrets.py` - added: verifies credential-shaped assignment rejection and safe-text acceptance.
- `tests/test_updater.py` - added: verifies exact marker replacement, byte preservation, atomic writes, and idempotency.

## Test Evidence
```
pytest -q --maxfail=20:
ERROR collecting tests/test_session_manager.py
ERROR collecting tests/test_story_sources.py
ModuleNotFoundError: No module named 'scripts'
2 errors during collection

pytest --cov=src --cov-report=term-missing:
2 errors during collection; ModuleNotFoundError: No module named 'scripts'

pytest -m integration -q:
36 deselected, 2 errors during collection
ModuleNotFoundError: No module named 'scripts'

python -m pytest -q --maxfail=20:
56 passed, 1 skipped in 1.52s

python -m pytest --cov=src --cov-report=term-missing:
TOTAL 179 statements, 13 missed, 93% coverage
56 passed, 1 skipped in 1.66s

python -m pytest -m integration -q:
12 passed, 45 deselected in 1.32s

Normal fixture command:
exit code: 0
stdout: "- [Alpha](docs/a.md)\n- [Zeta](docs/z.MD)\n"
stderr: ""

Empty fixture command:
exit code: 0
stdout: "Not Found: no Markdown files found in docs/\n"
stderr: ""
```
Verification report: `docs/stories/EPMCDMETST-80773/verification-report.md`

## Known Limitations
- Empty or missing `docs/` is intentionally reported as `Not Found: no Markdown files found in docs/` and leaves README unchanged.
- Subdirectories under `docs/` are intentionally not scanned.
- README content outside the exact marker pair is intentionally unchanged.
- Network/API integrations are intentionally out of scope; the command remains local-only.
- Marker text and marker-pair count are intentionally unchanged.
- A missing `README.md` is intentionally not created.
- The verification report records a low-severity test-runner limitation: console-script `pytest` invocations fail collection because `scripts` is absent from `sys.path`; the architecture-prescribed `python -m pytest` commands pass.
- No open MINOR or NIT review findings remain; the code review verdict is `APPROVE`.

## Reviewer Checklist
- [ ] Requirements in `requirements.md` are all implemented or listed under Known Limitations
- [ ] Architecture matches `architecture.md` (deviations explained)
- [ ] No secrets in code, tests, docs or output
- [ ] Error handling covers API failures, missing files and empty repos
- [ ] Tests cover happy path and 'Not Found' / missing-field cases; CI is green
- [ ] No known-vulnerable dependencies
- [ ] Code is readable and free of duplicated logic
- [ ] CHANGELOG.md entry is accurate
- [ ] Docs updated
- [ ] Direct-child case-insensitive Markdown discovery and alphabetical links are verified
- [ ] Exact ordered marker validation preserves README bytes outside the marker pair
- [ ] Empty/missing docs emits the exact `Not Found` text and leaves README unchanged
- [ ] Local-only execution performs no network/API calls
- [ ] Secret scans of stdout, stderr, and generated README return zero hits
- [ ] Repeated execution is byte-for-byte idempotent
