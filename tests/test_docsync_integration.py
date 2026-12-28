"""End-to-end coverage for the ``python -m docsync`` command."""

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from docsync.secrets import SecretDetectedError, ensure_safe_text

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


def secret_hit_count(text: str) -> int:
    """Count secret-like matches using the production detector."""
    try:
        ensure_safe_text(text)
    except SecretDetectedError:
        return 1
    return 0


def assert_no_secret_hits(*texts: str) -> None:
    """Assert that command output and README text contain no secret-like values."""
    assert [secret_hit_count(text) for text in texts] == [0] * len(texts)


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
    assert_no_secret_hits(
        result.stdout,
        result.stderr,
        (tmp_path / "README.md").read_text(encoding="utf-8"),
    )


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

    assert result.returncode == 0
    assert result.stdout == "Not Found: no Markdown files found in docs/\n"
    assert result.stderr == ""
    assert (tmp_path / "README.md").read_bytes() == original


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_missing_docs_exact_output_and_unchanged_readme(tmp_path: Path) -> None:
    """Report exact Not Found output without reading README when docs is missing."""
    readme = tmp_path / "README.md"
    readme.mkdir()

    result = run_docsync(tmp_path)

    assert result.returncode == 0
    assert result.stdout == "Not Found: no Markdown files found in docs/\n"
    assert result.stderr == ""
    assert readme.is_dir()


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_unreadable_source_exact_output_and_unchanged_readme(tmp_path: Path) -> None:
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
    assert result.stdout == ""
    assert result.stderr == "Error: source file unavailable\n"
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
    assert result.stdout == ""
    assert result.stderr == "Error: README.md not found\n"
    assert not (tmp_path / "README.md").exists()


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_unreadable_readme_preserves_filesystem(tmp_path: Path) -> None:
    """Report exact README failure without replacing an unreadable README path."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.md").write_text("# Alpha\n", encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.mkdir()

    result = run_docsync(tmp_path)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == "Error: README.md unavailable\n"
    assert readme.is_dir()


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_readme_write_failure_preserves_original(tmp_path: Path) -> None:
    """Report exact README failure and preserve bytes when replacement fails."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "a.md").write_text("# Alpha\n", encoding="utf-8")
    original = (
        "prefix\n"
        f"{START_MARKER}\n"
        "old\n"
        f"{END_MARKER}\n"
        "suffix\n"
    ).encode()
    write_readme(tmp_path, original)
    readme = tmp_path / "README.md"

    if os.name == "nt":
        readme.chmod(stat.S_IREAD)
        permission_mode = stat.S_IREAD
    else:
        tmp_path.chmod(stat.S_IRUSR | stat.S_IXUSR)
        permission_mode = stat.S_IRWXU

    try:
        result = run_docsync(tmp_path)
    finally:
        if os.name == "nt":
            readme.chmod(stat.S_IREAD | stat.S_IWRITE)
        else:
            tmp_path.chmod(permission_mode)

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == "Error: README.md unavailable\n"
    assert readme.read_bytes() == original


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
def test_invalid_markers_leave_readme_unchanged(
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
    assert result.stdout == ""
    assert result.stderr == (
        "Error: README.md must contain exactly one start marker and one end "
        "marker in the correct order\n"
    )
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
    assert first.stderr == ""
    assert second.stderr == ""
    assert (tmp_path / "README.md").read_bytes() == first_readme


@pytest.mark.integration
@pytest.mark.req("FR-007")
def test_secret_fixture_is_rejected_without_output_or_readme_change(
    tmp_path: Path,
) -> None:
    """Reject a secret fixture without emitting it or modifying README."""
    docs = tmp_path / "docs"
    docs.mkdir()
    secret = "test-token"
    (docs / "a.md").write_text(f"# {secret}\n", encoding="utf-8")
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
    assert result.stdout == ""
    assert result.stderr == "Error: secret-like value detected\n"
    assert secret not in result.stdout
    assert secret not in result.stderr
    assert (tmp_path / "README.md").read_bytes() == original
    assert_no_secret_hits(
        result.stdout,
        result.stderr,
        (tmp_path / "README.md").read_text(encoding="utf-8"),
    )
