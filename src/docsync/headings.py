"""Extract labels from Markdown source files."""

import re
from pathlib import Path


class SourceUnavailableError(Exception):
    """Raised when a discovered source file cannot be read."""


_FENCE_PATTERN = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")


def extract_label(source_path: Path) -> str:
    """Return the first H1 text outside fenced code, or the filename."""
    try:
        source = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise SourceUnavailableError("source file unavailable") from None

    fence_character: str | None = None
    fence_length = 0

    for line in source.splitlines():
        fence_match = _FENCE_PATTERN.match(line)

        if fence_character is not None:
            if (
                fence_match
                and fence_match.group(2)[0] == fence_character
                and len(fence_match.group(2)) >= fence_length
                and not fence_match.group(3).strip()
            ):
                fence_character = None
                fence_length = 0
            continue

        if fence_match:
            marker = fence_match.group(2)
            fence_character = marker[0]
            fence_length = len(marker)
            continue

        if line.startswith("# "):
            heading = line[2:].strip()
            if heading:
                return heading

    return source_path.stem
