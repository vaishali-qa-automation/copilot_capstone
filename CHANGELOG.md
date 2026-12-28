# Changelog
All notable changes are documented here. Format: [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added
- Add DEMO-1: the local-only `python -m docsync` command, run from the repository root, for generating the documentation index from `docs/` into `README.md` without network/API access. For empty or missing docs, it prints exactly `Not Found: no Markdown files found in docs/` to stdout, leaves README unchanged, and exits 0. For invalid markers and a missing or unreadable README, it fails safely with exit 1 and README unchanged. Secret-like values emit `Error: secret-like value detected` to stderr and leave README unchanged.
