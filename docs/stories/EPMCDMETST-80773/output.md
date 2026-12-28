# EPMCDMETST-80773

## 1. Summary
DocSync generates a local Markdown documentation index.

## 2. Source
The story source is EPMCDMETST-80773.

## 3. Scope
The command scans direct-child Markdown files and updates the marked README section.

<!-- docsync:start -->
- [Alpha](docs/a.md)
- [Zeta](docs/z.MD)
<!-- docsync:end -->

## 4. Functional Requirements
The command discovers, labels, renders, and safely updates documentation links.

## 5. Non-Functional Requirements
The command remains local-only, reliable, and secret-safe.

## 6. Inputs and Outputs
The command accepts a repository root and emits a sorted Markdown index.

## 7. Assumptions
Markdown files are direct children of docs and labels use H1 text or filenames.

## 8. Open Questions
None.

## 9. Clarification Log
The required output format and failure behavior are defined.

## 10. Glossary
DocSync is the local documentation index command.

## 11. Change Log
Initial verification fixture generated for the story.
