# Architecture - DEMO-1

## 1. Context and Goals

DEMO-1 adds a local-only `python -m docsync` command that discovers Markdown files directly under `docs/`, derives labels from their first H1 headings, renders repository-relative Markdown links, and replaces only the README section between the exact `<!-- docsync:start -->` and `<!-- docsync:end -->` markers.

The design satisfies FR-001 through FR-007 and NFR-001 through NFR-003. It intentionally uses a single-process, file-based architecture with no network calls, database, queue, or background service.

## 2. Architecture Overview

```mermaid
flowchart LR
  U[User at repository root] --> CLI[CLI Entry Point]
  CLI --> DISC[Discovery]
  DISC --> HEAD[Heading Extractor]
  HEAD --> RENDER[Index Renderer]
  RENDER --> UPDATE[README Updater]
  UPDATE --> README[README.md]
  DISC -->|No Markdown files| ERR[Not Found Error]
  HEAD -->|Unreadable source| ERR
  UPDATE -->|Missing/invalid README| ERR
```

## 3. Components and Responsibilities

| Component | Responsibility | Inputs | Outputs | Implements |
|---|---|---|---|---|
| CLI Entry Point | Parses the fixed local command, coordinates the pipeline, maps errors to non-zero exit status, and emits user-facing text. | Repository root working directory | Exit status and stdout/stderr text | FR-001, FR-002, FR-003, FR-004, FR-005, FR-006 |
| Discovery | Lists only regular Markdown files directly inside `docs/`, sorts repository-relative paths alphabetically, and detects an empty or missing `docs/`. | `docs/` directory | Sorted `docs/*.md` paths or a defined empty-data result | FR-001, FR-003, NFR-001 |
| Heading Extractor | Reads each discovered file, finds the first H1 heading, and falls back to the filename when no H1 exists. | Discovered source path | Label text or source-unavailable error | FR-002, NFR-002 |
| Index Renderer | Escapes Markdown-link-significant characters and emits one bullet link per file in sorted order. | Sorted paths and labels | Complete index text | FR-003, NFR-002 |
| README Updater | Reads and validates exactly one start/end marker pair, builds replacement bytes, and atomically replaces README.md only after all validation and rendering succeeds. | README.md bytes and rendered index | Updated README.md or a defined error | FR-004, FR-005, FR-006, NFR-001 |

## 4. Technology Choices

| Concern | Choice | Alternatives considered | Rationale |
|---|---|---|---|
| Language/runtime | Python 3.11+ | JavaScript/Node.js, shell scripting | Python is the repository default, provides standard-library filesystem and text handling, and supports a clean `python -m docsync` module entry point. |
| CLI/module entry point | `python -m docsync` with a `src/docsync/__main__.py` entry point | Console-script wrapper, standalone executable | The fixed command requires no installation wrapper and works from the repository root with the repository's `src/` layout. |
| Testing | pytest with `pytest-cov` | unittest, nose | pytest is the repository default and supports focused unit tests plus fixture-based integration tests. |
| Linting | ruff | flake8, pylint | ruff is the repository default and checks the small Python codebase efficiently. |
| File writes | Read-then-validate, then atomic same-directory temporary-file replacement | Direct `Path.write_text`, in-place editing | Atomic replacement prevents a failed write or replace operation from partially modifying README.md and preserves bytes outside the marked section. |

## 5. Data Flow

```mermaid
sequenceDiagram
  participant U as User
  participant C as CLI
  participant D as Discovery
  participant H as Heading Extractor
  participant R as Index Renderer
  participant W as README Updater
  participant F as Local Files

  U->>C: python -m docsync
  C->>D: scan docs/
  D->>F: list direct entries
  F-->>D: entries
  D-->>C: sorted Markdown paths or empty result
  loop each path
    C->>H: extract label(path)
    H->>F: read source bytes/text
    F-->>H: source text
    H-->>C: H1 text or filename
  end
  C->>R: render(sorted paths, labels)
  R-->>C: index text
  C->>W: replace marked section(index)
  W->>F: read README.md
  F-->>W: README bytes
  W->>W: validate exactly one marker pair
  W->>F: write temporary file and atomically replace
  F-->>W: success
  W-->>C: success
  C-->>U: exit 0
```

On any error, the CLI emits the defined error text and exits non-zero; no README write is attempted unless discovery, all source reads, rendering, and README marker validation have succeeded.

## 6. Data Model / Output Document Structure

The command has no persistent data model. It operates on:

- A sorted list of repository-relative source paths, each in the form `docs/<filename>.md`.
- A label string per source path: the first H1 heading text, or the filename without its `.md` suffix.
- A rendered index containing one line per source: `- [<label>](<repository-relative-path>)`.

The output document is README.md. The start marker and end marker remain byte-for-byte in place, and only bytes strictly between them are replaced. A successful rendered section has the following shape:

```markdown
<!-- docsync:start -->
- [Label](docs/file.md)
<!-- docsync:end -->
```

The exact `Not Found` behaviours are:

- No Markdown files directly under `docs/`, including when `docs/` is missing: `Not Found: no Markdown files found in docs/`
- README.md missing: `Not Found: README.md not found`
- A discovered source file cannot be read: `Not Found: source file unavailable`
- Invalid marker set (missing or duplicated start/end marker): an error exits non-zero, leaves README.md unchanged, and reports a specific marker error; the requirements do not define exact marker-error text.

For an empty-data result, source-unavailable error, missing README, or invalid marker set, README.md is not changed.

