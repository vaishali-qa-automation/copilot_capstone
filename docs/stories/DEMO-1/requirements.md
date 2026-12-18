# Requirements: DEMO-1

## Story

As a developer, I want a local command to keep a documentation index in README.md in sync with Markdown files in docs/, so contributors can find the project documentation quickly.

## Scope

- Scan Markdown files directly inside docs/; do not scan subdirectories.
- Update only the README section between the exact `<!-- docsync:start -->` and `<!-- docsync:end -->` markers.
- Do not use network services.
- Run the command from the repository root.

## Functional Requirements

### FR-001: Discover and sort documentation files

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** `docs/` contains Markdown files directly inside it, **When** the command runs, **Then** it discovers only those Markdown files and uses their repository-relative paths in alphabetical order.
  - **Given** `docs/` contains a nested Markdown file, **When** the command runs, **Then** the nested file is not included.
  - **Given** `docs/` contains no Markdown files, **When** the command runs, **Then** it reports `Not Found: no Markdown files found in docs/` and does not change README.md.

### FR-002: Generate labels from headings

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** a Markdown file has a first H1 heading, **When** the command generates its index entry, **Then** the heading text is used as the label.
  - **Given** a Markdown file has no H1 heading, **When** the command generates its index entry, **Then** the filename is used as the label.
  - **Given** a Markdown file cannot be read, **When** the command generates the index, **Then** it exits with an error, reports `Not Found: source file unavailable`, and does not change README.md.

### FR-003: Render the documentation index

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** documentation files are discovered, **When** the command renders the index, **Then** it emits one Markdown link entry per file in alphabetical order using the format `- [<label>](<repository-relative-path>)`.
  - **Given** no Markdown files are found, **When** the command renders the index, **Then** it reports exactly `Not Found: no Markdown files found in docs/` and does not change README.md.
  - **Given** a label or path contains characters that are meaningful in Markdown links, **When** the command renders the index, **Then** the output escapes those characters so the entry remains a valid Markdown link.

### FR-004: Replace only the marked README section

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** README.md contains exactly one start marker and exactly one end marker, **When** the command runs successfully, **Then** it replaces only the content between the markers and preserves every other README.md byte.
  - **Given** README.md is missing, **When** the command runs, **Then** it exits with an error, reports `Not Found: README.md not found`, and does not create README.md.
  - **Given** README.md cannot be read or written, **When** the command runs, **Then** it exits with an error and leaves README.md unchanged.

### FR-005: Reject invalid marker sets

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** README.md has no start marker, **When** the command runs, **Then** it exits with an error and leaves README.md unchanged.
  - **Given** README.md has no end marker, **When** the command runs, **Then** it exits with an error and leaves README.md unchanged.
  - **Given** README.md contains a duplicated start marker or duplicated end marker, **When** the command runs, **Then** it exits with an error and leaves README.md unchanged.

### FR-006: Preserve idempotency

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** README.md has already been generated from unchanged source files, **When** the command runs again, **Then** README.md is byte-for-byte unchanged.
  - **Given** source files are unchanged but README.md is missing, **When** the command runs, **Then** it reports `Not Found: README.md not found` and does not create README.md.

### FR-007: Provide automated test coverage

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** normal documentation files and valid markers, **When** the test suite runs, **Then** normal index generation is verified.
  - **Given** `docs/` has no Markdown files, **When** the test suite runs, **Then** the exact `Not Found` output and unchanged README.md are verified.
  - **Given** README.md has missing or duplicated markers, **When** the test suite runs, **Then** error behavior and unchanged README.md are verified.
  - **Given** unchanged source files, **When** the test suite runs, **Then** repeated command execution is verified to leave README.md unchanged.

## Non-Functional Requirements

### NFR-001: Reliability

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** no external API is available, **When** the command runs, **Then** it completes without any API call and does not depend on network availability.
  - **Given** README.md is missing or unavailable, **When** the command runs, **Then** it exits non-zero and leaves the filesystem unchanged.
  - **Given** `docs/` is empty or missing, **When** the command runs, **Then** it reports `Not Found: no Markdown files found in docs/` and leaves README.md unchanged.
  - **Given** an API failure occurs in a future integration, **When** that integration is invoked, **Then** the command does not modify README.md and reports an error.

### NFR-002: Security

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** source files or environment data contain credentials or secrets, **When** the command generates output, **Then** it emits only derived labels and repository-relative paths and never emits secret values.
  - **Given** an error occurs, **When** the command reports it, **Then** the message does not include credentials, tokens, or other secret values.

### NFR-003: Local execution

- **Priority:** Low
- **Acceptance Criteria**
  - **Given** the command is run from the repository root without network access, **When** it executes, **Then** it uses only local files and completes successfully for valid inputs.

## Data and Interfaces

- **Command:** `python -m docsync`
- **Source directory:** `docs/`
- **Source files:** Markdown files directly inside `docs/`
- **Target file:** `README.md`
- **Start marker:** `<!-- docsync:start -->`
- **End marker:** `<!-- docsync:end -->`
- **Empty-data output:** `Not Found: no Markdown files found in docs/`
- **Index entry format:** `- [<label>](<repository-relative-path>)`

## Clarification Log

| Question | Answer |
|---|---|
| What exact format should each generated entry use? | Use a Markdown bullet link in the form `- [<label>](<repository-relative-path>)`. |
| What path should be used in an entry? | Use the repository-relative path, including `docs/`. |
| Where should the command be run? | From the repository root. |
| What should happen when README.md is missing? | Exit with an error, report `Not Found: README.md not found`, and do not create the file. |
| What should happen when a source file cannot be read? | Exit with an error, report `Not Found: source file unavailable`, and leave README.md unchanged. |
| How should an H1 heading be identified? | Use the first H1 heading in the file; use the filename if no H1 exists. |
| Does the command call an API? | No; it is local-only and does not use network services. |
| What does empty-data output mean? | Report exactly `Not Found: no Markdown files found in docs/` and leave README.md unchanged. |

## Assumptions

- The accepted defaults from the prior ANALYZE questions are used for entry format, repository-relative paths, command working directory, missing-file behavior, H1 parsing, and local-only execution.
- The command writes only the content between the markers, preserving the markers and all content outside the marked section.
- Error text for missing README.md and unreadable source files is an accepted default; the story does not specify exact wording.
- Markdown H1 parsing uses the first H1 heading in the file.

## Open Questions

- None.

## Out of Scope

- Scanning Markdown files in subdirectories of `docs/`.
- Updating README.md content outside the marker pair.
- Network or API integrations.
- Changing marker text or adding marker pairs.
- Any documentation index format other than the accepted default.

## Change Log

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-18 | Initial requirements generated from DEMO-1 story. |
