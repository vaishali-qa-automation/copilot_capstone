"""Tests for source extraction without creating story.md."""

import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import fetch_jira_story


@pytest.mark.req("NFR-003")
def test_extract_story_prints_text_without_creating_story_file(
    tmp_path: Path,
) -> None:
    """A Markdown source is printed to stdout and no story.md is created."""
    source = tmp_path / "source.md"
    source.write_text("# Story\n\nCurrent requirement.\n", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "scripts/extract_story.py", str(source)],
        cwd=Path(__file__).resolve().parents[1],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert result.stdout == "# Story\n\nCurrent requirement.\n"
    assert not (tmp_path / "story.md").exists()


@pytest.mark.req("NFR-003")
def test_fetch_jira_story_prints_text_without_creating_story_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A Jira fallback prints current story text and creates no source file."""
    issue = {
        "fields": {
            "summary": "Current requirement",
            "issuetype": {"name": "Story"},
            "status": {"name": "In Progress"},
            "priority": {"name": "High"},
            "labels": [],
            "components": [],
            "description": "The current story text.",
        }
    }
    monkeypatch.setenv("JIRA_URL", "https://jira.example.test")
    monkeypatch.setenv("JIRA_PAT", "test-token")
    monkeypatch.setattr(
        "scripts.fetch_jira_story.urllib.request.urlopen",
        lambda *args, **kwargs: io.StringIO(json.dumps(issue)),
    )
    monkeypatch.setattr(sys, "argv", ["fetch_jira_story.py", "STORY-1"])
    monkeypatch.chdir(tmp_path)

    fetch_jira_story.main()

    output = capsys.readouterr().out
    assert "# STORY-1: Current requirement" in output
    assert "The current story text." in output
    assert not (tmp_path / "docs" / "stories" / "STORY-1" / "input" / "story.md").exists()
