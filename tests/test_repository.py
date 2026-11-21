"""Tests for listing a repository's files."""

import subprocess
from pathlib import Path
from typing import Any

import pytest

from cairn.repository import RepositoryError, list_files


def test_cairn_needs_git_on_the_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Files are listed with git (decision 1 of [[changes/slice-1]]), so a missing git is reported plainly."""

    def git_is_missing(*arguments: Any, **options: Any) -> None:
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "run", git_is_missing)

    with pytest.raises(RepositoryError, match="git is not installed or not on the PATH"):
        list_files(tmp_path)
