---
description: Style rules for SDLC documents
applyTo: "docs/**/*.md"
---
- Use the templates from the `sdlc-templates` skill; keep section headings exactly as in the template.
- Give every requirement a stable ID (`FR-001`, `NFR-001`), every risk `R-001`, every task `T-001`, every finding `F-001`.
- Diagrams are Mermaid code blocks. Tables for comparisons; short sentences; no marketing language.
- Cross-reference by ID (e.g. "implements FR-003"), not by copying text.
- Missing information is the literal text `Not Found`; open questions go in an "Open Questions" section.
- No secrets, tokens or internal hostnames beyond what the story itself provides.
