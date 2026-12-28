#!/usr/bin/env python3
"""Manage per-story session fingerprints and resumable session evidence.

  python scripts/session_manager.py check <STORY> --source <SOURCE> --output <PATH>
  python scripts/session_manager.py register <STORY> --source <SOURCE> --output <PATH>
  python scripts/session_manager.py record <STORY> --event-type <TYPE> --actor <ACTOR> --payload-json <JSON>
  python scripts/session_manager.py snapshot <STORY> --state-json <JSON>
  python scripts/session_manager.py replay <STORY>
  python scripts/session_manager.py restore <STORY>
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import uuid
from pathlib import Path

SECRET_ASSIGNMENT = re.compile(
    r"(?i)((?:[a-z0-9]+[_-])*(?:api[_-]?key|secret|token|password|credential|private[_-]?key|key))"
    r"\s*[:=]\s*(['\"]?)([^'\"\s,;}]+)"
)
SECRET_PATTERNS = (
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{50,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)
REDACTED = "[REDACTED]"


def root() -> Path:
    return Path(os.environ.get("SDLC_DOCS_ROOT", "docs/stories"))


def now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def validate_story(story: str) -> None:
    if (
        not story
        or story in {".", ".."}
        or "/" in story
        or "\\" in story
        or "\0" in story
    ):
        raise ValueError(f"Invalid story ID: {story!r}")


def session_path(story: str) -> Path:
    validate_story(story)
    return root() / story / "session.json"


def event_path(story: str) -> Path:
    validate_story(story)
    return root() / story / "session-events.jsonl"


def state_path(story: str) -> Path:
    validate_story(story)
    return root() / story / "session-state.json"


def checkpoint_path(story: str) -> Path:
    validate_story(story)
    return root() / story / "checkpoint.json"


def fingerprint_file(path: Path) -> str:
    if not path.is_file():
        raise ValueError(f"File not found: {path}")
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fingerprint_source(source: str, source_kind: str) -> str:
    if source_kind == "file":
        return fingerprint_file(Path(source))
    if source_kind in {"identifier", "text"}:
        return hashlib.sha256(source.encode("utf-8")).hexdigest()
    raise ValueError(f"Invalid source kind: {source_kind}")


def _redact_text(text: str) -> str:
    def redact_assignment(match: re.Match[str]) -> str:
        return f"{match.group(1)}{match.group(2)}{REDACTED}"

    redacted = SECRET_ASSIGNMENT.sub(redact_assignment, text)
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub(REDACTED, redacted)
    return redacted


def redact_sensitive(value: object) -> object:
    """Return a recursively redacted copy of a JSON-compatible value."""
    if isinstance(value, dict):
        return {str(key): redact_sensitive(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    if isinstance(value, str):
        return _redact_text(value)
    return value


def parse_json_object(value: str, label: str) -> dict[str, object]:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid {label} JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise TypeError(f"Invalid {label} JSON: expected an object")
    return parsed


def load_json_object(path: Path, label: str) -> dict[str, object]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid {label} JSON at {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise TypeError(f"Invalid {label} JSON at {path}: expected an object")
    return data


def load_session(story: str) -> dict[str, object] | None:
    path = session_path(story)
    if not path.exists():
        return None
    return load_json_object(path, "session")


def save_session(story: str, data: dict[str, object]) -> None:
    path = session_path(story)
    path.parent.mkdir(parents=True, exist_ok=True)
    safe_data = redact_sensitive(data)
    if not isinstance(safe_data, dict):
        raise TypeError("Session data must be an object")
    path.write_text(json.dumps(safe_data, indent=2) + "\n", encoding="utf-8")


def ensure_session(story: str, session_id: str | None = None) -> dict[str, object]:
    existing = load_session(story)
    data = existing or {"story": story, "created": now()}
    current_id = data.get("session_id")
    if session_id is not None and current_id not in {None, session_id}:
        raise ValueError("Session ID does not match existing session state")
    if current_id is None:
        data["session_id"] = session_id or str(uuid.uuid4())
    data["updated"] = now()
    save_session(story, data)
    return data


def _event_hash(event: dict[str, object]) -> str:
    canonical = json.dumps(
        {key: value for key, value in event.items() if key != "hash"},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_events(story: str) -> list[dict[str, object]]:
    path = event_path(story)
    if not path.exists():
        return []

    events: list[dict[str, object]] = []
    previous_hash = ""
    with path.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid event JSON at line {line_number}: {exc}") from exc
            if not isinstance(event, dict):
                raise TypeError(f"Invalid event JSON at line {line_number}: expected an object")
            required = {"sequence", "timestamp", "story", "session_id", "event_type", "actor", "payload", "previous_hash", "hash"}
            missing = required - event.keys()
            if missing:
                raise ValueError(f"Event line {line_number} missing fields: {sorted(missing)}")
            if int(event["sequence"]) != line_number:
                raise ValueError(f"Event sequence mismatch at line {line_number}")
            if str(event["previous_hash"]) != previous_hash:
                raise ValueError(f"Event chain mismatch at line {line_number}")
            if str(event["hash"]) != _event_hash(event):
                raise ValueError(f"Event hash mismatch at line {line_number}")
            events.append(event)
            previous_hash = str(event["hash"])
    return events


def record_event(
    story: str,
    *,
    event_type: str,
    actor: str,
    payload: dict[str, object],
    phase: str | None = None,
    task: str | None = None,
    session_id: str | None = None,
) -> dict[str, object]:
    """Append one integrity-protected, redacted session event."""
    session = ensure_session(story, session_id)
    current_id = str(session["session_id"])
    events = load_events(story)
    previous_hash = str(events[-1]["hash"]) if events else ""
    event: dict[str, object] = {
        "sequence": len(events) + 1,
        "timestamp": now(),
        "story": story,
        "session_id": current_id,
        "event_type": event_type,
        "actor": actor,
        "phase": phase,
        "task": task,
        "payload": redact_sensitive(payload),
        "previous_hash": previous_hash,
    }
    event["hash"] = _event_hash(event)

    path = event_path(story)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as output:
        output.write(json.dumps(event, sort_keys=True) + "\n")

    session["updated"] = now()
    session["last_event_id"] = event["sequence"]
    session["last_event_timestamp"] = event["timestamp"]
    save_session(story, session)
    return {"decision": "RECORDED", "event": event}


def replay_session(story: str) -> dict[str, object]:
    events = load_events(story)
    return {"decision": "REPLAY", "event_count": len(events), "events": events}


def snapshot_session(story: str, state: dict[str, object]) -> dict[str, object]:
    """Write a resumable snapshot and append a snapshot event."""
    session = ensure_session(story)
    safe_state = redact_sensitive(state)
    if not isinstance(safe_state, dict):
        raise TypeError("Session state must be an object")
    safe_state["story"] = story
    safe_state["session_id"] = str(session["session_id"])
    safe_state["updated"] = now()

    path = state_path(story)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(safe_state, indent=2) + "\n", encoding="utf-8")
    record_event(
        story,
        event_type="session_snapshot",
        actor="session-manager",
        payload={"state": safe_state},
    )
    return {"decision": "SNAPSHOT", "state": str(path)}


def restore_session(story: str) -> dict[str, object]:
    """Return safe restore context without executing irreversible actions."""
    session = load_session(story)
    if session is None:
        raise ValueError(f"No session state for {story}")
    events = load_events(story)
    warnings: list[str] = []

    state_path_for_story = state_path(story)
    if state_path_for_story.exists():
        state = load_json_object(state_path_for_story, "session state")
    else:
        snapshots = [
            event for event in events
            if event.get("event_type") == "session_snapshot"
        ]
        if not snapshots:
            raise ValueError(f"No session snapshot for {story}")
        payload = snapshots[-1].get("payload")
        if not isinstance(payload, dict) or not isinstance(payload.get("state"), dict):
            raise ValueError("Latest session snapshot event is invalid")
        state = payload["state"]
        warnings.append("session-state.json missing; reconstructed from latest snapshot event")

    checkpoint: dict[str, object] = {}
    checkpoint_file = checkpoint_path(story)
    if checkpoint_file.exists():
        checkpoint = load_json_object(checkpoint_file, "checkpoint")
    else:
        warnings.append("checkpoint.json missing; restore from session state only")

    current_phase = state.get("current_phase")
    if checkpoint and isinstance(checkpoint.get("phases"), dict):
        phases = checkpoint["phases"]
        if isinstance(current_phase, str) and current_phase in phases:
            phase_state = phases[current_phase]
            if isinstance(phase_state, dict) and phase_state.get("status") != state.get("phase_status"):
                warnings.append("snapshot phase status differs from checkpoint")

    resume = state.get("resume")
    if not isinstance(resume, dict):
        resume = {"next_action": "Review restored context and continue from checkpoint"}

    return {
        "decision": "RESTORE",
        "story": story,
        "session_id": session.get("session_id"),
        "event_count": len(events),
        "snapshot": redact_sensitive(state),
        "checkpoint": redact_sensitive(checkpoint),
        "resume": redact_sensitive(resume),
        "warnings": warnings,
    }


def check_session(
    story: str,
    *,
    source: str,
    source_kind: str = "file",
    output: Path,
) -> dict[str, object]:
    if source_kind == "identifier":
        result: dict[str, object] = {
            "decision": "NEW_UPDATE",
            "reason": "remote source must be fetched for current content",
        }
    else:
        current = {"source_fingerprint": fingerprint_source(source, source_kind)}
        if not output.exists():
            result = {"decision": "NEW_UPDATE", "reason": "output file does not exist"}
        else:
            session = load_session(story)
            if session is None:
                result = {"decision": "NO_UPDATE", "reason": "output exists without session state"}
            else:
                missing = [field for field in current if field not in session]
                changed = [field for field, fingerprint in current.items()
                           if session.get(field) != fingerprint]
                if missing:
                    result = {"decision": "NO_UPDATE", "reason": "output exists without matching session fingerprint"}
                elif changed:
                    result = {"decision": "NEW_UPDATE", "reason": "source content changed"}
                else:
                    result = {"decision": "NO_UPDATE", "reason": "source content is unchanged"}

    record_event(
        story,
        event_type="session_check",
        actor="session-manager",
        payload={"decision": result["decision"], "reason": result["reason"]},
    )
    return result


def register_session(
    story: str,
    *,
    source: str,
    source_kind: str,
    output: Path,
) -> dict[str, object]:
    if not output.is_file():
        raise ValueError(f"Output file not found: {output}")

    data = ensure_session(story)
    data["source"] = redact_sensitive(source)
    data["source_fingerprint"] = fingerprint_source(source, source_kind)
    data["output"] = str(output)
    data["output_fingerprint"] = fingerprint_file(output)
    save_session(story, data)
    record_event(
        story,
        event_type="session_registered",
        actor="session-manager",
        payload={"output": str(output), "source_kind": source_kind},
    )
    return {"decision": "REGISTERED", "session": str(session_path(story))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)

    check_parser = subcommands.add_parser("check")
    check_parser.add_argument("story")
    check_parser.add_argument("--source", required=True)
    check_parser.add_argument("--source-kind", choices=["file", "identifier", "text"], default="file")
    check_parser.add_argument("--output", type=Path, required=True)

    register_parser = subcommands.add_parser("register")
    register_parser.add_argument("story")
    register_parser.add_argument("--source", required=True)
    register_parser.add_argument("--source-kind", choices=["file", "identifier", "text"], default="file")
    register_parser.add_argument("--output", type=Path, required=True)

    record_parser = subcommands.add_parser("record")
    record_parser.add_argument("story")
    record_parser.add_argument("--event-type", required=True)
    record_parser.add_argument("--actor", required=True)
    record_parser.add_argument("--payload-json", required=True)
    record_parser.add_argument("--phase")
    record_parser.add_argument("--task")
    record_parser.add_argument("--session-id")

    snapshot_parser = subcommands.add_parser("snapshot")
    snapshot_parser.add_argument("story")
    snapshot_parser.add_argument("--state-json", required=True)

    replay_parser = subcommands.add_parser("replay")
    replay_parser.add_argument("story")

    restore_parser = subcommands.add_parser("restore")
    restore_parser.add_argument("story")

    args = parser.parse_args()
    try:
        if args.command == "check":
            result = check_session(
                args.story,
                source=args.source,
                source_kind=args.source_kind,
                output=args.output,
            )
        elif args.command == "register":
            result = register_session(
                args.story,
                source=args.source,
                source_kind=args.source_kind,
                output=args.output,
            )
        elif args.command == "record":
            result = record_event(
                args.story,
                event_type=args.event_type,
                actor=args.actor,
                payload=parse_json_object(args.payload_json, "payload"),
                phase=args.phase,
                task=args.task,
                session_id=args.session_id,
            )
        elif args.command == "snapshot":
            result = snapshot_session(
                args.story,
                parse_json_object(args.state_json, "state"),
            )
        elif args.command == "replay":
            result = replay_session(args.story)
        else:
            result = restore_session(args.story)
    except (OSError, TypeError, ValueError) as exc:
        sys.exit(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
