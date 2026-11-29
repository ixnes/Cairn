"""The `cairn` command line.

Commands:
    cairn check             Check every link in the repository and report problems.
    cairn show <id>         Describe one node and its links.
    cairn diff <revision>   List what changed in intent since a git revision.
    cairn lsp               Run the language server over stdin and stdout.
    cairn status            List the links that wait for a clearance or a review.
    cairn explain <a> <b>   Say why the link between two nodes waits, and for what.
    cairn impact <id>       List the links a change to a node would make suspect or warned.
    cairn clear <a> <b>     Clear a suspect link or a link-set event, with a kind and a reason.
    cairn review            Show what is ready for review, grouped by cause, with each change.
    cairn accept <a> <b>    Accept a link that is ready for review (or a withdrawal, or all under `--cause`).
    cairn reject <a> <b>    Reject a link's clearance, with a note.

Implements the `cairn show` command of [[plan#slice-1]] and the `cairn lsp` command of [[plan#slice-1b]].
Design: [[design/graph#commands]]
"""

from __future__ import annotations

import argparse
import difflib
import os
import sys
from datetime import date
from pathlib import Path

from cairn.config import Config, ConfigError, find_root, load_config
from cairn.diff import compare, format_diff, graph_at_revision
from cairn.graph import Graph, build_graph
from cairn.lock import LockError, read_lock, write_lock
from cairn.lsp import serve
from cairn.model import Severity
from cairn.report import format_explain, format_impact, format_review, format_status
from cairn.repository import RepositoryError, list_files, read_files
from cairn.show import describe
from cairn.tracking import (
    CLEARANCE_KINDS,
    ItemKind,
    ItemState,
    ReviewItem,
    TrackingError,
    accept,
    assess,
    clear,
    find_item,
    find_withdrawal,
    git_identity,
    items_to_clear,
    reject,
)

# The environment variable a coding agent sets so its clearances say it did them ([[REQ-CLR-008]]).
ACTOR_VARIABLE = "CAIRN_ACTOR"

TRACKING_COMMANDS = ("status", "explain", "impact", "clear", "review", "accept", "reject")

EXIT_OK = 0
EXIT_PROBLEMS = 1
EXIT_CANNOT_RUN = 2


def main(arguments: list[str] | None = None) -> int:
    """Run the `cairn` command line and return its exit code.

    Exit codes: 0 when there is nothing to report as an error, 1 when `check` finds errors or `show` is given an
    unknown ID, 2 when cairn cannot run (no config, git missing, not a git repository, an unknown revision), with
    the reason on standard error ([[REQ-CMD-001]]).

    The `diff` command is run here: it compares the graph at the revision with the current one ([[REQ-QRY-020]],
    [[REQ-QRY-021]]).
    """
    parser = _build_parser()
    options = parser.parse_args(arguments)

    if options.command == "lsp":
        # The editor starts the server from the workspace; it reads the config itself once the editor says which.
        serve()
        return EXIT_OK

    start = Path(options.root) if options.root else Path.cwd()
    try:
        config, graph = _load(start)
        if options.command == "diff":
            before = graph_at_revision(config.root, options.revision)
    except (ConfigError, RepositoryError) as error:
        print(f"cairn: {error}", file=sys.stderr)
        return EXIT_CANNOT_RUN

    if options.command == "check":
        return _check(graph)
    if options.command == "diff":
        print(format_diff(compare(before, graph), options.revision))
        return EXIT_OK
    if options.command in TRACKING_COMMANDS:
        return _tracking(options, config, graph)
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
    _add_tracking_commands(commands)
    return parser