## 7. Error Handling Strategy

| Failure | Detection | Behaviour | Requirement |
|---|---|---|---|
| API failure/timeout/rate limit | No API is part of the current design; a future integration must surface a typed failure. | Future integration must not modify README.md and must emit a generic error without secret values. | NFR-001 |
| Missing file | `docs/` absence or unreadable directory is treated as no Markdown files; README.md absence is detected before writing; source file read exceptions are caught. | Emit the exact required `Not Found` text where specified, exit non-zero, and leave README.md unchanged. | FR-001, FR-002, FR-004, NFR-001 |
| Empty repository | Discovery finds no direct regular `.md` files. | Emit exactly `Not Found: no Markdown files found in docs/`, exit non-zero, and leave README.md unchanged. | FR-001, FR-003, NFR-001 |
| Missing field | A source has no H1 heading. | Use the filename (without `.md`) as the label; this is not an error. | FR-002 |
| README cannot be read or written | Read exception or temporary-file write/replace exception is caught. | Exit non-zero, emit a generic error, and preserve the original README.md. | FR-004, NFR-001 |
| Invalid marker set | Count start marker occurrences and end marker occurrences; require exactly one of each and a valid start-before-end order. | Exit non-zero, emit a marker-specific error, and leave README.md unchanged. | FR-005 |

## 8. Security

- The command uses no credentials, environment secrets, API, or network service.
- Only derived H1 text or filename labels and repository-relative paths are rendered. File contents beyond the first H1 are never emitted.
- Error messages are fixed, generic strings and do not interpolate filesystem exception details, source content, environment values, or credentials.
- Discovery accepts only regular files directly inside `docs/` whose names end in `.md` using case-sensitive suffix matching. Paths are constructed from repository-relative names and are not executed or interpreted as commands.
- Rendering escapes Markdown link-significant characters in labels and paths so generated entries remain valid links. No HTML or shell interpretation is performed.
- The repository's dependency policy remains minimal: use only the Python standard library for runtime behavior; pytest, pytest-cov, and ruff are development dependencies. Dependencies should be reviewed with `pip-audit` before release.

## 9. NFR Mapping

| NFR | How the design satisfies it |
|---|---|
| NFR-001: Reliability | The pipeline performs no network or API calls, validates all inputs before write, and uses atomic same-directory replacement so failures do not partially modify README.md. |
| NFR-002: Security | It emits only derived labels and repository-relative paths, uses fixed error messages, and escapes Markdown-significant characters. |
| NFR-003: Local execution | The command uses only local `docs/` and `README.md` files and is runnable from the repository root without network access. |

## 10. Testing Strategy

The tests will cover the architecture's observable behavior:

- Unit tests for direct-only discovery and alphabetical sorting, first-H1 extraction and filename fallback, Markdown escaping, exact marker counting/order, and byte-preserving replacement.
- Fixture-based integration tests that run `python -m docsync` from a temporary repository root and verify normal generation, exact empty-data output, missing/unreadable source behavior, missing README behavior, missing/duplicated markers, and idempotency.
- Failure tests for source read failure and README read/write failure verify non-zero exit status and unchanged README bytes.
- Tests assert exact stdout/stderr for required `Not Found` cases and verify that no secret-like source content is emitted.
- The test suite is run with `python -m pytest`; lint is run separately with `python -m ruff check .`.

The single command that runs the tool is:

```text
python -m docsync
```

## 11. Risks and Open Issues

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-001 | Atomic replacement may not preserve README.md permissions or metadata on every platform. | Low | Medium | Test fixture repositories on supported platforms and preserve permissions where the platform APIs allow it; original bytes remain protected by atomic replacement. |
| R-002 | Markdown H1 parsing may misidentify headings in fenced code blocks or variants not covered by a simple parser. | Medium | Low | Define the extractor to recognize only a first-line `# ` H1 outside fenced code, and add tests for fenced-code and heading variants. |
| R-003 | A write or replace failure may leave a temporary file behind. | Low | Low | Create the temporary file in the README directory, clean it in a `finally` block, and never alter README.md until replace succeeds. |
| R-004 | Markdown escaping rules may differ across renderers. | Low | Medium | Use conservative escaping for backslashes, brackets, parentheses, and angle brackets, and verify generated links with representative tests. |

No open requirements questions remain.

## 12. Requirement Traceability

| Requirement | Component(s) |
|---|---|
| FR-001 | CLI Entry Point, Discovery |
| FR-002 | CLI Entry Point, Heading Extractor |
| FR-003 | CLI Entry Point, Index Renderer |
| FR-004 | CLI Entry Point, README Updater |
| FR-005 | CLI Entry Point, README Updater |
| FR-006 | CLI Entry Point, README Updater |
| FR-007 | CLI Entry Point, all pipeline components through pytest integration tests |
| NFR-001 | CLI Entry Point, Discovery, README Updater |
| NFR-002 | Heading Extractor, Index Renderer, CLI Entry Point |
| NFR-003 | CLI Entry Point, Discovery, README Updater |

## 13. Revision History

| Rev | Date | Change | Trigger (finding ID) |
|---|---|---|---|
| 1.0 | 2026-12-18 | Initial architecture for DEMO-1. | Initial draft |

RESULT
status: DONE
files: docs/stories/DEMO-1/architecture.md
summary: Added the DEMO-1 architecture with local file pipeline, exact Not Found behavior, security, testing, NFR mapping, risks, and traceability.
questions: none
