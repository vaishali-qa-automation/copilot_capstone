# Architecture - EPMCDMETST-80773

## 1. Context and Goals

DocSync is a local `python -m docsync` command that discovers direct-child Markdown files in `docs/`, derives one label per file, renders an alphabetical Markdown index, and replaces only the section delimited by the exact DocSync markers in the repository-root `README.md`. The design must preserve README bytes outside the marker pair, operate without network/API access, and provide deterministic, fail-safe behavior for empty/missing docs and README failures (FR-001 through FR-007, NFR-001 and NFR-002).

## 2. Architecture Overview

```mermaid
flowchart LR
  CLI[CLI Orchestrator] --> Discovery[Discovery]
  Discovery --> CLI
  CLI --> Headings[Heading Label Extractor]
  Headings --> CLI
  CLI --> Renderer[Index Renderer]
  Renderer --> CLI
  CLI --> Updater[README Section Updater]
  Updater --> README[(README.md)]
  Docs[(docs/*)] --> Discovery
  Docs --> Headings
  Tests[Test Suite] --> CLI
```

The command has a single process and no service, queue, database, or network dependency. The CLI orchestrates the local components and owns process exit/output behavior.

## 3. Components and Responsibilities

| Component | Responsibility | Inputs | Outputs | Implements |
|---|---|---|---|---|
| CLI Orchestrator (`cli.py`) | Resolve the repository root, coordinate discovery, label extraction, rendering, and README update, and emit exact stdout/stderr and exit status. | Current working directory and command invocation | Fixed stdout/stderr text and exit code | FR-001–FR-007, NFR-002 |
| Discovery (`discovery.py`) | Enumerate direct-child regular files whose names end in `.md` case-insensitively, exclude symlinks and subdirectories, and sort repository-relative paths. | Repository root | Sorted `docs/<filename>` paths or an empty list | FR-001, FR-003 |
| Heading Label Extractor (`headings.py`) | Read a discovered Markdown file and return the plain text of the first ATX or Setext H1 outside fenced code, or the filename including extension when no H1 exists; reject any extracted heading label that matches the central secret detector. | Discovered source path | Plain label string or a typed secret-detection failure | FR-002, NFR-001 |
| Index Renderer (`render.py`) | Render one escaped Markdown bullet per path/label pair in alphabetical path order and reject any complete index text that matches the central secret detector. | Path/label pairs | Markdown index text or a typed secret-detection failure | FR-003, NFR-001 |
| README Section Updater (`updater.py`) | Read README bytes, validate exactly one ordered start/end marker pair, construct a replacement, scan the complete generated README for secret-like values, and atomically replace the marked section while preserving all other bytes. | README path and rendered index | Updated README or a typed failure | FR-004–FR-006, NFR-001 |
| Test Suite (`tests/`) | Exercise the components through unit and integration tests, including exact output, exit status, failure safety, idempotency, and secret scans of stdout, stderr, and generated README. | Temporary repositories and fixture Markdown/README files | Automated pass/fail evidence | FR-007, NFR-001 |

## 4. Technology Choices

| Concern | Choice | Alternatives considered | Rationale |
|---|---|---|---|
| Language/runtime | Python 3.11+ | Other runtimes | The repository already uses Python and the command is `python -m docsync`; Python 3.11 provides the required standard-library APIs and type support. |
| Filesystem/path handling | `pathlib.Path` and standard-library file APIs | Shell utilities or third-party filesystem libraries | Local, portable path handling avoids extra dependencies and supports direct-child-only scanning. |
| Markdown parsing | Small, fenced-code-aware H1 scanner | Full Markdown parser dependency | Requirements need only the first ATX or Setext H1; a focused scanner keeps behavior deterministic and avoids a dependency. |
| README replacement | Byte-oriented validation plus same-directory atomic `os.replace` | In-place text write or direct overwrite | Byte processing preserves unrelated README bytes; atomic replacement prevents a partially written README. |
| Testing | `pytest` | `unittest` | Existing repository configuration uses pytest and supports focused unit/integration tests. |
| Linting | `ruff` | `flake8`/`pylint` | Existing repository configuration uses ruff with Python 3.11 targeting. |

## 5. Data Flow

