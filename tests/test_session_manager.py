"""Tests for per-story duplicate-work prevention."""

import json
from pathlib import Path

import pytest

from scripts.session_manager import check_session, register_session


@pytest.mark.req("NFR-003")
def test_same_source_and_existing_output_returns_no_update(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An unchanged source with an existing requirements file is not recreated."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    source_file = tmp_path / "story.md"
    source_file.write_text("# Story\n", encoding="utf-8")
    output = tmp_path / "STORY-1" / "requirements.md"
    output.parent.mkdir(parents=True)
    output.write_text("# Requirements\n", encoding="utf-8")
    register_session(
        "STORY-1",
        source=str(source_file),
        source_kind="file",
        output=output,
    )

    result = check_session(
        "STORY-1",
        source=str(source_file),
        output=output,
    )

    assert result["decision"] == "NO_UPDATE"


@pytest.mark.req("NFR-003")
def test_changed_source_content_returns_new_update(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Changed story content permits a new requirements update."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    source_file = tmp_path / "story.md"
    source_file.write_text("# Story v1\n", encoding="utf-8")
    output = tmp_path / "STORY-1" / "requirements.md"
    output.parent.mkdir(parents=True)
    output.write_text("# Requirements v1\n", encoding="utf-8")
    register_session(
        "STORY-1",
        source=str(source_file),
        source_kind="file",
        output=output,
    )
    source_file.write_text("# Story v2\n", encoding="utf-8")

    result = check_session(
        "STORY-1",
        source=str(source_file),
        output=output,
    )

    assert result["decision"] == "NEW_UPDATE"


@pytest.mark.req("NFR-003")
def test_existing_output_without_session_state_returns_no_update(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Legacy output is not overwritten when session fingerprints are unavailable."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    source_file = tmp_path / "story.md"
    source_file.write_text("# Story\n", encoding="utf-8")
    output = tmp_path / "STORY-1" / "requirements.md"
    output.parent.mkdir(parents=True)
    output.write_text("# Requirements\n", encoding="utf-8")

    result = check_session(
        "STORY-1",
        source=str(source_file),
        output=output,
    )

    assert result["decision"] == "NO_UPDATE"


@pytest.mark.req("NFR-003")
def test_missing_output_returns_new_update(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A missing requirements file permits creation."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    source_file = tmp_path / "story.md"
    source_file.write_text("# Story\n", encoding="utf-8")
    output = tmp_path / "STORY-1" / "requirements.md"

    result = check_session(
        "STORY-1",
        source=str(source_file),
        output=output,
    )

    assert result["decision"] == "NEW_UPDATE"


@pytest.mark.req("NFR-003")
def test_register_writes_source_and_output_fingerprints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Registration persists source, story, and output fingerprints."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    source_file = tmp_path / "story.md"
    source_file.write_text("# Story\n", encoding="utf-8")
    output = tmp_path / "STORY-1" / "requirements.md"
    output.parent.mkdir(parents=True)
    output.write_text("# Requirements\n", encoding="utf-8")

    register_session(
        "STORY-1",
        source=str(source_file),
        source_kind="file",
        output=output,
    )

    session = json.loads(
        (tmp_path / "STORY-1" / "session.json").read_text(encoding="utf-8")
    )
    assert session["source_fingerprint"]
    assert session["output_fingerprint"]


@pytest.mark.req("NFR-003")
def test_remote_source_check_requires_direct_current_fetch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A remote identifier cannot prove that story content is unchanged."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    output = tmp_path / "STORY-1" / "requirements.md"
    output.parent.mkdir(parents=True)
    output.write_text("# Requirements\n", encoding="utf-8")

    result = check_session(
        "STORY-1",
        source="STORY-1",
        source_kind="identifier",
        output=output,
    )

    assert result["decision"] == "NEW_UPDATE"


@pytest.mark.req("NFR-003")
def test_same_pasted_text_and_existing_output_returns_no_update(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Unchanged pasted text does not recreate existing requirements."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    output = tmp_path / "STORY-1" / "requirements.md"
    output.parent.mkdir(parents=True)
    output.write_text("# Requirements\n", encoding="utf-8")
    register_session(
        "STORY-1",
        source="# Story\n",
        source_kind="text",
        output=output,
    )

    result = check_session(
        "STORY-1",
        source="# Story\n",
        source_kind="text",
        output=output,
    )

    assert result["decision"] == "NO_UPDATE"
