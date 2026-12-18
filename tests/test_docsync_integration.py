"""End-to-end coverage for the ``python -m docsync`` command."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRECTORY = PROJECT_ROOT / "src"
START_MARKER = "<!-- docsync:start -->"
END_MARKER = "<!-- docsync:end -->"


def run_docsync(repository: Path) -> subprocess.CompletedProcess[str]:
    """Run docsync from a temporary repository root."""
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(SOURCE_DIRECTORY)

    return subprocess.run(
        [sys.executable, "-m", "docsync"],
        cwd=repository,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def write_readme(repository: Path, contents: bytes) -> None:
    """Write fixture README bytes."""
    (repository / "README.md").write_bytes(contents)


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_normal_generation_from_temporary_repository(tmp_path: Path) -> None:
    """Generate sorted links and preserve README bytes outside markers."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "b.md").write_text("# Bravo\n", encoding="utf-8")
    (docs / "a.md").write_text("# Alpha\n", encoding="utf-8")
    write_readme(
        tmp_path,
        (
            "prefix\n"
            f"{START_MARKER}\n"
            "old\n"
            f"{END_MARKER}\n"
            "suffix\n"
        ).encode(),
    )

    result = run_docsync(tmp_path)

    assert result.returncode == 0
    assert result.stdout == (
        "- [Alpha](docs/a.md)\n"
        "- [Bravo](docs/b.md)\n"
    )
    assert result.stderr == ""
    assert (tmp_path / "README.md").read_bytes() == (
        "prefix\n"
        f"{START_MARKER}\n"
        "- [Alpha](docs/a.md)\n"
        "- [Bravo](docs/b.md)\n"
        f"{END_MARKER}\n"
        "suffix\n"
    ).encode()


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_empty_docs_exact_output_and_unchanged_readme(tmp_path: Path) -> None:
    """Report exact Not Found output when docs is empty."""
    (tmp_path / "docs").mkdir()
    original = (
        "prefix\n"
        f"{START_MARKER}\n"
        "old\n"
        f"{END_MARKER}\n"
        "suffix\n"
    ).encode()
    write_readme(tmp_path, original)

    result = run_docsync(tmp_path)

    assert result.returncode == 1
    assert result.stdout == "Not Found: no Markdown files found in docs/\n"
    assert result.stderr == ""
    assert (tmp_path / "README.md").read_bytes() == original


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_unreadable_source_exact_output_and_unchanged_readme(
    tmp_path: Path,
) -> None:
    """Report exact source failure when a source cannot be decoded."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "bad.md").write_bytes(b"\xff")
    original = (
        "prefix\n"
        f"{START_MARKER}\n"
        "old\n"
        f"{END_MARKER}\n"
        "suffix\n"
    ).encode()
    write_readme(tmp_path, original)

    result = run_docsync(tmp_path)

    assert result.returncode == 1
    assert result.stdout == "Not Found: source file unavailable\n"
    assert result.stderr == ""
    assert (tmp_path / "README.md").read_bytes() == original


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_missing_readme_does_not_create_file(tmp_path: Path) -> None:
    """Report exact missing-README failure without creating README.md."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.md").write_text("# Alpha\n", encoding="utf-8")

    result = run_docsync(tmp_path)

    assert result.returncode == 1
    assert result.stdout == "Not Found: README.md not found\n"
    assert result.stderr == ""
    assert not (tmp_path / "README.md").exists()


@pytest.mark.integration
@pytest.mark.req("FR-007")
@pytest.mark.parametrize(
    "original",
    [
        pytest.param(
            "prefix\n"
            f"{START_MARKER}\n"
            "old\n"
            "suffix\n",
            id="missing-end-marker",
        ),
        pytest.param(
            "prefix\n"
            f"{START_MARKER}\n"
            "old\n"
            f"{START_MARKER}\n"
            f"{END_MARKER}\n"
            f"{END_MARKER}\n"
            "suffix\n",
            id="duplicate-markers",
        ),
    ],
)
def test_missing_or_duplicate_markers_leave_readme_unchanged(
    tmp_path: Path,
    original: str,
) -> None:
    """Leave README unchanged when markers are missing or duplicated."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.md").write_text("# Alpha\n", encoding="utf-8")
    original_bytes = original.encode()
    write_readme(tmp_path, original_bytes)

    result = run_docsync(tmp_path)

    assert result.returncode == 1
    assert result.stdout == "Error: invalid README markers\n"
    assert result.stderr == ""
    assert (tmp_path / "README.md").read_bytes() == original_bytes


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_repeated_execution_is_byte_for_byte_idempotent(tmp_path: Path) -> None:
    """Produce byte-for-byte identical README content after a repeat run."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.md").write_text("# Alpha\n", encoding="utf-8")
    write_readme(
        tmp_path,
        (
            "prefix\n"
            f"{START_MARKER}\n"
            "old\n"
            f"{END_MARKER}\n"
            "suffix\n"
        ).encode(),
    )

    first = run_docsync(tmp_path)
    first_readme = (tmp_path / "README.md").read_bytes()
    second = run_docsync(tmp_path)

    assert first.returncode == 0
    assert second.returncode == 0
    assert first.stdout == "- [Alpha](docs/a.md)\n"
    assert second.stdout == first.stdout
    assert (tmp_path / "README.md").read_bytes() == first_readme


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_secret_like_source_content_is_not_emitted(tmp_path: Path) -> None:
    """Never emit secret-like source content."""
    docs = tmp_path / "docs"
    docs.mkdir()
    secret = "ghp_0123456789abcdefghijklmnopqrstuvwxyz"
    (docs / "a.md").write_text(
        f"# Safe Heading\n\n{secret}\n",
        encoding="utf-8",
    )
    write_readme(
        tmp_path,
        (
            "prefix\n"
            f"{START_MARKER}\n"
            "old\n"
            f"{END_MARKER}\n"
            "suffix\n"
        ).encode(),
    )

    result = run_docsync(tmp_path)

    assert result.returncode == 0
    assert result.stdout == "- [Safe Heading](docs/a.md)\n"
    assert secret not in result.stdout
    assert secret not in (tmp_path / "README.md").read_text(encoding="utf-8")
