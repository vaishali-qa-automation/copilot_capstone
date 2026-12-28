"""Discover documentation files for the docsync command."""

from pathlib import Path


def discover_markdown_files(repository_root: Path) -> list[str]:
    """Return sorted repository-relative paths for direct Markdown files."""
    docs_directory = repository_root / "docs"

    try:
        entries = list(docs_directory.iterdir())
    except OSError:
        return []

    paths: list[str] = []
    for entry in entries:
        if (
            entry.name.lower().endswith(".md")
            and not entry.is_symlink()
            and entry.is_file()
        ):
            paths.append(f"docs/{entry.name}")

    return sorted(paths)
