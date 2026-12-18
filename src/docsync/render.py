"""Render Markdown links for the docsync index."""

from collections.abc import Iterable

_MARKDOWN_LINK_ESCAPES = str.maketrans(
    {
        "\\": "\\\\",
        "[": "\\[",
        "]": "\\]",
        "(": "\\(",
        ")": "\\)",
        "<": "\\<",
        ">": "\\>",
    }
)


def _escape_link_text(value: str) -> str:
    """Escape characters that can alter Markdown link syntax."""
    return value.translate(_MARKDOWN_LINK_ESCAPES)


def render_markdown_index(entries: Iterable[tuple[str, str]]) -> str:
    """Return sorted Markdown bullet links for path and label pairs."""
    lines = [
        f"- [{_escape_link_text(label)}]({_escape_link_text(path)})"
        for path, label in sorted(entries, key=lambda entry: entry[0])
    ]
    return "\n".join(lines)
