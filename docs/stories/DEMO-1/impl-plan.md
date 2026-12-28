# Implementation Plan - DEMO-1

## 1. Approach

Implement the approved single-process, standard-library-only `python -m docsync` pipeline on branch `feature/DEMO-1-doc-sync`. Build shared filesystem and rendering helpers before consumers, then wire the CLI and validate the complete behavior with fixture-based integration tests. The test strategy uses pytest unit tests for discovery, heading extraction, escaping, marker validation, and atomic replacement, plus temporary-repository integration tests for command output, unchanged files, and idempotency. The plan applies agreed decisions D-001 (local-only `python -m docsync`) and D-002 (validate all inputs before atomic same-directory replacement).

## 2. Task List (dependency ordered)
| ID | Title | Description | Files | Depends on | Implements | Priority | Est. |
|---|---|---|---|---|---|---|---|
| T-001 | Create package and module-entry scaffold | Create the `docsync` package, a fixed `python -m docsync` entry point, and a minimal CLI callable that the later pipeline task can replace. Keep runtime behavior standard-library-only. | `src/docsync/__init__.py`, `src/docsync/__main__.py`, `src/docsync/cli.py`, `tests/test_cli.py` | - | NFR-003 | P0 | S |
| T-002 | Implement direct-only Markdown discovery | Discover only regular `.md` files directly inside `docs/`, sort repository-relative paths alphabetically, and return the defined empty-data result for missing, unreadable, or empty `docs/`. | `src/docsync/discovery.py`, `tests/test_discovery.py` | T-001 | FR-001, FR-003, NFR-001, NFR-003 | P0 | M |
| T-003 | Implement first-H1 label extraction | Read each discovered source, recognize the first H1 outside fenced code, and fall back to the filename without `.md`; convert source read failures to a typed source-unavailable error without exposing exception details. | `src/docsync/headings.py`, `tests/test_headings.py` | T-001 | FR-002, NFR-002 | P0 | M |
| T-004 | Implement Markdown index rendering | Render one sorted bullet link per path and label, escaping backslashes, brackets, parentheses, and angle brackets so labels and paths remain valid Markdown links. | `src/docsync/render.py`, `tests/test_render.py` | T-002, T-003 | FR-003, NFR-002 | P0 | M |
| T-005 | Implement validated README replacement | Read README.md, require exactly one start marker and one end marker in valid order, build replacement bytes, and atomically replace the same-directory temporary file only after validation. Preserve the original on read, write, or replace failure and clean temporary files. | `src/docsync/updater.py`, `tests/test_updater.py` | T-001 | FR-004, FR-005, FR-006, NFR-001 | P0 | L |
| T-006 | Wire CLI pipeline and fixed error mapping | Compose discovery, heading extraction, rendering, and README update; map typed failures to non-zero exit status and fixed user-facing text, with no secret or exception interpolation. | `src/docsync/cli.py`, `src/docsync/__main__.py`, `tests/test_cli.py` | T-002, T-003, T-004, T-005 | FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, NFR-001, NFR-002, NFR-003 | P0 | L |
| T-007 | Add end-to-end fixture coverage | Run `python -m docsync` from temporary repository roots and verify normal generation, exact empty-data output, unreadable source, missing README, missing/duplicated markers, byte preservation, idempotency, and no secret-like output. | `tests/test_docsync_integration.py` | T-006 | FR-007, FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, NFR-001, NFR-002, NFR-003 | P0 | L |
| T-008 | Document command and release change | Add the command, expected behavior, and local-only usage to repository documentation and record the change in the changelog; verify documentation quality without changing the generated README index unexpectedly. | `README.md`, `CHANGELOG.md`, `tests/test_documentation.py` | T-007 | NFR-003 | P1 | S |

## 3. Acceptance Criteria per Task

