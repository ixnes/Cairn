"""Helpers shared by the tests: a config that needs no files on disk, and a graph built from file contents."""

from __future__ import annotations

import re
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
