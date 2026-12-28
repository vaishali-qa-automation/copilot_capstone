# Implementation Plan - EPMCDMETST-80773

## 1. Approach
Implement the approved architecture on the existing Python `src/docsync` package and extend the existing pytest suite. Work on branch `feature/EPMCDMETST-80773-doc-sync`; keep changes local-only, use standard-library APIs, and preserve README bytes outside the exact marker pair. The sequence is: repository inventory, shared secret detection, component changes, CLI wiring, integration verification, then documentation.

**Mandatory repository reuse rule:** Before any implementation worker creates a new code or test file, that worker must inspect the repository for relevant existing files/tests based on the approved design, record one explicit outcome (`reuse`, `extend`, or `create only if no suitable existing artifact exists`), and add that outcome to the task result. No worker may create a duplicate. Every code/test task below repeats this pre-create check in its acceptance criteria and task instructions; later implementation workers must receive this rule unchanged.

**Repository inventory/reuse check:** Existing relevant artifacts were inspected: `src/docsync/cli.py`, `discovery.py`, `headings.py`, `render.py`, `updater.py`, `__main__.py`, and `__init__.py`; tests in `tests/test_cli.py`, `test_discovery.py`, `test_headings.py`, `test_render.py`, `test_updater.py`, `test_docsync_integration.py`, and `test_documentation.py`; and configuration in `pyproject.toml`. The existing modules and tests are suitable for extension. No existing central secret detector was found, so `src/docsync/secrets.py` and `tests/test_secrets.py` may be created only after the worker performs its own pre-create check and confirms no suitable existing artifact exists.

## 2. Task List (dependency ordered)
| ID | Title | Description | Files | Depends on | Implements | Priority | Est. |
|---|---|---|---|---|---|---|---|
| T-001 | Confirm inventory and baseline | Inspect the approved design and current repository, identify reusable modules/tests, and record the explicit reuse outcome for every later task. Run the existing test suite before edits to establish the baseline. | No code/test files changed; read `src/docsync/`, `tests/`, `pyproject.toml` | - | FR-001–FR-007, NFR-001–NFR-002 | P0 | S |
| T-002 | Add central secret detector | Implement one central fail-closed detector for credential/token/key/password patterns and test-canary values, with typed rejection for consumers. Use existing artifacts where possible; create a dedicated detector module/test only if the pre-create check finds no suitable existing artifact. | `src/docsync/secrets.py` (create only if no suitable existing artifact); `tests/test_secrets.py` (create only if no suitable existing test) | T-001 | NFR-001 | P0 | M |
| T-003 | Correct direct-child discovery | Extend discovery to accept `.md` case-insensitively, reject symlinks and subdirectories, and return repository-relative paths sorted alphabetically. | `src/docsync/discovery.py`; `tests/test_discovery.py` | T-001 | FR-001 | P0 | S |
| T-004 | Correct heading label extraction | Extend heading extraction for the first ATX or Setext H1 outside fenced code, filename-with-extension fallback, source-read typed failures, and central secret rejection. | `src/docsync/headings.py`; `tests/test_headings.py` | T-002, T-003 | FR-002, NFR-001 | P0 | M |
| T-005 | Correct index rendering | Extend rendering to sort path/label pairs, escape Markdown link syntax, emit the approved bullet format, and reject secret-like complete index text through the central detector. | `src/docsync/render.py`; `tests/test_render.py` | T-004 | FR-003, NFR-001 | P0 | S |
| T-006 | Correct README update | Extend byte-oriented marker validation, complete-generated-README secret scanning, and same-directory atomic replacement/cleanup. Preserve all bytes outside the marker pair and make repeated unchanged updates byte-for-byte identical. | `src/docsync/updater.py`; `tests/test_updater.py` | T-005 | FR-004, FR-005, FR-006, NFR-001, NFR-002 | P0 | M |
| T-007 | Wire exact CLI behavior | Extend the CLI to orchestrate discovery, extraction, rendering, and update; emit exact stdout/stderr and exit codes for success, empty/missing docs, source failure, invalid markers, README failure, and secret rejection. | `src/docsync/cli.py`; `src/docsync/__main__.py` if needed; `tests/test_cli.py` | T-006 | FR-001–FR-007, NFR-001, NFR-002 | P0 | M |
| T-008 | Add end-to-end verification | Extend subprocess integration coverage for normal generation, missing/empty docs, invalid markers, missing/unreadable README, write failure, idempotency, exact output/exit behavior, and secret scans of stdout, stderr, and generated README. | `tests/test_docsync_integration.py` | T-007 | FR-007, NFR-001, NFR-002 | P0 | M |
| T-009 | Align local-use documentation | Extend existing README/changelog documentation and documentation tests to state the approved local-only command and behavior, without changing approved requirements or architecture. | `README.md`; `CHANGELOG.md`; `tests/test_documentation.py` | T-008 | NFR-002 | P1 | S |

