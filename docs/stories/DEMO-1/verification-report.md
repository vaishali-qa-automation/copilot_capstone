# Verification Report - DEMO-1

**Verdict:** PASS   **Run date:** 2026-12-18   **Run number:** 1

## 1. Commands Run
```
pytest -q --maxfail=20
pytest --cov=src --cov-report=term-missing
pytest -m integration -q
python -m pytest -q --maxfail=20
python -m pytest --cov=src --cov-report=term-missing
python -m pytest -m integration -q
$env:PYTHONPATH='C:\Users\VaishaliSingh1\Downloads\capstone_project\copilot_capstone\src'; Set-Location 'C:\temp\docsync-verification\fixture'; python -m docsync
$env:PYTHONPATH='C:\Users\VaishaliSingh1\Downloads\capstone_project\copilot_capstone\src'; Set-Location 'C:\temp\docsync-verification\empty'; python -m docsync
python scripts/check_doc_quality.py C:\temp\docsync-verification\fixture\README.md --required-sections "Story,Scope,Functional Requirements,Non-Functional Requirements,Data and Interfaces,Clarification Log,Assumptions,Open Questions,Out of Scope,Change Log"
```

## 2. Test Results
| Suite | Total | Passed | Failed | Skipped | Coverage |
|---|---:|---:|---:|---:|---:|
| Full (`python -m pytest`) | 35 | 35 | 0 | 0 | 93% |
| Integration (`python -m pytest -m integration`) | 9 | 9 | 0 | 0 | N/A |

The exact `pytest` executable commands failed during collection because
`tests/test_fetch_jira_story.py` could not import `scripts` when pytest was
invoked as a console script. The architecture-prescribed `python -m pytest`
commands passed and exercised the same test suite.

### Raw output (trimmed)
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
```

## 3. Requirement Traceability
| Requirement | Test(s) | Result |
|---|---|---|
| FR-001 | `test_discovers_only_direct_markdown_files_in_alphabetical_order`, `test_missing_or_empty_docs_returns_empty_result`, `test_successful_pipeline_returns_zero`, `test_empty_data_reports_exact_not_found_and_preserves_readme` | PASS |
| FR-002 | `test_first_h1_outside_fences_is_used`, `test_missing_h1_uses_filename`, `test_unreadable_source_raises_typed_error`, `test_source_unavailable_reports_exact_not_found_and_preserves_readme` | PASS |
| FR-003 | `test_renders_sorted_markdown_bullet_links`, `test_escapes_markdown_link_significant_characters`, `test_successful_pipeline_prints_exact_generated_index` | PASS |
| FR-004 | `test_replaces_only_between_exact_unique_markers`, `test_read_or_write_failure_leaves_readme_unchanged`, `test_atomic_replace_cleans_temporary_file`, `test_missing_readme_reports_exact_not_found_and_preserves_filesystem` | PASS |
| FR-005 | `test_missing_or_duplicate_markers_leaves_readme_unchanged`, `test_invalid_markers_report_error_and_preserve_readme` | PASS |
| FR-006 | `test_repeated_execution_is_byte_for_byte_idempotent`, `test_missing_readme_reports_exact_not_found_and_preserves_filesystem` | PASS |
| FR-007 | `test_normal_generation_from_temporary_repository`, `test_empty_docs_exact_output_and_unchanged_readme`, `test_unreadable_source_exact_output_and_unchanged_readme`, `test_missing_readme_does_not_create_file`, `test_missing_or_duplicate_markers_leave_readme_unchanged`, `test_repeated_execution_is_byte_for_byte_idempotent` | PASS |
| NFR-001 | `test_missing_or_empty_docs_returns_empty_result`, `test_read_or_write_failure_leaves_readme_unchanged`, `test_local_pipeline_does_not_attempt_network_access`, integration empty/missing/unreadable cases | PASS |
| NFR-002 | `test_unreadable_source_raises_typed_error`, `test_escapes_markdown_link_significant_characters`, `test_secret_like_source_content_is_not_emitted` | PASS |
| NFR-003 | `test_module_entry_is_runnable`, `test_readme_documents_local_docsync_command`, `test_changelog_records_docsync_change` | PASS |

## 4. Edge-Case Matrix
| Case | Expected | Actual | Result |
|---|---|---|---|
| Happy path | Sorted links and README-only marked-section update | Fixture generated Alpha then Bravo; README outside markers preserved | PASS |
| Missing field -> `Not Found` | N/A for DEMO-1; a missing H1 uses the filename per FR-002 | `test_missing_h1_uses_filename` passed | PASS (N/A) |
| Empty repository | Exact `Not Found: no Markdown files found in docs/`; README unchanged | Empty fixture emitted exact text with exit 1; README unchanged | PASS |
| API failure / timeout | No API exists; local command must not attempt network access | `test_local_pipeline_does_not_attempt_network_access` passed | PASS |
| Missing file | Missing README/source reports fixed error and no write/create | Integration tests passed; missing README did not create file | PASS |
| Invalid input | Missing/duplicate/out-of-order markers reject without modification | Marker unit/integration tests passed | PASS |
| Secret present in source -> not in output | Secret-like content never emitted or written | `test_secret_like_source_content_is_not_emitted` passed | PASS |

## 5. Output Document Quality Check
Command: `python scripts/check_doc_quality.py C:\temp\docsync-verification\fixture\README.md --required-sections "Story,Scope,Functional Requirements,Non-Functional Requirements,Data and Interfaces,Clarification Log,Assumptions,Open Questions,Out of Scope,Change Log"`
```
Document: C:\temp\docsync-verification\fixture\README.md  words=103  sections=10  'Not Found' fields=0
RESULT: PASS
```
Manual review notes: The generated README accurately contains the sorted
documentation links and preserves the fixture's required sections and
surrounding text. The document is concise and readable; the generated index
section has the expected Markdown bullet-link format.

## 6. Defects Found
| ID | Description | Severity | Owner |
|---|---|---|---|
| D-001 | Console-script `pytest` invocation fails collection because the repository root is absent from `sys.path`; `python -m pytest` passes. | Low | Environment / test runner |
