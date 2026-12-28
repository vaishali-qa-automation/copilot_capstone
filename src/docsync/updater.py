"""Validated, atomic README section replacement."""

import os
import tempfile
from pathlib import Path

from .secrets import ensure_safe_text

_START_MARKER = b"<!-- docsync:start -->"
_END_MARKER = b"<!-- docsync:end -->"


class ReadmeUpdateError(Exception):
    """Base error for README update failures."""


class ReadmeUnavailableError(ReadmeUpdateError):
    """Raised when README bytes cannot be read or replaced."""


class ReadmeNotFoundError(ReadmeUnavailableError):
    """Raised when README.md does not exist."""


class InvalidMarkersError(ReadmeUpdateError):
    """Raised when the README marker pair is invalid."""


def _read_readme(readme_path: Path) -> bytes:
    try:
        return readme_path.read_bytes()
    except FileNotFoundError:
        raise ReadmeNotFoundError("README.md not found") from None
    except OSError:
        raise ReadmeUnavailableError("README.md unavailable") from None


def _build_replacement(readme_bytes: bytes, rendered_index: str) -> bytes:
    start_count = readme_bytes.count(_START_MARKER)
    end_count = readme_bytes.count(_END_MARKER)
    start_index = readme_bytes.find(_START_MARKER)
    end_index = readme_bytes.find(_END_MARKER)

    if (
        start_count != 1
        or end_count != 1
        or start_index < 0
        or end_index < 0
        or start_index >= end_index
    ):
        raise InvalidMarkersError("invalid README markers")

    replacement = b"\n" + rendered_index.encode("utf-8") + b"\n"
    marker_end = start_index + len(_START_MARKER)
    return readme_bytes[:marker_end] + replacement + readme_bytes[end_index:]


def _atomic_replace(readme_path: Path, replacement: bytes) -> None:
    descriptor = -1
    temporary_path: Path | None = None

    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{readme_path.name}.",
            dir=readme_path.parent,
        )
        temporary_path = Path(temporary_name)

        with os.fdopen(descriptor, "wb") as temporary_file:
            descriptor = -1
            temporary_file.write(replacement)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, readme_path)
        temporary_path = None
    except OSError:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass
        raise ReadmeUnavailableError("README.md unavailable") from None
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


def update_readme(readme_path: Path, rendered_index: str) -> None:
    """Validate markers and atomically replace the README section."""
    readme_bytes = _read_readme(readme_path)
    replacement = _build_replacement(readme_bytes, rendered_index)
    ensure_safe_text(replacement.decode("utf-8", errors="surrogateescape"))
    _atomic_replace(readme_path, replacement)