```mermaid
sequenceDiagram
  participant U as User
  participant C as CLI Orchestrator
  participant D as Discovery
  participant H as Heading Label Extractor
  participant R as Index Renderer
  participant P as README Section Updater
  participant F as Filesystem

  U->>C: python -m docsync
  C->>D: discover(repository root)
  D->>F: list direct children of docs/
  F-->>D: entries or unavailable
  D-->>C: sorted docs/<name> paths
  alt no Markdown paths
    C-->>U: stdout "Not Found: no Markdown files found in docs/"\n, exit 0
  else Markdown paths found
    loop each path
      C->>H: extract label(path)
      H->>F: read source bytes/text
      F-->>H: source or unavailable
      H->>H: scan heading label for secret-like values
      alt secret-like heading label
        H-->>C: typed secret-detection failure
        C-->>U: stderr "Error: secret-like value detected"\n, exit 1
      else label is safe
        H-->>C: plain label
      end
    end
    C->>R: render(path, label pairs)
    R->>R: scan complete rendered index for secret-like values
    alt secret-like value in index
      R-->>C: typed secret-detection failure
      C-->>U: stderr "Error: secret-like value detected"\n, exit 1
    else index is safe
      R-->>C: Markdown bullets
    end
    C->>P: update README with rendered index
    P->>F: read README bytes
    F-->>P: README bytes or failure
    P->>P: validate exactly one ordered marker pair
    P->>P: scan complete generated README for secret-like values
    alt secret-like value in generated README
      P-->>C: typed secret-detection failure
      C-->>U: stderr "Error: secret-like value detected"\n, exit 1
    else generated README is safe
      P->>F: write temporary file and atomically replace README
      F-->>P: success or failure
      P-->>C: success or typed failure
      C-->>U: rendered index\n, exit 0, or fixed error, exit 1
    end
  end
```

## 6. Data Model / Output Document Structure

The generated index is a newline-separated sequence of bullets:

```text
- [label](docs/<relative-path>)
- [label](docs/<relative-path>)
```

- Paths are repository-relative, sorted alphabetically, and contain only direct-child filenames under `docs/`.
- Labels are the plain text of the first ATX or Setext H1 outside fenced code; if none exists, the label is the filename including its extension.
- Markdown link text and destination characters are escaped so labels or filenames cannot alter link syntax.
- The README replacement is exactly one newline, the rendered index, and one newline between the start marker and end marker. The start marker, end marker, and every README byte outside that region remain unchanged.
- `Not Found` behavior: when `docs/` is missing or contains no case-insensitive `.md` direct-child files, stdout is exactly `Not Found: no Markdown files found in docs/\n`, stderr is empty, README is not read or modified, and the process exits 0.
- Normal success writes the rendered index to stdout with a final newline and exits 0.
- Invalid markers and README read/write failures write only the specified fixed error to stderr and exit 1; README remains unchanged.
- Secret-like heading labels, complete index text, or complete generated README: stdout is empty, stderr is exactly `Error: secret-like value detected\n`, exit 1, and README is unchanged. The command fails closed rather than redacting or emitting the matched value.

## 7. Error Handling Strategy

| Failure | Detection | Behaviour | Requirement |
|---|---|---|---|
| API failure/timeout/rate limit | Not applicable; the command performs no API call | No network or API path exists; local execution continues without an API dependency | NFR-002 |
| Missing or unreadable README | `read_bytes()` raises `FileNotFoundError`/`OSError`, or the atomic write fails | Emit a fixed error to stderr, exit 1, and leave README unchanged; do not create README | FR-005, NFR-002 |
| README cannot be written | Same-directory temporary file creation/write/fsync/replace fails | Emit a fixed error to stderr, exit 1, remove the temporary file, and leave the original README unchanged | FR-005 |
| Invalid marker pair | Marker counts are not exactly one each, or start is not before end | Emit exactly `Error: README.md must contain exactly one start marker and one end marker in the correct order` to stderr, exit 1, and leave README unchanged | FR-004 |
| Empty or missing `docs/` | Discovery yields no direct-child `.md` file or the directory cannot be listed | Emit exactly `Not Found: no Markdown files found in docs/` to stdout with a final newline, emit no stderr, leave README unchanged, and exit 0 | FR-001, FR-003 |
| Missing field | No external record fields are consumed; a source file with no H1 is not an error | Use the filename including extension as the label | FR-002 |
| Source file unreadable | Source read raises `OSError` or decoding error | Fail safely with a fixed error to stderr, exit 1, and leave README unchanged | FR-002, FR-005 |
| Secret-like value detected | Heading-label, complete-index, or complete-generated-README secret detector finds a credential, token, key, password, or test fixture canary | Emit only `Error: secret-like value detected` to stderr, exit 1, leave stdout empty and README unchanged; do not redact or echo the matched value | NFR-001 |

## 8. Security

