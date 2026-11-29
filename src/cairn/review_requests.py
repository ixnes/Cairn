"""The review panel's requests to the language server.

They return what waits for review and the texts to compare, and accept or reject.

Each function takes the repository's config and current graph and returns plain JSON-ready values, so the language
server only registers them. They read `cairn.lock` on every call, so a clearance made from the command line shows up
in the panel at once.

Design: [[design/editor#review-panel]]
"""

from __future__ import annotations

import difflib
from datetime import date
from typing import Any

from cairn.config import Config
from cairn.graph import Graph
from cairn.lock import read_lock, read_snapshot, write_lock
from cairn.report import format_explain
from cairn.show import kind_label
from cairn.tracking import (
    ItemKind,
    ItemState,
    ReviewItem,
    TrackingError,
    accept,
    assess,
    find_item,
    find_withdrawal,
    git_identity,
    reject,
    text_changes,
)

# The requests the server answers, by LSP method name.
REVIEW_ITEMS = "cairn/reviewItems"
LINK_DETAIL = "cairn/linkDetail"

# Unchanged lines shown around each change in a diff; longer unchanged stretches are folded.
DIFF_CONTEXT = 3
# A node's text longer than this many lines is cut on the review page, which links to the whole of it.
TEXT_LINE_LIMIT = 120
SNAPSHOT_TEXT = "cairn/snapshotText"
NODE_TEXT = "cairn/nodeText"
ACCEPT = "cairn/accept"
ACCEPT_CAUSE = "cairn/acceptCause"
REJECT = "cairn/reject"


def review_items(config: Config, graph: Graph) -> list[dict[str, Any]]:
    """Return every link that waits for someone, as the panel shows it: grouped by the client under its cause.

    Implements the list of [[REQ-EDT-003]].
    """
    lock = read_lock(config.root)
    return [_item_json(graph, item) for item in assess(graph, lock, config.rules)]


def link_detail(config: Config, graph: Graph, first: str, second: str, relation: str | None) -> dict[str, Any]:
    """Return everything the review page shows for one link.

    That is the link, both ends' text, the change to review as diff lines, why it waits, and the other links under the
    same cause.

    Implements the difference and reason of [[REQ-EDT-003]].

    A withdrawn requirement is asked for by its ID alone, with no second end ([[REQ-LST-003]]).

    Raises:
        TrackingError: No link between the two nodes waits for anyone.
    """
    lock = read_lock(config.root)
    items = assess(graph, lock, config.rules)
    item = find_withdrawal(items, first) if not second else find_item(items, first, second, relation)
    detail = _item_json(graph, item)
    ends = [_end_detail(graph, "upstream", detail["upstream"])]
    if detail["downstream"]["id"]:
        ends.append(_end_detail(graph, "downstream", detail["downstream"]))
    detail["ends"] = ends
    detail["diffs"] = [
        {
            "nodeId": change.node_id,
            "hasBefore": change.before is not None,
            "lines": _diff_lines(change.before, change.after),
        }
        for change in text_changes(config.root, graph, item)
    ]
    detail["explanation"] = format_explain(item)
    # The other links under the same cause, as the list shows them, so the control panel can open any of them.
    detail["siblings"] = [
        _item_json(graph, other) for other in items if other.cause == item.cause and other is not item
    ]
    return detail


def snapshot_text(config: Config, fingerprint: str) -> str | None:
    """Return the text kept for a fingerprint, or None."""
    return read_snapshot(config.root, fingerprint)


def node_text(graph: Graph, node_id: str) -> str | None:
    """Return a node's text as it is now, or None if there is no such node."""
    node = graph.nodes.get(node_id)
    if node is None:
        return None
    return node.source_text


def accept_link(config: Config, graph: Graph, first: str, second: str, relation: str | None, note: str) -> str:
    """Accept one link that is ready for review, and return what was done, in a sentence.

    Implements the accept verdict of [[REQ-EDT-003]]. A withdrawn requirement is named by its ID alone, with no
    second end ([[REQ-LST-003]]).

    Side effect: writes `cairn.lock` and snapshots.

    Raises:
        TrackingError: The link does not wait for review, or git has no identity.
    """
    lock = read_lock(config.root)
    items = assess(graph, lock, config.rules)
    item = find_withdrawal(items, first) if not second else find_item(items, first, second, relation)
    accept(config.root, graph, lock, config.rules, item, git_identity(config.root), _today(), note)
    write_lock(config.root, lock)
    return f"Accepted {item.describe()}."


def accept_cause(config: Config, graph: Graph, cause: str) -> str:
    """Accept every link under a cause that is ready for review, and return what was done, in a sentence.

    Implements the accept verdict of [[REQ-EDT-003]], for a whole cause ([[REQ-CLR-010]]).

    Side effect: writes `cairn.lock` and snapshots.

    Raises:
        TrackingError: Nothing under the cause is ready for review, or git has no identity.
    """
    lock = read_lock(config.root)
    ready = [
        item for item in assess(graph, lock, config.rules) if item.cause == cause and item.state is ItemState.READY
    ]
    if not ready:
        raise TrackingError(f"nothing under {cause!r} is ready for review")
    who = git_identity(config.root)
    for item in ready:
        accept(config.root, graph, lock, config.rules, item, who, _today())
    write_lock(config.root, lock)
    if len(ready) == 1:
        return f"Accepted {ready[0].describe()}."
    return f"Accepted {len(ready)} items under {cause}."


