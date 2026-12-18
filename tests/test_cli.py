import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.integration
def test_module_entry_is_runnable():
    """NFR-003: python -m docsync exits through the CLI entry point."""
    repository_root = Path(__file__).resolve().parents[1]
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(repository_root / "src")

    result = subprocess.run(
        [sys.executable, "-m", "docsync"],
        cwd=repository_root,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
