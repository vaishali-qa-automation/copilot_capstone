import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from docsync.cli import main
from docsync.headings import SourceUnavailableError
from docsync.secrets import SecretDetectedError


@pytest.mark.integration
def test_module_entry_is_runnable(tmp_path):
    """NFR-003: python -m docsync exits through the CLI entry point."""
    repository_root = Path(__file__).resolve().parents[1]
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(repository_root / "src")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    (tmp_path / "README.md").write_bytes(
        b"<!-- docsync:start -->\nold\n<!-- docsync:end -->\n"
    )

    result = subprocess.run(
        [sys.executable, "-m", "docsync"],
        cwd=tmp_path,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0


@pytest.mark.req("FR-001")
def test_successful_pipeline_returns_zero(tmp_path, monkeypatch):
    """The CLI composes discovery, labels, rendering, and README update."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_bytes(
        b"before\n<!-- docsync:start -->\nold\n<!-- docsync:end -->\nafter\n"
    )
    monkeypatch.chdir(tmp_path)

    assert main() == 0
    assert readme.read_bytes() == (
        b"before\n<!-- docsync:start -->\n- [Guide](docs/guide.md)\n"
        b"<!-- docsync:end -->\nafter\n"
    )


@pytest.mark.req("FR-003")
def test_successful_pipeline_prints_exact_generated_index(
    tmp_path, monkeypatch, capsys
):
    """Successful generation prints the exact generated Markdown index."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    (tmp_path / "README.md").write_bytes(
        b"<!-- docsync:start -->\nold\n<!-- docsync:end -->\n"
    )
    monkeypatch.chdir(tmp_path)

    assert main() == 0
    captured = capsys.readouterr()
    assert captured.out == "- [Guide](docs/guide.md)\n"
    assert captured.err == ""


@pytest.mark.req("FR-001")
def test_empty_data_reports_exact_not_found_and_preserves_readme(
    tmp_path, monkeypatch, capsys
):
    """Empty discovery reports the fixed Not Found text without writing."""
    readme = tmp_path / "README.md"
    original = b"<!-- docsync:start -->\nold\n<!-- docsync:end -->\n"
    readme.write_bytes(original)
    monkeypatch.chdir(tmp_path)

    assert main() == 0
    captured = capsys.readouterr()
    assert captured.out == (
        "Not Found: no Markdown files found in docs/\n"
    )
    assert captured.err == ""
    assert readme.read_bytes() == original


@pytest.mark.req("FR-002")
def test_source_unavailable_reports_fixed_error_and_preserves_readme(
    tmp_path, monkeypatch, capsys
):
    """A typed source failure reports the fixed text without writing."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    readme = tmp_path / "README.md"
    original = b"<!-- docsync:start -->\nold\n<!-- docsync:end -->\n"
    readme.write_bytes(original)
    monkeypatch.chdir(tmp_path)

    def unavailable(_source_path):
        raise SourceUnavailableError("source file unavailable")

    monkeypatch.setattr("docsync.cli.extract_label", unavailable)

    assert main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Error: source file unavailable\n"
    assert readme.read_bytes() == original


@pytest.mark.req("FR-004")
def test_missing_readme_reports_fixed_error_and_preserves_filesystem(
    tmp_path, monkeypatch, capsys
):
    """Missing README reports fixed text and does not create a file."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Error: README.md not found\n"
    assert not (tmp_path / "README.md").exists()


@pytest.mark.req("FR-005")
def test_invalid_markers_report_exact_error_and_preserve_readme(
    tmp_path, monkeypatch, capsys
):
    """Invalid markers report a fixed error and preserve README bytes."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    readme = tmp_path / "README.md"
    original = b"<!-- docsync:start -->\nold\n"
    readme.write_bytes(original)
    monkeypatch.chdir(tmp_path)

    assert main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Error: README.md must contain exactly one start marker and one end "
        "marker in the correct order\n"
    )
    assert readme.read_bytes() == original


@pytest.mark.req("FR-005")
def test_readme_unavailable_reports_fixed_error_and_preserves_readme(
    tmp_path, monkeypatch, capsys
):
    """README read/write failures report fixed stderr without modifying it."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    readme = tmp_path / "README.md"
    original = b"<!-- docsync:start -->\nold\n<!-- docsync:end -->\n"
    readme.write_bytes(original)
    monkeypatch.chdir(tmp_path)

    def unavailable(_readme_path, _rendered_index):
        from docsync.updater import ReadmeUnavailableError

        raise ReadmeUnavailableError("README.md unavailable")

    monkeypatch.setattr("docsync.cli.update_readme", unavailable)

    assert main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Error: README.md unavailable\n"
    assert readme.read_bytes() == original


@pytest.mark.req("NFR-001")
def test_secret_failure_reports_fixed_error_and_preserves_readme(
    tmp_path, monkeypatch, capsys
):
    """Secret rejection emits only fixed stderr and leaves README unchanged."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    readme = tmp_path / "README.md"
    original = b"<!-- docsync:start -->\nold\n<!-- docsync:end -->\n"
    readme.write_bytes(original)
    monkeypatch.chdir(tmp_path)

    def reject_secret(_source_path):
        raise SecretDetectedError("secret-like value detected")

    monkeypatch.setattr("docsync.cli.extract_label", reject_secret)

    assert main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "Error: secret-like value detected\n"
    assert readme.read_bytes() == original


@pytest.mark.req("NFR-001")
def test_local_pipeline_does_not_attempt_network_access(
    tmp_path, monkeypatch
):
    """The local-only pipeline completes without opening a network connection."""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_bytes(
        b"<!-- docsync:start -->\nold\n<!-- docsync:end -->\n"
    )
    monkeypatch.chdir(tmp_path)

    def unexpected_network_call(*args, **kwargs):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket, "create_connection", unexpected_network_call)

    assert main() == 0