def _add_tracking_commands(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    commands.add_parser("status", help="list the links that wait for a clearance or a review")
    explain = commands.add_parser("explain", help="say why the link between two nodes waits, and for what")
    _add_link_arguments(explain)
    impact = commands.add_parser("impact", help="list the links a change to a node would make suspect or warned")
    impact.add_argument("id", help="the node's ID")
    clear = commands.add_parser("clear", help="clear a suspect link or a link-set event, or every one under a cause")
    clear.add_argument("first", nargs="?", help="one end of the link")
    clear.add_argument("second", nargs="?", help="the other end")
    clear.add_argument("--relation", help="the relation, when two links join the same nodes")
    clear.add_argument("--cause", help="clear every link under this cause that needs a clearance")
    clear.add_argument("--kind", required=True, choices=CLEARANCE_KINDS, help="what was done about it")
    clear.add_argument("--reason", required=True, help="why the link holds, or what was changed")
    clear.add_argument(
        "--by",
        default=os.environ.get(ACTOR_VARIABLE, ""),
        help=f"who did the clearing, when not you, such as a coding agent (default: ${ACTOR_VARIABLE})",
    )
    review = commands.add_parser("review", help="show what is ready for review, grouped by cause")
    review.add_argument("--cause", help="only the links under this cause")
    accept = commands.add_parser("accept", help="accept a link that is ready for review")
    accept.add_argument("first", nargs="?", help="one end of the link")
    accept.add_argument("second", nargs="?", help="the other end; leave it out to accept a withdrawal")
    accept.add_argument("--relation", help="the relation, when two links join the same nodes")
    accept.add_argument("--cause", help="accept every link under this cause that is ready for review")
    accept.add_argument("--note", default="", help="a note to keep with the review")
    reject = commands.add_parser("reject", help="reject a link's clearance")
    _add_link_arguments(reject)
    reject.add_argument("--note", required=True, help="what is wrong with the clearance")


def _add_link_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("first", help="one end of the link")
    parser.add_argument("second", help="the other end")
    parser.add_argument("--relation", help="the relation, when two links join the same nodes")


def _load(start: Path) -> tuple[Config, Graph]:
    root = find_root(start.resolve())
    config = load_config(root)
    return config, build_graph(config, read_files(config, list_files(root)))


def _check(graph: Graph) -> int:
    """Run `cairn check`: print every finding with its file and line, then a count ([[REQ-LNK-004]])."""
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
    """Print one node, or, for an ID that does not exist, say so with the closest existing IDs ([[REQ-QRY-022]])."""
    if node_id in graph.nodes:
        print(describe(graph, node_id))
        return EXIT_OK

    message = f"cairn: no node with ID {node_id!r}"
    suggestions = difflib.get_close_matches(node_id, list(graph.nodes), n=3)
    if suggestions:
        message += "; did you mean " + ", ".join(repr(suggestion) for suggestion in suggestions) + "?"
    print(message, file=sys.stderr)
    return EXIT_PROBLEMS


def _tracking(options: argparse.Namespace, config: Config, graph: Graph) -> int:
    """Run one of the tracking commands. They read `cairn.lock`; `clear`, `accept` and `reject` also write it.

    The commands are `status` ([[REQ-QRY-012]]), `explain` ([[REQ-RUL-005]]), `impact` ([[REQ-QRY-011]]), `clear`
    ([[REQ-CLR-001]]), and `review`, `accept` and `reject` ([[REQ-CLR-004]]). A `cairn.lock` that cannot be read
    means the command cannot run ([[REQ-CMD-001]]).
    """
    root = config.root
    try:
        lock = read_lock(root)
    except LockError as error:
        print(f"cairn: {error}", file=sys.stderr)
        return EXIT_CANNOT_RUN
    items = assess(graph, lock, config.rules)
    today = date.today().isoformat()

    try:
        if options.command == "status":
            print(format_status(graph, items))
        elif options.command == "explain":
            item = find_item(items, options.first, options.second, options.relation)
            print(format_explain(item))
        elif options.command == "impact":
            if options.id not in graph.nodes:
                raise TrackingError(f"no node with ID {options.id!r}")
            print(format_impact(graph, config.rules, options.id))
        elif options.command == "review":
            print(format_review(root, graph, items, options.cause))
        elif options.command == "clear":
            chosen = _items_to_clear(options, items)
            who = git_identity(root)
            for item in chosen:
                clear(root, graph, item, options.kind, options.reason, who, today, options.by)
            write_lock(root, lock)
            for item in chosen:
                print(f"Cleared {item.describe()} as {options.kind}.")
        elif options.command == "accept":
            chosen = _items_to_accept(options, items)
            who = git_identity(root)
            for item in chosen:
                accept(root, graph, lock, config.rules, item, who, today, options.note)
            write_lock(root, lock)
            for item in chosen:
                if item.kind is ItemKind.WITHDRAWN:
                    print(f"Accepted the withdrawal of {item.cause}; cairn now ignores links to it.")
            links = [item for item in chosen if item.kind is not ItemKind.WITHDRAWN]
            if links:
                print(f"Accepted {len(links)} link{'' if len(links) == 1 else 's'}.")
        elif options.command == "reject":
            item = find_item(items, options.first, options.second, options.relation)
            reject(item, git_identity(root), today, options.note)
            write_lock(root, lock)
            print(f"Rejected the clearance of {item.describe()}; it needs a new one.")
    except TrackingError as error:
        print(f"cairn: {error}", file=sys.stderr)
        return EXIT_PROBLEMS
    return EXIT_OK


def _items_to_clear(options: argparse.Namespace, items: list[ReviewItem]) -> list[ReviewItem]:
    """Return the items `cairn clear` names: one link by its ends, or every one under a cause that needs clearing."""
    if options.cause is not None:
        return items_to_clear(items, options.cause)
    if options.first is None or options.second is None:
        raise TrackingError("name a link's two ends, or a cause with --cause")
    return [find_item(items, options.first, options.second, options.relation)]


def _items_to_accept(options: argparse.Namespace, items: list[ReviewItem]) -> list[ReviewItem]:
    """Return the items `cairn accept` names.

    That is one link by its ends, one withdrawn requirement by its ID alone, or every item under a cause that is
    ready for review ([[REQ-CLR-010]]).
    """
    if options.cause is not None:
        chosen = [item for item in items if item.cause == options.cause and item.state is ItemState.READY]
        if not chosen:
            raise TrackingError(f"nothing under {options.cause!r} is ready for review")
        return chosen
    if options.first is not None and options.second is None:
        return [find_withdrawal(items, options.first)]
    if options.first is None or options.second is None:
        raise TrackingError("name a link's two ends, a withdrawn requirement, or a cause with --cause")
    return [find_item(items, options.first, options.second, options.relation)]


if __name__ == "__main__":
    sys.exit(main())
