"""Minimal command-line entry point for docsync."""

from pathlib import Path

from .discovery import discover_markdown_files
from .headings import SourceUnavailableError, extract_label
from .render import render_markdown_index
from .updater import (
    InvalidMarkersError,
    ReadmeNotFoundError,
    ReadmeUnavailableError,
    update_readme,
)


def _report(message: str) -> None:
    """Write a fixed user-facing message."""
    print(message)


def main() -> int:
    """Run the command and return its process exit status."""
    repository_root = Path.cwd()
    paths = discover_markdown_files(repository_root)

    if not paths:
        _report("Not Found: no Markdown files found in docs/")
        return 1

    entries: list[tuple[str, str]] = []
    try:
        for path in paths:
            entries.append((path, extract_label(repository_root / path)))
    except SourceUnavailableError:
        _report("Not Found: source file unavailable")
        return 1

    rendered_index = render_markdown_index(entries)

    try:
        update_readme(repository_root / "README.md", rendered_index)
    except ReadmeNotFoundError:
        _report("Not Found: README.md not found")
        return 1
    except InvalidMarkersError:
        _report("Error: invalid README markers")
        return 1
    except ReadmeUnavailableError:
        _report("Error: README.md unavailable")
        return 1

    _report(rendered_index)
    return 0
