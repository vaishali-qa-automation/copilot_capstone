# EPMCDMETST-80773: Sync a documentation index into README

- **Type:** Story
- **Status:** Open
- **Priority:** Low
- **Labels:** Not Found
- **Components:** Not Found

## Description

As a developer, I want a local command to keep a documentation index in README.md in sync with Markdown files in docs/, so contributors can find the project documentation quickly.

Scope
- Scan Markdown files directly inside docs/, not subdirectories.
- Update only the README section between the DocSync start and end markers.
- Do not use network services.

Acceptance criteria
1. Running python -m docsync lists Markdown files in alphabetical order using their relative paths.
2. Use each file's first H1 heading as its label; if there is no H1, use its filename.
3. If docs/ contains no Markdown files, show: Not Found: no Markdown files found in docs/
4. Replace only the content between exactly one start marker and one end marker in README.md; preserve all other content.
5. If either marker is missing or duplicated, exit with an error and leave README.md unchanged.
6. Running the command again without source changes makes no further README changes.
7. Tests cover normal generation, empty docs/, invalid markers, and idempotency.

README markers (literal text)
<!-- docsync:start -->
<!-- docsync:end -->
