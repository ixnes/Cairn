"""Helpers shared by the tests.

For tests of one part: a config that needs no files on disk, and a graph built from file contents. For requirement
tests: a git repository on disk, and the `cairn` command run in it.
"""

from __future__ import annotations

import contextlib
import io
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from cairn.adapters.python import read_python
from cairn.cli import main
from cairn.config import Config, Source, SourceMode
from cairn.graph import Graph, build_graph
from cairn.markdown import read_markdown
from cairn.model import ParsedFile


def spec_config() -> Config:
    """A config with the docs root `docs` and one editable source, `docs/spec`, of `REQ-<AREA>-<NNN>` requirements."""
    spec = Source(
        id="spec",
        path="docs/spec",
        mode=SourceMode.EDITABLE,
        id_pattern=re.compile(r"REQ-[A-Z]+-\d{3}"),
    )
    return Config(root=Path("."), docs_root="docs", sources=(spec,))


def graph_of(files: dict[str, str], config: Config | None = None) -> Graph:
    """Build a graph from file contents keyed by repository-relative path."""
    config = config or spec_config()
    parsed: list[ParsedFile] = []
    for path, text in files.items():
        if path.endswith(".md"):
            parsed.append(read_markdown(path, text, config))
        else:
            parsed.append(read_python(path, text))
    return build_graph(config, parsed)


def messages(graph: Graph) -> list[str]:
    """Return every finding of a graph as text."""
    return [str(finding) for finding in graph.findings]


# A `cairn.toml` for repositories made on disk: docs in `docs`, requirements in `docs/spec`.
CONFIG = """\
docs_root = "docs"

[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def make_repository(root: Path, files: dict[str, str]) -> None:
    """Make a git repository at `root` holding the given files, keyed by repository-relative path.

    The folder is made if it is not there. Nothing is committed.
    """
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    write_files(root, files)


def set_git_identity(root: Path) -> None:
    """Tell git who works in the repository at `root`: cairn records that identity with each review and clearance."""
    for key, value in (("user.name", "Reviewer"), ("user.email", "reviewer@example.invalid")):
        subprocess.run(["git", "config", key, value], cwd=root, check=True)


def write_files(root: Path, files: dict[str, str]) -> None:
    """Write files under `root`, keyed by repository-relative path, making folders as needed."""
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")


def read_file(root: Path, path: str) -> str:
    """Return the text of a file under `root`, such as the `cairn.lock` cairn wrote."""
    return (root / path).read_text(encoding="utf-8")


def delete_file(root: Path, path: str) -> None:
    """Delete a file under `root`, given by its repository-relative path."""
    (root / path).unlink()


@dataclass(frozen=True)
class Result:
    """What one run of the `cairn` command showed.

    Attributes:
        exit_code: The code the command exited with.
        output: What it printed to standard output.
        error: What it printed to standard error.
    """

    exit_code: int
    output: str
    error: str


def cairn(folder: Path, *arguments: str) -> Result:
    """Run `cairn` with the arguments as typed on the command line, in `folder`, and return what it showed.

    `cairn(repository, "show", "REQ-A-001")` is `cairn show REQ-A-001` typed in the repository. It calls `main()` in
    this process, which is all the `cairn` executable does, and names the folder with `--root` instead of changing
    the working directory of the tests.

    When the arguments cannot be understood, `main()` stops by raising `SystemExit`, as the executable would exit;
    its code is returned as the exit code.
    """
    output, error = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
        try:
            exit_code = main(["--root", str(folder), *arguments])
        except SystemExit as stopped:
            exit_code = stopped.code if isinstance(stopped.code, int) else 1
    return Result(exit_code, output.getvalue(), error.getvalue())


def commit_all(root: Path, message: str) -> None:
    """Commit every file in the repository at `root`, with a fixed author so no git identity is needed."""
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    identity = ["-c", "user.name=cairn tests", "-c", "user.email=tests@example.invalid"]
    subprocess.run(["git", *identity, "commit", "-q", "-m", message], cwd=root, check=True)
