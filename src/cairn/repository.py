"""Finding a repository's files and reading each one with the right reader.

Files are listed with git, so cairn reads exactly the files git would track and skips what `.gitignore` excludes.

Serves the principle [[approach#portable]]: listing files through git, not a build system, is what lets cairn run in
any git repository.
Design: [[design/reading#listing]]
"""

from __future__ import annotations

import subprocess
from collections.abc import Mapping
from pathlib import Path

from cairn.adapters import python
from cairn.config import Config
from cairn.markdown import read_markdown
from cairn.model import Finding, Location, ParsedFile, Severity


class RepositoryError(Exception):
    """The repository's files cannot be listed."""


def list_files(root: Path) -> list[str]:
    """Return the files git tracks or would track in the repository, relative to the root, with `/` separators.

    Raises:
        RepositoryError: `root` is not in a git repository, or git cannot be run.
    """
    command = ["git", "ls-files", "--cached", "--others", "--exclude-standard"]
    try:
        completed = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", check=True)
    except FileNotFoundError as error:
        raise RepositoryError("git is not installed or not on the PATH") from error
    except subprocess.CalledProcessError as error:
        raise RepositoryError(f"cannot list files in {root}: {error.stderr.strip()}") from error
    paths = [line for line in completed.stdout.splitlines() if line]
    return sorted(path for path in paths if (root / path).is_file())


def read_files(config: Config, paths: list[str], open_files: Mapping[str, str] | None = None) -> list[ParsedFile]:
    """Read every Markdown and supported code file among `paths` and return what each reader found.

    Files of other types are skipped. A file that is not valid UTF-8 is reported as an error finding.

    Args:
        config: The repository's config.
        paths: Repository-relative paths, with `/` separators.
        open_files: Text to use instead of what is on disk, by path, such as files open in an editor with unsaved
            changes.
    """
    open_files = open_files or {}
    parsed = []
    for path in paths:
        reader_kind = _reader_kind(path)
        if reader_kind is None:
            continue
        try:
            text = open_files.get(path)
            if text is None:
                text = (config.root / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            unreadable = ParsedFile()
            unreadable.findings.append(Finding(Severity.ERROR, "file is not valid UTF-8", Location(path, 1)))
            parsed.append(unreadable)
            continue

        if reader_kind == "markdown":
            parsed.append(read_markdown(path, text, config))
        else:
            parsed.append(python.read_python(path, text))
    return parsed


def _reader_kind(path: str) -> str | None:
    if path.endswith(".md"):
        return "markdown"
    if path.endswith(python.EXTENSIONS):
        return "python"
    return None
