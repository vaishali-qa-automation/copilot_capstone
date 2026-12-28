from pathlib import Path

import pytest

from docsync.headings import SourceUnavailableError, extract_label
from docsync.secrets import SecretDetectedError


@pytest.mark.req("FR-002")
def test_first_h1_outside_fences_is_used(tmp_path: Path) -> None:
    """The first H1 outside a fenced block becomes the label."""
    source = tmp_path / "guide.md"
    source.write_text(
        "```markdown\n# Fenced heading\n```\n# First real heading\n# Later heading\n",
        encoding="utf-8",
    )

    assert extract_label(source) == "First real heading"


@pytest.mark.req("FR-002")
def test_setext_h1_is_used(tmp_path: Path) -> None:
    """The first Setext H1 outside a fenced block becomes the label."""
    source = tmp_path / "guide.md"
    source.write_text(
        "```markdown\nSetext fenced\n===\n```\nSetext real\n===\n",
        encoding="utf-8",
    )

    assert extract_label(source) == "Setext real"


@pytest.mark.req("FR-002")
def test_missing_h1_uses_filename_including_extension(tmp_path: Path) -> None:
    """A source without an H1 falls back to the complete filename."""
    source = tmp_path / "fallback-name.MD"
    source.write_text("## Not an H1\n", encoding="utf-8")

    assert extract_label(source) == "fallback-name.MD"


@pytest.mark.req("FR-002")
@pytest.mark.req("NFR-002")
def test_unreadable_source_raises_typed_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Source read failures become a generic typed error."""
    source = tmp_path / "unreadable.md"

    def fail_read_text(self: Path, *args: object, **kwargs: object) -> str:
        raise PermissionError("secret-like filesystem detail")

    monkeypatch.setattr(Path, "read_text", fail_read_text)

    with pytest.raises(SourceUnavailableError) as error:
        extract_label(source)

    assert str(error.value) == "source file unavailable"


@pytest.mark.req("FR-002")
def test_invalid_utf8_source_raises_typed_error(tmp_path: Path) -> None:
    """Invalid UTF-8 becomes the same generic typed source failure."""
    source = tmp_path / "invalid.md"
    source.write_bytes(b"# Heading\n\xff")

    with pytest.raises(SourceUnavailableError) as error:
        extract_label(source)

    assert str(error.value) == "source file unavailable"


@pytest.mark.req("NFR-001")
def test_secret_like_heading_raises_typed_secret_error(tmp_path: Path) -> None:
    """A secret-like extracted label is rejected by the central detector."""
    source = tmp_path / "guide.md"
    source.write_text("# test-token\n", encoding="utf-8")

    with pytest.raises(SecretDetectedError) as error:
        extract_label(source)

    assert str(error.value) == "secret-like value detected"
