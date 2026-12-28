"""Tests for per-story duplicate-work prevention."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.session_manager import (
    check_session,
    event_path,
    record_event,
    register_session,
    replay_session,
    restore_session,
    snapshot_session,
    state_path,
)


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


@pytest.mark.req("NFR-003")
def test_record_and_replay_preserves_integrity_and_redacts_secrets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Session events are chained, replayable, and free of secret values."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))

    record_event(
        "STORY-1",
        event_type="prompt_received",
        actor="human",
        phase="requirements",
        payload={
            "prompt": "password=secret123",
            "token": "ghp_" + ("A" * 36),
        },
    )

    replay = replay_session("STORY-1")
    replay_text = json.dumps(replay)

    assert replay["decision"] == "REPLAY"
    assert replay["event_count"] == 1
    assert replay["events"][0]["payload"]["prompt"] == "password[REDACTED]"
    assert "secret123" not in replay_text
    assert "ghp_" not in replay_text


@pytest.mark.req("NFR-003")
def test_snapshot_and_restore_reconstruct_resumable_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A snapshot and checkpoint provide safe restore context."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    story_directory = tmp_path / "STORY-1"
    story_directory.mkdir()
    (story_directory / "checkpoint.json").write_text(
        json.dumps({
            "story": "STORY-1",
            "phases": {
                "requirements": {"status": "in_progress"},
            },
            "tasks": {},
        }),
        encoding="utf-8",
    )

    snapshot_session(
        "STORY-1",
        {
            "current_phase": "requirements",
            "phase_status": "in_progress",
            "current_task": "T-001",
            "resume": {"next_action": "Continue requirements"},
        },
    )

    restored = restore_session("STORY-1")

    assert restored["decision"] == "RESTORE"
    assert restored["snapshot"]["current_phase"] == "requirements"
    assert restored["snapshot"]["current_task"] == "T-001"
    assert restored["checkpoint"]["phases"]["requirements"]["status"] == "in_progress"
    assert restored["resume"]["next_action"] == "Continue requirements"


@pytest.mark.req("NFR-003")
def test_restore_reconstructs_snapshot_from_event_log(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A missing session-state file is recovered from the latest snapshot event."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    snapshot_session(
        "STORY-1",
        {
            "current_phase": "architecture",
            "phase_status": "awaiting_approval",
            "resume": {"next_action": "Wait for architecture approval"},
        },
    )
    state_path("STORY-1").unlink()

    restored = restore_session("STORY-1")

    assert restored["snapshot"]["current_phase"] == "architecture"
    assert "reconstructed from latest snapshot event" in restored["warnings"][0]


@pytest.mark.req("NFR-003")
def test_tampered_event_log_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Replay rejects an event whose hash chain has been altered."""
    monkeypatch.setenv("SDLC_DOCS_ROOT", str(tmp_path))
    record_event(
        "STORY-1",
        event_type="agent_result",
        actor="requirements-analyst",
        payload={"status": "DONE"},
    )
    path = event_path("STORY-1")
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            '"actor": "requirements-analyst"',
            '"actor": "tampered"',
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Event hash mismatch"):
        replay_session("STORY-1")


@pytest.mark.req("NFR-003")
def test_cli_records_snapshots_replays_and_restores_session(
    tmp_path: Path,
) -> None:
    """The session manager CLI produces a complete resumable context."""
    story_directory = tmp_path / "STORY-1"
    story_directory.mkdir()
    (story_directory / "checkpoint.json").write_text(
        json.dumps({
            "story": "STORY-1",
            "phases": {"requirements": {"status": "in_progress"}},
            "tasks": {},
        }),
        encoding="utf-8",
    )
    environment = os.environ.copy()
    environment["SDLC_DOCS_ROOT"] = str(tmp_path)

    def run(*arguments: str) -> dict[str, object]:
        completed = subprocess.run(
            [sys.executable, "scripts/session_manager.py", *arguments],
            check=True,
            capture_output=True,
            text=True,
            env=environment,
        )
        parsed = json.loads(completed.stdout)
        assert isinstance(parsed, dict)
        return parsed

    recorded = run(
        "record",
        "STORY-1",
        "--event-type",
        "prompt_received",
        "--actor",
        "human",
        "--payload-json",
        json.dumps({"prompt": "password=secret123"}),
        "--phase",
        "requirements",
    )
    snapshotted = run(
        "snapshot",
        "STORY-1",
        "--state-json",
        json.dumps({
            "current_phase": "requirements",
            "phase_status": "in_progress",
            "current_task": "T-001",
            "pending_human": "Approve",
            "last_completed_step": "requirements drafted",
            "resume": {"next_action": "Wait for approval"},
        }),
    )
    replayed = run("replay", "STORY-1")
    restored = run("restore", "STORY-1")

    assert recorded["decision"] == "RECORDED"
    assert snapshotted["decision"] == "SNAPSHOT"
    assert replayed["event_count"] == 2
    assert restored["decision"] == "RESTORE"
    assert restored["event_count"] == 2
    assert restored["snapshot"]["current_task"] == "T-001"
    assert "secret123" not in json.dumps(restored)
