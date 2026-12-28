# Requirements - EPMCDMETST-80773: Sync a documentation index into README

## 1. Summary
The local `python -m docsync` command shall discover Markdown documentation files directly inside `docs/`, generate a sorted index from their headings or filenames, and replace only the README section between the DocSync markers. The command shall operate locally and preserve README content outside that section.

## 2. Source
EPMCDMETST-80773 - fetched 2026-12-28

## 3. Scope
**In scope:**
- Scan Markdown files directly inside `docs/`, without scanning subdirectories.
- Generate one index entry per discovered Markdown file.
- Replace only the content between the exact `<!-- docsync:start -->` and `<!-- docsync:end -->` markers in `README.md`.
- Run locally without network services.
- Verify normal generation, empty or missing `docs/`, invalid markers, README failures, and idempotency.

**Out of scope:**
- Scanning subdirectories under `docs/`.
- Updating README content outside the marker pair.
- Network or API integrations.
- Changing marker text or adding marker pairs.
- Creating a missing `README.md`.

## 4. Functional Requirements
| ID | Requirement | Priority (Must/Should/Could) |
|---|---|---|
| FR-001 | Discover direct-child Markdown files in `docs/` and sort them alphabetically. | Must |
| FR-002 | Derive each entry label from the first H1 heading or the filename. | Must |
| FR-003 | Render one Markdown bullet link per discovered file in alphabetical order. | Must |
| FR-004 | Replace only the content between exactly one ordered start/end marker pair. | Must |
| FR-005 | Fail safely when `README.md` is missing or unreadable. | Must |
| FR-006 | Preserve README byte-for-byte when a second run has no source changes. | Must |
| FR-007 | Provide automated tests for normal generation, empty or missing docs, invalid markers, README failures, and idempotency. | Must |

### Acceptance Criteria
- **FR-001**
  - Given `docs/` contains `.md` files directly inside it, When the command runs, Then it discovers only those files and sorts their repository-relative paths alphabetically.
  - Given `docs/` contains a nested Markdown file, When the command runs, Then the nested file is not included.
  - Given `docs/` is empty or missing, When the command runs, Then it writes exactly `Not Found: no Markdown files found in docs/` to stdout and leaves README unchanged.
  - Given a file extension differs only by letter case from `.md`, When the command runs, Then the file is treated as Markdown.
- **FR-002**
  - Given a Markdown file has a first ATX or Setext H1, When the command derives its label, Then it uses the plain heading text.
  - Given a Markdown file has no H1, When the command derives its label, Then it uses the filename including its extension.
- **FR-003**
  - Given discovered files are available, When the command renders the index, Then it emits one bullet per file in alphabetical order using `- [label](docs/<relative-path>)`.
  - Given no Markdown files are found, When the command renders the index, Then it writes exactly `Not Found: no Markdown files found in docs/` to stdout and leaves README unchanged.
- **FR-004**
  - Given README contains exactly one start marker and exactly one end marker in the correct order, When the command runs successfully, Then it replaces only the content between those markers and preserves every other README byte.
  - Given README has a missing marker, duplicate marker, or markers in the wrong order, When the command runs, Then it writes exactly `Error: README.md must contain exactly one start marker and one end marker in the correct order` to stderr, exits with code 1, and leaves README unchanged.
- **FR-005**
  - Given README is missing or unreadable, When the command runs, Then it writes an error to stderr, exits with code 1, and does not create or modify README.
  - Given README is readable but cannot be written, When the command runs, Then it writes an error to stderr, exits with code 1, and leaves README unchanged.
- **FR-006**
  - Given README has already been generated from unchanged source files, When the command runs again, Then README remains byte-for-byte unchanged.
- **FR-007**
  - Given normal documentation files and valid markers, When tests run, Then normal generation is verified.
  - Given docs is empty or missing, When tests run, Then exact `Not Found: no Markdown files found in docs/` stdout and unchanged README behavior are verified.
  - Given README has invalid markers, When tests run, Then exact stderr, exit code 1, and unchanged README behavior are verified.
  - Given source files are unchanged, When tests run, Then repeated execution is verified to leave README byte-for-byte unchanged.

