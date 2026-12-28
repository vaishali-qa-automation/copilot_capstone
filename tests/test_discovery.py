from pathlib import Path

import pytest

from docsync.discovery import discover_markdown_files


@pytest.mark.req("FR-001")
def test_discovers_only_direct_markdown_files_in_alphabetical_order(tmp_path: Path) -> None:
    """Discovery returns only direct, case-insensitive Markdown files in sorted order."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "zeta.md").write_text("# Zeta", encoding="utf-8")
    (docs / "Alpha.md").write_text("# Alpha", encoding="utf-8")
    (docs / "beta.MD").write_text("# Uppercase", encoding="utf-8")
    (docs / "notes.txt").write_text("Not Markdown", encoding="utf-8")
    (docs / "directory.md").mkdir()
    nested = docs / "nested"
    nested.mkdir()
    (nested / "nested.md").write_text("# Nested", encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_bytes(b"unchanged")

    result = discover_markdown_files(tmp_path)

    assert result == ["docs/Alpha.md", "docs/beta.MD", "docs/zeta.md"]
    assert readme.read_bytes() == b"unchanged"


@pytest.mark.req("FR-001")
def test_rejects_symlinked_markdown_file(tmp_path: Path) -> None:
    """Discovery excludes symlinked Markdown files when symlinks are supported."""
    docs = tmp_path / "docs"
    docs.mkdir()
    target = tmp_path / "target.md"
    target.write_text("# Target", encoding="utf-8")
    symlink = docs / "linked.md"
    try:
        symlink.symlink_to(target)
    except (NotImplementedError, OSError) as error:
        pytest.skip(f"symlinks are not supported: {error}")

    assert discover_markdown_files(tmp_path) == []


@pytest.mark.req("FR-001")
def test_missing_or_empty_docs_returns_empty_result(tmp_path: Path) -> None:
    """Missing and empty docs directories return the defined empty result."""
    assert discover_markdown_files(tmp_path) == []

    (tmp_path / "docs").mkdir()
    assert discover_markdown_files(tmp_path) == []


@pytest.mark.req("FR-001")
def test_unreadable_docs_returns_empty_result(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A directory read failure returns the defined empty result."""
    docs = tmp_path / "docs"
    docs.mkdir()

    def fail_iterdir(self: Path) -> list[Path]:
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "iterdir", fail_iterdir)

    assert discover_markdown_files(tmp_path) == []