## 3. Acceptance Criteria per Task
- **T-001**: Repository inventory identifies the existing modules/tests above and records `reuse`/`extend` outcomes. Existing tests run from the repository root with `python -m pytest`; any baseline failure is recorded rather than hidden. Tests: baseline `python -m pytest`.
- **T-002**: Pre-create check: inspect `src/docsync/` and `tests/` for an existing detector or secret-scanning helper; outcome: `create only if no suitable existing artifact exists` for `src/docsync/secrets.py` and `tests/test_secrets.py`. The detector rejects credential/token/key/password patterns and test canaries and accepts safe text, with no matched value in exceptions or output. Tests: `tests/test_secrets.py::test_detector_rejects_credential_shapes_and_canaries`, `tests/test_secrets.py::test_detector_accepts_safe_text`.
- **T-003**: Pre-create check: inspect `src/docsync/discovery.py` and `tests/test_discovery.py`; outcome: `extend` both existing artifacts. Discovery includes case-insensitive `.md` direct children, excludes symlinks/subdirectories, sorts repository-relative paths, and returns an empty list for missing/unreadable/empty docs. Tests: `tests/test_discovery.py::test_discovers_only_direct_markdown_files_in_alphabetical_order`, `tests/test_discovery.py::test_missing_or_empty_docs_returns_empty_result`, `tests/test_discovery.py::test_unreadable_docs_returns_empty_result`, and a new symlink-specific test in the existing test file.
- **T-004**: Pre-create check: inspect `src/docsync/headings.py` and `tests/test_headings.py`; outcome: `extend` both existing artifacts. The first ATX or Setext H1 outside fenced code is plain text; no H1 uses the filename including extension; unreadable/invalid UTF-8 source raises a typed generic failure; a secret-like label raises the central typed secret failure. Tests: `tests/test_headings.py::test_first_h1_outside_fences_is_used`, `tests/test_headings.py::test_setext_h1_is_used`, `tests/test_headings.py::test_missing_h1_uses_filename_including_extension`, `tests/test_headings.py::test_unreadable_source_raises_typed_error`, and `tests/test_headings.py::test_secret_like_heading_raises_typed_secret_error`.
- **T-005**: Pre-create check: inspect `src/docsync/render.py` and `tests/test_render.py`; outcome: `extend` both existing artifacts. Rendering emits sorted `- [label](docs/<relative-path>)` bullets, escapes Markdown link-significant characters, and rejects secret-like complete index text via the central detector without exposing matched content. Tests: `tests/test_render.py::test_renders_sorted_markdown_bullet_links`, `tests/test_render.py::test_escapes_markdown_link_significant_characters`, `tests/test_render.py::test_secret_like_complete_index_raises_typed_secret_error`.
- **T-006**: Pre-create check: inspect `src/docsync/updater.py` and `tests/test_updater.py`; outcome: `extend` both existing artifacts. Exactly one ordered marker pair is required; complete generated README bytes are secret-scanned before write; bytes outside markers are unchanged; read/write failures preserve original bytes and clean temporary files; a second unchanged update is byte-for-byte identical. Tests: `tests/test_updater.py::test_replaces_only_between_exact_unique_markers`, `tests/test_updater.py::test_missing_or_duplicate_markers_leaves_readme_unchanged`, `tests/test_updater.py::test_read_or_write_failure_leaves_readme_unchanged`, `tests/test_updater.py::test_atomic_replace_cleans_temporary_file`, `tests/test_updater.py::test_secret_like_generated_readme_raises_typed_secret_error`, `tests/test_updater.py::test_second_update_is_byte_for_byte_identical`.
- **T-007**: Pre-create check: inspect `src/docsync/cli.py`, `src/docsync/__main__.py`, and `tests/test_cli.py`; outcome: `extend` existing CLI/test artifacts and change `__main__.py` only if its current behavior is unsuitable. Normal success writes the exact index and exits 0; empty/missing docs writes exactly `Not Found: no Markdown files found in docs/\n`, empty stderr, exits 0, and does not read/write README; source failure writes fixed stderr and exits 1; invalid markers use the exact requirement text and exit 1; README read/write failure writes fixed stderr and exits 1; secret failure writes exactly `Error: secret-like value detected\n`, empty stdout, exits 1, and does not modify README. Tests: `tests/test_cli.py::test_successful_pipeline_returns_zero`, `tests/test_cli.py::test_successful_pipeline_prints_exact_generated_index`, `tests/test_cli.py::test_empty_data_reports_exact_not_found_and_preserves_readme`, `tests/test_cli.py::test_source_unavailable_reports_fixed_error_and_preserves_readme`, `tests/test_cli.py::test_missing_readme_reports_fixed_error_and_preserves_filesystem`, `tests/test_cli.py::test_invalid_markers_report_exact_error_and_preserve_readme`, `tests/test_cli.py::test_secret_failure_reports_fixed_error_and_preserves_readme`.
- **T-008**: Pre-create check: inspect `tests/test_docsync_integration.py` and its helper; outcome: `extend` the existing integration test file. Subprocess runs verify exact normal output, missing/empty docs no-op with exactly `Not Found: no Markdown files found in docs/\n`, invalid-marker safety, missing/unreadable README, write failure, idempotency, and secret fixture rejection; secret scans of stdout, stderr, and generated README return zero hits. Tests: `tests/test_docsync_integration.py::test_normal_generation_from_temporary_repository`, `tests/test_docsync_integration.py::test_empty_docs_exact_output_and_unchanged_readme`, `tests/test_docsync_integration.py::test_missing_docs_exact_output_and_unchanged_readme`, `tests/test_docsync_integration.py::test_invalid_markers_leave_readme_unchanged`, `tests/test_docsync_integration.py::test_missing_readme_does_not_create_file`, `tests/test_docsync_integration.py::test_unreadable_readme_preserves_filesystem`, `tests/test_docsync_integration.py::test_readme_write_failure_preserves_original`, `tests/test_docsync_integration.py::test_repeated_execution_is_byte_for_byte_idempotent`, `tests/test_docsync_integration.py::test_secret_fixture_is_rejected_without_output_or_readme_change`.
- **T-009**: Pre-create check: inspect `README.md`, `CHANGELOG.md`, and `tests/test_documentation.py`; outcome: `extend` existing documentation/test artifacts. README and changelog state `python -m docsync`, repository-root behavior, local-only operation, and approved failure/no-op behavior, including exact `Not Found: no Markdown files found in docs/` stdout for empty/missing docs; documentation tests pass without introducing an unapproved requirement ID. Tests: `tests/test_documentation.py::test_readme_documents_local_docsync_command`, `tests/test_documentation.py::test_changelog_records_docsync_change`.

