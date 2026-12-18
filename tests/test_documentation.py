"""Documentation coverage for the local docsync command."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.req("NFR-003")
def test_readme_documents_local_docsync_command() -> None:
    """The README documents the command, behavior, and local-only usage."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "python -m docsync" in readme
    assert "repository root" in readme
    assert "local-only" in readme
    assert "docs/" in readme
    assert "README.md" in readme


@pytest.mark.req("NFR-003")
def test_changelog_records_docsync_change() -> None:
    """The Unreleased changelog records the docsync command."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert "## [Unreleased]" in changelog
    assert "python -m docsync" in changelog
    assert "local-only" in changelog
