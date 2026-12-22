"""What pip installs is built from src, and only from src."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


@pytest.mark.skipif(shutil.which("git") is None or not (ROOT / ".git").exists(), reason="not a git checkout")
def test_no_build_output_is_tracked():
    """setuptools keeps a file it finds in build/lib when that copy is not older than src, so a tracked build folder can
    be installed in place of the code beside it."""
    assert git("ls-files", "--", "build", "dist").stdout.split() == []
    assert git("check-ignore", "-q", "build/lib/humour_engine/concept.py").returncode == 0, "a local build stays out of git"
