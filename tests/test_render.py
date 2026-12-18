import pytest

from docsync.render import render_markdown_index


@pytest.mark.req("FR-003")
def test_renders_sorted_markdown_bullet_links() -> None:
    """The renderer emits one sorted bullet link per path and label."""
    entries = [
        ("docs/zeta.md", "Zeta"),
        ("docs/Alpha.md", "Alpha"),
    ]

    result = render_markdown_index(entries)

    assert result == "- [Alpha](docs/Alpha.md)\n- [Zeta](docs/zeta.md)"


@pytest.mark.req("FR-003")
@pytest.mark.req("NFR-002")
def test_escapes_markdown_link_significant_characters() -> None:
    """The renderer conservatively escapes Markdown link-significant characters."""
    entries = [
        (
            "docs/a\\b[c](d)<e>.md",
            "Label \\ [brackets] (parens) <angles>",
        )
    ]

    result = render_markdown_index(entries)

    assert result == (
        r"- [Label \\ \[brackets\] \(parens\) \<angles\>]("
        r"docs/a\\b\[c\]\(d\)\<e\>.md)"
    )
