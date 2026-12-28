"""Minimal command-line entry point for docsync."""

import sys
from pathlib import Path

from .discovery import discover_markdown_files
from .headings import SourceUnavailableError, extract_label
from .render import render_markdown_index
from .secrets import SecretDetectedError
from .updater import (
    InvalidMarkersError,
    ReadmeNotFoundError,
    ReadmeUnavailableError,
    update_readme,
)


def _report(message: str, *, error: bool = False) -> None:
    """Write a fixed user-facing message."""
    print(message, file=sys.stderr if error else sys.stdout)


def main() -> int:
    """Run the command and return its process exit status."""
    repository_root = Path.cwd()
    paths = discover_markdown_files(repository_root)

    if not paths:
        _report("Not Found: no Markdown files found in docs/")
        return 0

    entries: list[tuple[str, str]] = []
    try:
        for path in paths:
            entries.append((path, extract_label(repository_root / path)))
    except SourceUnavailableError:
        _report("Error: source file unavailable", error=True)
        return 1
    except SecretDetectedError:
        _report("Error: secret-like value detected", error=True)
        return 1

    try:
        rendered_index = render_markdown_index(entries)
    except SecretDetectedError:
        _report("Error: secret-like value detected", error=True)
        return 1

    try:
        update_readme(repository_root / "README.md", rendered_index)
    except ReadmeNotFoundError:
        _report("Error: README.md not found", error=True)
        return 1
    except InvalidMarkersError:
        _report(
            "Error: README.md must contain exactly one start marker and one "
            "end marker in the correct order",
            error=True,
        )
        return 1
    except ReadmeUnavailableError:
        _report("Error: README.md unavailable", error=True)
        return 1
    except SecretDetectedError:
        _report("Error: secret-like value detected", error=True)
        return 1

    _report(rendered_index)
    return 0