## 4. Dependency Graph
```mermaid
graph TD
  T001[T-001 Inventory] --> T002[T-002 Secret detector]
  T001 --> T003[T-003 Discovery]
  T002 --> T004[T-004 Headings]
  T003 --> T004
  T004 --> T005[T-005 Rendering]
  T005 --> T006[T-006 README updater]
  T006 --> T007[T-007 CLI]
  T007 --> T008[T-008 Integration]
  T008 --> T009[T-009 Documentation]
```

The graph is acyclic: every edge goes from a lower-numbered task to a higher-numbered task, and no task depends on its own output.

## 5. Blocked Tasks
| Task | Blocked by | Unblocks when |
|---|---|---|
| None | — | All dependencies are repository-local and the approved architecture/review are available |

**Open items:** None. FR-001 through FR-007 and NFR-001 through NFR-002 are covered by the task table. No requirement is left uncovered.

## 6. Critical Path
T-001 -> T-002 -> T-003 -> T-004 -> T-005 -> T-006 -> T-007 -> T-008 -> T-009

This is the longest dependency chain. T-002 and T-003 both feed T-004, while T-008 is the final requirement-verification gate before documentation.

## 7. Definition of Done
- Every task acceptance criterion is met and every test named in the task is present and passing.
- `python -m pytest` and `ruff check` are green from the repository root.
- All FR-001–FR-007 and NFR-001–NFR-002 are traceable to one or more tasks in the task table.
- Normal output, empty/missing docs behavior, exact failure output, exit codes, README preservation, and idempotency are verified.
- Secret scans of stdout, stderr, and generated README return zero hits; no matched secret value is emitted.
- Repository reuse checks were recorded for every code/test task; no duplicate code or test file was introduced.
- README and changelog describe the approved local-only command; reviewer checklist is passed.

RESULT
status: DONE
files: docs/stories/EPMCDMETST-80773/impl-plan.md
summary: Created the dependency-ordered implementation plan with full requirement traceability, explicit reuse checks, task acceptance criteria, dependency graph, blocked/open items, critical path, and definition of done.
questions: none
