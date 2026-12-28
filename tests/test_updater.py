import os
from pathlib import Path

import pytest

from docsync.secrets import SecretDetectedError
from docsync.updater import (
    InvalidMarkersError,
    ReadmeUnavailableError,
    update_readme,
)


@pytest.mark.req("FR-004")
def test_replaces_only_between_exact_unique_markers(tmp_path: Path) -> None:
    """The updater preserves every byte outside one valid marker pair."""
    readme = tmp_path / "README.md"
    readme.write_bytes(
        b"\xffprefix\r\n<!-- docsync:start -->\r\nold\r\n"
        b"<!-- docsync:end -->\r\nsuffix\x00"
    )

    update_readme(readme, "- [Guide](docs/guide.md)")

    assert readme.read_bytes() == (
        b"\xffprefix\r\n<!-- docsync:start -->\n"
        b"- [Guide](docs/guide.md)\n<!-- docsync:end -->\r\nsuffix\x00"
    )


@pytest.mark.req("FR-005")
@pytest.mark.parametrize(
    "contents",
    [
        b"<!-- docsync:start -->\nold\n",
        b"old\n<!-- docsync:end -->",
        (
            b"<!-- docsync:start -->\n<!-- docsync:start -->\n"
            b"<!-- docsync:end -->"
        ),
        (
            b"<!-- docsync:start -->\n<!-- docsync:end -->\n"
            b"<!-- docsync:end -->"
        ),
        b"<!-- docsync:end -->\n<!-- docsync:start -->",
    ],
)
def test_missing_or_duplicate_markers_leaves_readme_unchanged(
    tmp_path: Path, contents: bytes
) -> None:
    """Missing, duplicated, or out-of-order markers are rejected."""
    readme = tmp_path / "README.md"
    readme.write_bytes(contents)

    with pytest.raises(InvalidMarkersError):
        update_readme(readme, "- [Guide](docs/guide.md)")

    assert readme.read_bytes() == contents


@pytest.mark.req("FR-004")
def test_read_or_write_failure_leaves_readme_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Read and temporary-write failures preserve the original bytes."""
    readme = tmp_path / "README.md"
    original = b"<!-- docsync:start -->\nold\n<!-- docsync:end -->"
    readme.write_bytes(original)

    def fail_read(self: Path) -> bytes:
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "read_bytes", fail_read)
    with pytest.raises(ReadmeUnavailableError):
        update_readme(readme, "- [Guide](docs/guide.md)")
    monkeypatch.undo()

    assert readme.read_bytes() == original

    def fail_fdopen(fd: int, mode: str, *args: object, **kwargs: object) -> object:
        raise OSError("write failed")

    monkeypatch.setattr(os, "fdopen", fail_fdopen)
    with pytest.raises(ReadmeUnavailableError):
        update_readme(readme, "- [Guide](docs/guide.md)")

    assert readme.read_bytes() == original


@pytest.mark.req("FR-004")
def test_atomic_replace_cleans_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed atomic replacement preserves README and removes its temporary file."""
    readme = tmp_path / "README.md"
    original = b"<!-- docsync:start -->\nold\n<!-- docsync:end -->"
    readme.write_bytes(original)

    def fail_replace(source: str | bytes | os.PathLike[str], destination: str | bytes | os.PathLike[str]) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(os, "replace", fail_replace)

    with pytest.raises(ReadmeUnavailableError):
        update_readme(readme, "- [Guide](docs/guide.md)")

    assert readme.read_bytes() == original
    assert sorted(path.name for path in tmp_path.iterdir()) == ["README.md"]


@pytest.mark.req("NFR-001")
def test_secret_like_generated_readme_raises_typed_secret_error(
    tmp_path: Path,
) -> None:
    """The complete generated README is rejected before any write."""
    readme = tmp_path / "README.md"
    original = b"<!-- docsync:start -->\nold\n<!-- docsync:end -->"
    readme.write_bytes(original)

    with pytest.raises(SecretDetectedError, match="secret-like value detected"):
        update_readme(readme, "password = hunter2")

    assert readme.read_bytes() == original


@pytest.mark.req("FR-006")
def test_second_update_is_byte_for_byte_identical(tmp_path: Path) -> None:
    """A repeated unchanged update does not alter README bytes."""
    readme = tmp_path / "README.md"
    readme.write_bytes(
        b"\xffprefix\r\n<!-- docsync:start -->\r\nold\r\n"
        b"<!-- docsync:end -->\r\nsuffix\x00"
    )
    rendered_index = "- [Guide](docs/guide.md)"

    update_readme(readme, rendered_index)
    first = readme.read_bytes()
    update_readme(readme, rendered_index)

    assert readme.read_bytes() == first
