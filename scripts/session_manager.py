#!/usr/bin/env python3
"""Manage per-story session fingerprints for duplicate-work prevention.

  python scripts/session_manager.py check <STORY> --source <SOURCE> --output <PATH>
  python scripts/session_manager.py register <STORY> --source <SOURCE> --output <PATH>
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path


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


def load_session(story: str) -> dict | None:
    path = session_path(story)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid session JSON at {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise TypeError(f"Invalid session JSON at {path}: expected an object")
    return data


def save_session(story: str, data: dict) -> None:
    path = session_path(story)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def check_session(
    story: str,
    *,
    source: str,
    source_kind: str = "file",
    output: Path,
) -> dict:
    if source_kind == "identifier":
        return {
            "decision": "NEW_UPDATE",
            "reason": "remote source must be fetched for current content",
        }

    current = {
        "source_fingerprint": fingerprint_source(source, source_kind),
    }

    if not output.exists():
        return {
            "decision": "NEW_UPDATE",
            "reason": "output file does not exist",
        }

    session = load_session(story)
    if session is None:
        return {
            "decision": "NO_UPDATE",
            "reason": "output exists without session state",
        }

    missing_fingerprints = [field for field in current if field not in session]
    if missing_fingerprints:
        return {
            "decision": "NO_UPDATE",
            "reason": "output exists without matching session fingerprint",
        }

    changed = [
        field for field, fingerprint in current.items()
        if session[field] != fingerprint
    ]
    if changed:
        return {
            "decision": "NEW_UPDATE",
            "reason": "source content changed",
        }
    return {
        "decision": "NO_UPDATE",
        "reason": "source content is unchanged",
    }


def register_session(
    story: str,
    *,
    source: str,
    source_kind: str,
    output: Path,
) -> dict:
    if not output.is_file():
        raise ValueError(f"Output file not found: {output}")

    existing = load_session(story)
    data = existing or {
        "story": story,
        "created": now(),
    }
    data["updated"] = now()
    data["source"] = source
    data["source_fingerprint"] = fingerprint_source(source, source_kind)
    data["output"] = str(output)
    data["output_fingerprint"] = fingerprint_file(output)
    save_session(story, data)
    return {
        "decision": "REGISTERED",
        "session": str(session_path(story)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)

    check_parser = subcommands.add_parser("check")
    check_parser.add_argument("story")
    check_parser.add_argument("--source", required=True)
    check_parser.add_argument(
        "--source-kind",
        choices=["file", "identifier", "text"],
        default="file",
    )
    check_parser.add_argument("--output", type=Path, required=True)

    register_parser = subcommands.add_parser("register")
    register_parser.add_argument("story")
    register_parser.add_argument("--source", required=True)
    register_parser.add_argument(
        "--source-kind",
        choices=["file", "identifier", "text"],
        default="file",
    )
    register_parser.add_argument("--output", type=Path, required=True)

    args = parser.parse_args()
    try:
        if args.command == "check":
            result = check_session(
                args.story,
                source=args.source,
                source_kind=args.source_kind,
                output=args.output,
            )
        else:
            result = register_session(
                args.story,
                source=args.source,
                source_kind=args.source_kind,
                output=args.output,
            )
    except (OSError, TypeError, ValueError) as exc:
        sys.exit(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
