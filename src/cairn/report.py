"""The text of `cairn status`, `explain`, `impact` and `review`.

Design: [[design/tracking#clearance]]
"""

from __future__ import annotations

import difflib
from collections import Counter
from pathlib import Path

from cairn.graph import Graph
from cairn.rules import Rule
from cairn.tracking import ItemKind, ItemState, ReviewItem, impact, text_changes

# The order states are listed in: what needs action first.
STATE_ORDER = (ItemState.NEEDS_CLEARANCE, ItemState.STALE, ItemState.READY, ItemState.DEFERRED)


def format_status(graph: Graph, items: list[ReviewItem]) -> str:
    """Return the text of `cairn status`: a summary line, then the items in each state, grouped by cause.

    Implements the text of [[REQ-QRY-012]].
    """
    if not items:
        return "Every tracked link is reviewed and nothing has changed since."

    causes = {item.cause for item in items}
    by_kind = Counter(item.kind.value for item in items)
    kinds = ", ".join(f"{count} {kind}" for kind, count in sorted(by_kind.items()))
    links = _counted(len(items), "link waits", "links wait")
    lines = [f"{links} for someone, under {_counted(len(causes), 'cause', 'causes')} ({kinds})."]
    for state in STATE_ORDER:
        in_state = [item for item in items if item.state is state]
        if not in_state:
            continue
        lines.append("")
        lines.append(f"{state.value.capitalize()} ({len(in_state)}):")
        lines.extend(_grouped_by_cause(graph, in_state))
    return "\n".join(lines)


def format_explain(item: ReviewItem) -> str:
    """Return the text of `cairn explain`: why one link waits, and for what ([[REQ-RUL-005]])."""
    lines = [f"{item.describe()}", f"  {item.kind.value}, {item.state.value}; cause: {item.cause}"]
    for change in item.changes:
        recorded = change.recorded or "nothing recorded"
        rule = f"the rule for {item.relation.value} at the {change.end.value} end says {change.level.value}"
        lines.append(f"  {change.node_id} ({change.end.value}) changed: {recorded} -> {change.current}; {rule}")
    if item.kind is ItemKind.ADDED:
        lines.append("  The link is not in cairn.lock yet: review it directly.")
    if item.kind is ItemKind.REMOVED:
        lines.append("  The link is in cairn.lock but no longer written anywhere.")
    if item.kind is ItemKind.WITHDRAWN:
        lines.extend(_withdrawal_lines(item, "  "))
        lines.append(f"  Accept it with `cairn accept {item.cause}`; cairn then ignores links to it.")
    if item.kind in (ItemKind.RELATION_CHANGED, ItemKind.MOVED) and item.entry is not None:
        lines.append(f"  It was: {item.entry.downstream} {item.entry.relation.value} {item.entry.upstream}")
    clearance = item.clearance
    if clearance is not None:
        lines.append(f"  Cleared {clearance.kind} by {clearance.who()} on {clearance.cleared_at}: {clearance.reason}")
        if item.state is ItemState.STALE:
            lines.append(f"  The clearance is stale: {item.cause} has changed since it was cleared.")
    if item.entry is not None and item.entry.rejection:
        lines.append(f"  Last clearance rejected: {item.entry.rejection}")
    return "\n".join(lines)


def format_impact(graph: Graph, rules: tuple[Rule, ...], node_id: str) -> str:
    """Return the text of `cairn impact`: what would become suspect or warned if a node changed.

    Implements the text of [[REQ-QRY-011]].
    """
    affected = impact(graph, rules, node_id)
    if not affected:
        return f"A change to {node_id} would make no link suspect or warned."
    lines = [f"A change to {node_id} would make {_counted(len(affected), 'link', 'links')} suspect or warned:"]
    lines.extend(f"  {level.value:<8} {link}" for link, level in affected)
    return "\n".join(lines)


def format_review(root: Path, graph: Graph, items: list[ReviewItem], cause: str | None = None) -> str:
    """Return the text of `cairn review`.

    It lists what is ready for review, grouped by cause, with each cause's change shown once ([[REQ-CLR-005]],
    [[REQ-CLR-006]]).
    """
    ready = [item for item in items if item.state is ItemState.READY]
    if cause is not None:
        ready = [item for item in ready if item.cause == cause]
    if not ready:
        return "Nothing is ready for review."

    lines: list[str] = []
    for group_cause in sorted({item.cause for item in ready}):
        group = [item for item in ready if item.cause == group_cause]
        lines.extend(_review_group(root, graph, group_cause, group))
        lines.append("")
    lines.append(
        "Accept with `cairn accept <one end> <other end>`, `cairn accept <withdrawn requirement>` "
        "or `cairn accept --cause <id>`; "
        'reject a clearance with `cairn reject <one end> <other end> --note "..."`.'
    )
    return "\n".join(lines)


def _review_group(root: Path, graph: Graph, cause: str, group: list[ReviewItem]) -> list[str]:
    node = graph.nodes.get(cause)
    title = f"  {node.title}" if node is not None and node.title != cause else ""
    where = f"  ({node.location})" if node is not None else ""
    lines = [f"== {cause}{title}{where}"]

    shown_diffs: set[str] = set()
    for item in group:
        lines.append(f"  {item.kind.value:<16} {item.describe()}")
        if item.kind is ItemKind.WITHDRAWN:
            lines.extend(_withdrawal_lines(item, "    "))
        clearance = item.clearance
        if clearance is not None:
            lines.append(f"    cleared {clearance.kind} by {clearance.who()}: {clearance.reason}")
        if item.kind is ItemKind.ADDED and item.link is not None:
            for end_id in (item.link.downstream, item.link.upstream):
                end = graph.nodes.get(end_id)
                if end is not None:
                    lines.append(f"    {end_id} at {end.location}")
        for change in text_changes(root, graph, item):
            if change.node_id in shown_diffs:
                continue
            shown_diffs.add(change.node_id)
            lines.extend(_diff_lines(change.node_id, change.before, change.after))
    return lines


def _withdrawal_lines(item: ReviewItem, indent: str) -> list[str]:
    """Return why a requirement was withdrawn and the reviewed links that accepting it forgets ([[REQ-LST-003]])."""
    lines = [f"{indent}Reason: {item.reason}"]
    if item.withdrawn_links:
        lines.append(f"{indent}Accepting it forgets these reviewed links:")
        lines.extend(
            f"{indent}  {entry.downstream} {entry.relation.value} {entry.upstream}" for entry in item.withdrawn_links
        )
    return lines


def _diff_lines(node_id: str, before: str | None, after: str) -> list[str]:
    if before is None:
        return [f"    {node_id}: no text was kept from the last review"]
    diff = difflib.unified_diff(
        before.splitlines(),
        after.splitlines(),
        fromfile=f"{node_id} (reviewed)",
        tofile=f"{node_id} (now)",
        lineterm="",
    )
    return [f"    {line}" for line in diff]


def _counted(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def _grouped_by_cause(graph: Graph, items: list[ReviewItem]) -> list[str]:
    lines = []
    for cause in sorted({item.cause for item in items}):
        node = graph.nodes.get(cause)
        title = f"  {node.title}" if node is not None and node.title != cause else ""
        lines.append(f"  {cause}{title}")
        for item in items:
            if item.cause == cause:
                lines.append(f"    {item.kind.value:<16} {item.describe()}")
    return lines
