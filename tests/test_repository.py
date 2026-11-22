"""Tests for listing a repository's files."""

import subprocess
from pathlib import Path
from typing import Any

import pytest

from cairn.repository import RepositoryError, list_files


def test_cairn_needs_git_on_the_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """When git cannot be run, listing files fails with an error that says git is missing.

    Internal: files are listed with git (decision 1 of [[changes/slice-1]]); how its absence is reported is decided by
    no requirement.
    """

    def git_is_missing(*arguments: Any, **options: Any) -> None:
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "run", git_is_missing)

    with pytest.raises(RepositoryError, match="git is not installed or not on the PATH"):
        list_files(tmp_path)