- Secrets: the command reads only local Markdown and README files and never sends data over a network. A central secret detector applies known credential/token/key/password patterns and test fixture canaries to extracted heading labels, complete rendered index text (including filenames), and the complete generated README before write. If any match is found, the command fails closed: it emits only the fixed `Error: secret-like value detected` stderr message, exits 1, emits no stdout, and leaves README unchanged. It never redacts or echoes the matched value. The command must not print source/README contents or exception details; only fixed user-facing messages and the generated index are emitted.
- Input validation: discovery accepts only direct-child regular files ending in `.md` case-insensitively and rejects symlinks. Marker validation requires exact byte strings and exactly one ordered pair. Labels and destinations are escaped before Markdown rendering.
- Redaction: no redaction is performed. A secret-like heading label or filename is rejected before rendering; a secret-like complete index or generated README is rejected before write. This policy prevents a credential or token from being copied into stdout, stderr, or README.
- Dependency policy: use only the Python 3.11+ standard library at runtime; test/lint dependencies are pytest and ruff. Any future dependency requires a documented review and vulnerability check.

## 9. NFR Mapping

| NFR | How the design satisfies it |
|---|---|
| NFR-001 | The central secret detector rejects secret-like heading labels, complete index text including filenames, and the complete generated README. Matches cause a fixed safe failure with empty stdout, no matched value in stderr, and no README modification. Tests run secret scans over stdout, stderr, and generated README and require zero hits. |
| NFR-002 | All operations are local; discovery and README failures are handled without API calls; empty/missing docs is a deterministic no-op; README read/validation/write failures leave the original unchanged. |

## 10. Testing Strategy

- Unit tests cover case-insensitive `.md` discovery, direct-child-only behavior, alphabetical sorting, ATX/Setext H1 extraction, filename fallback, fenced-code exclusion, escaping, marker validation, and atomic-write failure cleanup.
- Integration tests invoke `python -m docsync` in temporary repository roots and verify normal generation, missing/empty docs, invalid markers, missing/unreadable README, write failure, exact stdout/stderr, exit codes, README preservation, and byte-for-byte idempotency.
- Content-quality checks assert exact bullet syntax and ordering, exact `Not Found` behavior, exact invalid-marker error text, and that README bytes outside the marker section remain unchanged.
- Secret-fixture tests seed credential, token, key, password, and test-canary values in heading labels and filenames. They assert the fixed secret-detection stderr, exit 1, empty stdout, and unchanged README. A secret scan is run over stdout, stderr, and the generated README for normal and secret-fixture cases; every scan must return 0 hits.
- The single command that runs the tool is:

```text
python -m docsync
```

The test suite runs with `python -m pytest`.

## 11. Risks and Open Issues

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-001 | A source file changes during discovery/read, producing a stale or partial index. | Low | Medium | Read each discovered file once and fail safely on read errors; tests can simulate source changes. |
| R-002 | Atomic replacement can fail after temporary-file creation, leaving a temporary file. | Low | Medium | Always clean up the temporary file in a `finally` block and preserve the original README. |
| R-003 | Markdown heading syntax is ambiguous or malformed. | Medium | Low | Use a small documented scanner for first ATX/Setext H1 outside fenced code and fall back to filename when no valid H1 exists. |
| R-004 | A filename or label contains Markdown syntax characters. | Medium | Medium | Escape link text and destination characters before rendering and test special characters. |
| R-005 | A secret detector misses a credential shape or flags benign text. | Medium | High | Use a maintainable central detector for known credential/token/key/password patterns and test canaries, fail closed on matches, and require zero-hit secret scans of stdout, stderr, and generated README. |

## 12. Requirement Traceability

| Requirement | Component(s) |
|---|---|
| FR-001 | CLI Orchestrator, Discovery |
| FR-002 | CLI Orchestrator, Heading Label Extractor |
| FR-003 | CLI Orchestrator, Index Renderer |
| FR-004 | CLI Orchestrator, README Section Updater |
| FR-005 | CLI Orchestrator, README Section Updater |
| FR-006 | README Section Updater |
| FR-007 | CLI Orchestrator, Test Suite |
| NFR-001 | CLI Orchestrator, Heading Label Extractor, Index Renderer, README Section Updater, Test Suite |
| NFR-002 | CLI Orchestrator, Discovery, README Section Updater |

## 13. Revision History

| Rev | Date | Change | Trigger (finding ID) |
|---|---|---|---|
| 1 | 2026-12-28 | Initial architecture draft for EPMCDMETST-80773. | Initial draft |
| 2 | 2026-12-28 | Define NFR-001 secret handling policy. Add secret scans for stdout, stderr, and the generated README. confirm BLOCKER F-001. | F-001 |
| 3 | 2026-12-28 | Reconcile the architecture with the latest requirements by specifying the exact empty/missing docs stdout text. | Requirements reconciliation |