## 5. Non-Functional Requirements
| ID | Category (security, reliability, performance, usability, observability, maintainability) | Requirement | Measure |
|---|---|---|---|
| NFR-001 | Security | The command shall never emit credentials, tokens, keys, passwords, or other secrets in stdout, stderr, or README output. | A secret scan of command output and generated README returns 0 hits. |
| NFR-002 | Reliability | The command shall remain local-only and fail safely when network/API access is unavailable, README is missing or unreadable, or docs is empty or missing. | With network/API unavailable, 100% of valid local runs complete without an API call; missing/unreadable README exits 1 without modification; empty/missing docs emits exact `Not Found: no Markdown files found in docs/` and leaves README unchanged. |

## 6. Inputs and Outputs
- **Command:** `python -m docsync`
- **Working directory:** repository root
- **Input directory:** `docs/`
- **Input format:** Markdown files directly inside `docs/`; `.md` matching is case-insensitive
- **Target:** `README.md`
- **Markers:** exactly `<!-- docsync:start -->` and `<!-- docsync:end -->`, in that order
- **Output:** one `- [label](docs/<relative-path>)` bullet per file, alphabetically ordered
- **Empty/missing docs output:** exactly `Not Found: no Markdown files found in docs/` to stdout
- **Invalid-marker output:** exactly `Error: README.md must contain exactly one start marker and one end marker in the correct order` to stderr
- **Exit behavior:** invalid markers and missing/unreadable README exit with code 1; successful runs exit with code 0

## 7. Assumptions
- A-001: One bullet is emitted per file in the format `- [label](docs/<relative-path>)`, alphabetically ordered.
- A-002: Markdown matching is case-insensitive; labels use the first ATX or Setext H1 plain heading text, or the filename including extension when no H1 exists.
- A-003: Empty or missing `docs/` writes exactly `Not Found: no Markdown files found in docs/` to stdout and leaves README unchanged.
- A-004: Invalid markers write the specified error to stderr, exit 1, and leave README unchanged.
- A-005: Missing or unreadable README fails without modifying it, writes an error to stderr, and exits 1.

## 8. Open Questions
- None.

## 9. Clarification Log
| # | Question | Answer | Round |
|---|---|---|---|
| 1 | What exact format and ordering should the generated bullets use? | One bullet per file as `- [label](docs/<relative-path>)`, alphabetically ordered. | 1 |
| 2 | How should Markdown files and H1 headings be recognized? | Use `.md` only with case-insensitive matching; use the first ATX or Setext H1 plain heading text, and use the filename including extension if no H1 exists. | 1 |
| 3 | What should empty or missing `docs/` do? | Print exactly `Not Found: no Markdown files found in docs/` to stdout and leave README unchanged. | 1 |
| 4 | What should invalid README markers do? | Write exactly `Error: README.md must contain exactly one start marker and one end marker in the correct order` to stderr and exit 1. | 1 |
| 5 | What should missing or unreadable README do? | Fail without modifying it, write an error to stderr, and exit 1. | 1 |

## 10. Glossary
| Term | Meaning |
|---|---|
| DocSync | The local command implemented by `python -m docsync`. |
| H1 | A first-level Markdown heading, recognized as ATX or Setext syntax. |
| README | The repository-root `README.md` file updated by DocSync. |
| Marker pair | The exact start marker and end marker that delimit the generated README section. |

## 11. Change Log
| Date | Change | Reason |
|---|---|---|
| 2026-12-28 | Initial requirements generated from EPMCDMETST-80773 and accepted defaults. | Finalize requirements for the Jira story. |
| 2026-12-28 | Updated empty-data stdout wording. | Jira source now requires `Not Found: no Markdown files found in docs/`. |
