"""Extract labels from Markdown source files."""

import re
from pathlib import Path

from .secrets import ensure_safe_text


class SourceUnavailableError(Exception):
    """Raised when a discovered source file cannot be read."""


_FENCE_PATTERN = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")
_ATX_H1_PATTERN = re.compile(r"^ {0,3}#(?:[ \t]+|$)(.*)$")
_SETEXT_H1_PATTERN = re.compile(r"^ {0,3}=+[ \t]*$")
_ATX_CLOSING_HASHES_PATTERN = re.compile(r"[ \t]+#+[ \t]*$")


def extract_label(source_path: Path) -> str:
    """Return the first H1 text outside fenced code, or the filename."""
    try:
        source = source_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise SourceUnavailableError("source file unavailable") from None

    fence_character: str | None = None
    fence_length = 0
    previous_line: str | None = None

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
            previous_line = None
            continue

        atx_match = _ATX_H1_PATTERN.match(line)
        if atx_match:
            heading = _ATX_CLOSING_HASHES_PATTERN.sub("", atx_match.group(1)).strip()
            if heading:
                ensure_safe_text(heading)
                return heading

        if (
            previous_line is not None
            and _SETEXT_H1_PATTERN.match(line)
            and previous_line.strip()
        ):
            heading = previous_line.strip()
            ensure_safe_text(heading)
            return heading

        previous_line = line

    label = source_path.name
    ensure_safe_text(label)
    return label