- **T-001**: `python -m docsync` resolves to the package entry point and exits through the CLI callable from a repository-root working directory; tests: `tests/test_cli.py::test_module_entry_is_runnable`.
- **T-002**: `tests/test_discovery.py::test_discovers_only_direct_markdown_files_in_alphabetical_order` finds only direct case-sensitive `.md` regular files and uses `docs/<name>.md` paths; `test_missing_or_empty_docs_returns_empty_result` covers missing and empty directories; `test_unreadable_docs_returns_empty_result` covers directory read failure; all leave README.md untouched. Tests: `tests/test_discovery.py::test_discovers_only_direct_markdown_files_in_alphabetical_order`, `tests/test_discovery.py::test_missing_or_empty_docs_returns_empty_result`, `tests/test_discovery.py::test_unreadable_docs_returns_empty_result`.
- **T-003**: `tests/test_headings.py::test_first_h1_outside_fences_is_used`, `test_missing_h1_uses_filename`, and `test_unreadable_source_raises_typed_error` verify first-H1 extraction, filename fallback, and a generic typed source-unavailable failure; tests: `tests/test_headings.py::test_first_h1_outside_fences_is_used`, `tests/test_headings.py::test_missing_h1_uses_filename`, `tests/test_headings.py::test_unreadable_source_raises_typed_error`.
- **T-004**: `tests/test_render.py::test_renders_sorted_markdown_bullet_links` emits exactly `- [<label>](<path>)` in sorted order; `test_escapes_markdown_link_significant_characters` verifies conservative escaping of backslashes, brackets, parentheses, and angle brackets. Tests: `tests/test_render.py::test_renders_sorted_markdown_bullet_links`, `tests/test_render.py::test_escapes_markdown_link_significant_characters`.
- **T-005**: `tests/test_updater.py::test_replaces_only_between_exact_unique_markers` preserves every byte outside the markers; `test_missing_or_duplicate_markers_leaves_readme_unchanged`; `test_read_or_write_failure_leaves_readme_unchanged`; and `test_atomic_replace_cleans_temporary_file` verify marker validation, failure preservation, and temporary-file cleanup. Tests: `tests/test_updater.py::test_replaces_only_between_exact_unique_markers`, `tests/test_updater.py::test_missing_or_duplicate_markers_leaves_readme_unchanged`, `tests/test_updater.py::test_read_or_write_failure_leaves_readme_unchanged`, `tests/test_updater.py::test_atomic_replace_cleans_temporary_file`.
- **T-006**: `tests/test_cli.py::test_successful_pipeline_returns_zero`, `test_empty_data_reports_exact_not_found_and_preserves_readme`, `test_source_unavailable_reports_exact_not_found_and_preserves_readme`, `test_missing_readme_reports_exact_not_found_and_preserves_filesystem`, and `test_invalid_markers_report_error_and_preserve_readme` verify the composed pipeline and fixed error mapping. Tests: `tests/test_cli.py::test_successful_pipeline_returns_zero`, `tests/test_cli.py::test_empty_data_reports_exact_not_found_and_preserves_readme`, `tests/test_cli.py::test_source_unavailable_reports_exact_not_found_and_preserves_readme`, `tests/test_cli.py::test_missing_readme_reports_exact_not_found_and_preserves_filesystem`, `tests/test_cli.py::test_invalid_markers_report_error_and_preserve_readme`.
- **T-007**: `tests/test_docsync_integration.py::test_normal_generation_from_temporary_repository`, `test_empty_docs_exact_output_and_unchanged_readme`, `test_unreadable_source_exact_output_and_unchanged_readme`, `test_missing_readme_does_not_create_file`, `test_missing_or_duplicate_markers_leave_readme_unchanged`, `test_repeated_execution_is_byte_for_byte_idempotent`, and `test_secret_like_source_content_is_not_emitted` verify command behavior from a temporary repository root. Tests: `tests/test_docsync_integration.py::test_normal_generation_from_temporary_repository`, `tests/test_docsync_integration.py::test_empty_docs_exact_output_and_unchanged_readme`, `tests/test_docsync_integration.py::test_unreadable_source_exact_output_and_unchanged_readme`, `tests/test_docsync_integration.py::test_missing_readme_does_not_create_file`, `tests/test_docsync_integration.py::test_missing_or_duplicate_markers_leave_readme_unchanged`, `tests/test_docsync_integration.py::test_repeated_execution_is_byte_for_byte_idempotent`, `tests/test_docsync_integration.py::test_secret_like_source_content_is_not_emitted`.
- **T-008**: `tests/test_documentation.py::test_readme_documents_local_docsync_command` verifies the README contains the fixed command and local-only usage, and `test_changelog_records_docsync_change` verifies the changelog entry; repository documentation quality checks pass. Tests: `tests/test_documentation.py::test_readme_documents_local_docsync_command`, `tests/test_documentation.py::test_changelog_records_docsync_change`.

## 4. Dependency Graph
```mermaid
graph TD
  T001[T-001 Package scaffold] --> T002[T-002 Discovery]
  T001 --> T003[T-003 Heading extraction]
  T001 --> T005[T-005 README updater]
  T002 --> T004[T-004 Index rendering]
  T003 --> T004
  T002 --> T006[T-006 CLI wiring]
  T003 --> T006
  T004 --> T006
  T005 --> T006
  T006 --> T007[T-007 Integration coverage]
  T007 --> T008[T-008 Documentation]
```

## 5. Blocked Tasks
| Task | Blocked by | Unblocks when |
|---|---|---|
| None | None | No task is blocked by an unresolved external dependency. |

### Open / Uncovered Requirements
- None. Every FR-001 through FR-007 and NFR-001 through NFR-003 is implemented by at least one task in Section 2.

## 6. Critical Path

`T-001 -> T-002 -> T-003 -> T-004 -> T-006 -> T-007 -> T-008`. `T-005` is a parallel prerequisite that must complete before `T-006`; if its implementation or failure testing takes longer than the `T-002 -> T-003 -> T-004` chain, it becomes the controlling path.

## 7. Definition of Done

- All task acceptance criteria met; unit + integration tests green; `python -m pytest` and `python -m ruff check .` pass; no secrets; reviewer checklist passed.
