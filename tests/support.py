"""Helpers shared by the tests: a config that needs no files on disk, and a graph built from file contents."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from cairn.adapters.python import read_python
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

    Nothing is committed.
    """
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    write_files(root, files)


def write_files(root: Path, files: dict[str, str]) -> None:
    """Write files under `root`, keyed by repository-relative path, making folders as needed."""
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")


def commit_all(root: Path, message: str) -> None:
    """Commit every file in the repository at `root`, with a fixed author so no git identity is needed."""
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    identity = ["-c", "user.name=cairn tests", "-c", "user.email=tests@example.invalid"]
    subprocess.run(["git", *identity, "commit", "-q", "-m", message], cwd=root, check=True)