def reject_link(config: Config, graph: Graph, first: str, second: str, relation: str | None, note: str) -> str:
    """Reject one link's clearance with a note, and return what was done, in a sentence.

    Implements the reject verdict of [[REQ-EDT-003]].

    Side effect: writes `cairn.lock`.

    Raises:
        TrackingError: The link has no clearance ready for review, the note is empty, or git has no identity.
    """
    lock = read_lock(config.root)
    item = find_item(assess(graph, lock, config.rules), first, second, relation)
    reject(item, git_identity(config.root), _today(), note)
    write_lock(config.root, lock)
    return f"Rejected the clearance of {item.describe()}."


def param(params: Any, key: str) -> Any:
    """Return one parameter of a request, whether the server library hands them over as a dict or as an object."""
    if isinstance(params, dict):
        return params.get(key)
    return getattr(params, key, None)


def _item_json(graph: Graph, item: ReviewItem) -> dict[str, Any]:
    """Return one item as the panel shows it.

    A withdrawn item has the requirement as its upstream end, no downstream end and no relation, and carries the
    reason and the reviewed links that accepting it forgets ([[REQ-LST-003]]).
    """
    link = item.link
    entry = item.entry
    withdrawn = item.kind is ItemKind.WITHDRAWN
    downstream = link.downstream if link is not None else entry.downstream if entry is not None else ""
    upstream = item.cause if withdrawn else link.upstream if link is not None else entry.upstream if entry else ""
    cause_node = graph.nodes.get(item.cause)
    clearance = item.clearance
    return {
        "kind": item.kind.value,
        "state": item.state.value,
        "cause": item.cause,
        "causeTitle": cause_node.title if cause_node is not None else "",
        "description": item.describe(),
        "downstream": _end_json(graph, downstream),
        "upstream": _end_json(graph, upstream),
        "relation": "" if withdrawn else item.relation.value,
        "reason": item.reason,
        "withdrawnLinks": [
            {"downstream": old.downstream, "upstream": old.upstream, "relation": old.relation.value}
            for old in item.withdrawn_links
        ],
        "clearance": None
        if clearance is None
        else {
            "kind": clearance.kind,
            "reason": clearance.reason,
            "clearedBy": clearance.who(),
            "fingerprint": clearance.cause_fingerprint,
        },
        "rejection": entry.rejection if entry is not None else "",
        "changes": [
            {"nodeId": change.node_id, "end": change.end.value, "level": change.level.value, "before": change.recorded}
            for change in item.changes
        ],
    }


def _end_detail(graph: Graph, end: str, where: dict[str, Any]) -> dict[str, Any]:
    """Return one end of a link as the review page shows it: what it is, where, and its text, cut if long.

    Args:
        graph: The link graph.
        end: `upstream` or `downstream`.
        where: The end's ID, path and line, as `_end_json` gives them.
    """
    node = graph.nodes.get(where["id"])
    if node is None:
        return {**where, "end": end, "label": "no longer exists", "title": "", "text": "", "cut": False}
    lines = node.source_text.splitlines()
    return {
        **where,
        "end": end,
        "label": kind_label(node),
        "title": node.title,
        "text": "\n".join(lines[:TEXT_LINE_LIMIT]),
        "cut": len(lines) > TEXT_LINE_LIMIT,
    }


def _diff_lines(before: str | None, after: str) -> list[dict[str, Any]]:
    """Return a diff as tagged lines (`same`, `removed`, `added`).

    Long unchanged stretches are folded into one `folded` line that says how many lines it stands for.
    """
    old = (before or "").splitlines()
    new = after.splitlines()
    lines: list[dict[str, Any]] = []
    for group in difflib.SequenceMatcher(a=old, b=new, autojunk=False).get_grouped_opcodes(DIFF_CONTEXT):
        if lines:
            lines.append({"tag": "folded", "text": ""})
        for tag, old_start, old_end, new_start, new_end in group:
            if tag == "equal":
                lines.extend({"tag": "same", "text": text} for text in old[old_start:old_end])
                continue
            lines.extend({"tag": "removed", "text": text} for text in old[old_start:old_end])
            lines.extend({"tag": "added", "text": text} for text in new[new_start:new_end])
    return lines


def _end_json(graph: Graph, node_id: str) -> dict[str, Any]:
    node = graph.nodes.get(node_id)
    if node is None:
        return {"id": node_id, "path": None, "line": None}
    return {"id": node_id, "path": node.location.path, "line": node.location.line}


def _today() -> str:
    return date.today().isoformat()
