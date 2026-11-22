"""The `cairn` command line.

Commands:
    cairn check             Check every link in the repository and report problems.
    cairn show <id>         Describe one node and its links.
    cairn diff <revision>   List what changed in intent since a git revision.
    cairn lsp               Run the language server over stdin and stdout.

Implements [[REQ-LNK-004]] (the `check` command), [[REQ-QRY-020]] (the `diff` command), the `cairn show` command of
[[plan#slice-1]] and the `cairn lsp` command of [[plan#slice-1b]].
Design: [[design/graph#commands]]
"""

from __future__ import annotations

import argparse
import difflib
import sys
from pathlib import Path

from cairn.config import ConfigError, find_root, load_config
from cairn.diff import compare, format_diff, graph_at_revision
from cairn.graph import Graph, build_graph
from cairn.lsp import serve
from cairn.model import Severity
from cairn.repository import RepositoryError, list_files, read_files
from cairn.show import describe

EXIT_OK = 0
EXIT_PROBLEMS = 1
EXIT_CANNOT_RUN = 2


def main(arguments: list[str] | None = None) -> int:
    """Run the `cairn` command line and return its exit code.

    Exit codes: 0 when there is nothing to report as an error, 1 when `check` finds errors or `show` is given an
    unknown ID, 2 when cairn cannot run (no config, not a git repository).
    """
    parser = _build_parser()
    options = parser.parse_args(arguments)

    if options.command == "lsp":
        # The editor starts the server from the workspace; it reads the config itself once the editor says which.
        serve()
        return EXIT_OK

    start = Path(options.root) if options.root else Path.cwd()
    try:
        graph = _load_graph(start)
        if options.command == "diff":
            before = graph_at_revision(find_root(start.resolve()), options.revision)
    except (ConfigError, RepositoryError) as error:
        print(f"cairn: {error}", file=sys.stderr)
        return EXIT_CANNOT_RUN

    if options.command == "check":
        return _check(graph)
    if options.command == "diff":
        print(format_diff(compare(before, graph), options.revision))
        return EXIT_OK
    return _show(graph, options.id)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cairn", description="Links requirements, docs, code and tests.")
    parser.add_argument("--root", help="a folder in the repository (default: the current folder)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check every link and report problems")
    show = commands.add_parser("show", help="describe one node and its links")
    show.add_argument("id", help="the node's ID, as a link would write it")
    diff = commands.add_parser("diff", help="list what changed in intent since a git revision")
    diff.add_argument("revision", help="a branch, tag or commit, such as main or HEAD~3")
    commands.add_parser("lsp", help="run the language server over stdin and stdout")
    return parser


def _load_graph(start: Path) -> Graph:
    root = find_root(start.resolve())
    config = load_config(root)
    return build_graph(config, read_files(config, list_files(root)))


def _check(graph: Graph) -> int:
    findings = sorted(graph.findings, key=lambda finding: (str(finding.location), finding.message))
    for finding in findings:
        print(finding)

    error_count = sum(1 for finding in findings if finding.severity is Severity.ERROR)
    warning_count = len(findings) - error_count
    print(
        f"{len(graph.nodes)} nodes, {len(graph.links)} tracked links, {len(graph.references)} references; "
        f"{error_count} errors, {warning_count} warnings"
    )
    if error_count:
        return EXIT_PROBLEMS
    return EXIT_OK


def _show(graph: Graph, node_id: str) -> int:
    if node_id in graph.nodes:
        print(describe(graph, node_id))
        return EXIT_OK

    message = f"cairn: no node with ID {node_id!r}"
    suggestions = difflib.get_close_matches(node_id, list(graph.nodes), n=3)
    if suggestions:
        message += "; did you mean " + ", ".join(repr(suggestion) for suggestion in suggestions) + "?"
    print(message, file=sys.stderr)
    return EXIT_PROBLEMS


if __name__ == "__main__":
    sys.exit(main())
