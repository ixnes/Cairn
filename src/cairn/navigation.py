"""What an editor asks of the link graph.

The link at a position, where it goes, what to show on hover, what links to a node, and which IDs complete a link
being typed.

Every function here takes plain values (paths, lines, columns, text) and the graph, so the language server stays a thin
layer over them. Lines and columns count from 0 here, as editors count them; the graph's locations count lines from 1.

Design: [[design/editor#navigation]]
"""

from __future__ import annotations

from dataclasses import dataclass

from cairn.graph import Graph, Link
from cairn.links import FoundLink, find_links
from cairn.model import Finding, Location, Node
from cairn.show import ACTIVE_LABELS, PASSIVE_LABELS, kind_label, subject_of

LINK_OPENING = "[["
HOVER_TEXT_LIMIT = 800


@dataclass(frozen=True)
class Completion:
    """An ID offered while a link is being typed.

    Attributes:
        node_id: The ID to insert.
        title: The node's title, shown beside it.
        start: The column where the typed part of the ID begins; the completion replaces from there to the cursor.
    """

    node_id: str
    title: str
    start: int


def link_at(line_text: str, column: int) -> FoundLink | None:
    """Return the link that covers a column of a line, or None if the column is not on a link."""
    for found in find_links(line_text):
        if found.start <= column < found.end:
            return found
    return None


@dataclass(frozen=True)
class LinkTarget:
    """A link under the cursor and the node it points at.

    Attributes:
        link: The link, with the columns it covers, so an editor can highlight all of it.
        node: The node it points at.
    """

    link: FoundLink
    node: Node


def link_target_at(graph: Graph, path: str, line_text: str, column: int) -> LinkTarget | None:
    """Return the link at a column and the node it points at, or None if there is no link there or it is broken.

    Go to definition opens where that node is defined ([[REQ-EDT-008]]).

    Args:
        graph: The link graph.
        path: The repository-relative path of the file being edited.
        line_text: The text of the line.
        column: The column, counting from 0.
    """
    found = link_at(line_text, column)
    if found is None:
        return None
    target_id = graph.resolve(found.target, written_in=path)
    if target_id is None:
        return None
    return LinkTarget(link=found, node=graph.nodes[target_id])


def target_at(graph: Graph, path: str, line_text: str, column: int) -> Node | None:
    """Return the node that the link at a column points at, or None if there is no link there or it is broken."""
    linked = link_target_at(graph, path, line_text, column)
    if linked is None:
        return None
    return linked.node


def node_at(graph: Graph, path: str, line: int) -> Node | None:
    """Return the innermost node whose lines include a line of a file, or None.

    Find references on a node, not a link, starts from it ([[REQ-EDT-010]]).

    Args:
        graph: The link graph.
        path: The repository-relative path.
        line: The line, counting from 0.
    """
    line_from_one = line + 1
    innermost: Node | None = None
    for node in graph.nodes.values():
        if node.location.path != path:
            continue
        if not node.location.line <= line_from_one <= node.end_line:
            continue
        if innermost is None or node.location.line >= innermost.location.line:
            innermost = node
    return innermost


def hover_text(graph: Graph, node: Node) -> str:
    """Return Markdown describing a node for an editor's hover: its ID, kind, title, text and links.

    Implements [[REQ-EDT-009]].
    """
    lines = [f"**{node.id}** · {kind_label(node)}"]
    if node.title and node.title != node.id:
        lines.append("")
        lines.append(node.title)
    if node.text:
        lines.append("")
        lines.append(_shortened(node.text))

    described_links = sorted(_describe_link(graph, node.id, link) for link in graph.links_of(node.id))
    if described_links:
        lines.append("")
        lines.extend(f"- {described}" for described in described_links)
    return "\n".join(lines)


def references_to(graph: Graph, node_id: str) -> list[Location]:
    """Return every place a link to the node is written, tracked or not, outside the node itself.

    Implements [[REQ-EDT-010]].
    """
    node = graph.nodes[node_id]
    locations: list[Location] = []
    for link in graph.links_of(node_id):
        locations.extend(link.locations)
    for reference in graph.references_to(node_id):
        locations.append(reference.location)

    outside = [location for location in locations if not _is_inside(location, node)]
    return sorted(set(outside), key=lambda location: (location.path, location.line))


def completions(graph: Graph, line_text: str, column: int) -> list[Completion]:
    """Return the IDs that complete a link being typed at a column, or nothing if the column is not inside an open link.

    A link is open when `[[` comes before the column with no `]]` between them. Every node whose ID starts with what has
    been typed since `[[` is offered, ignoring case.

    Implements [[REQ-EDT-007]].
    """
    before_cursor = line_text[:column]
    opening = before_cursor.rfind(LINK_OPENING)
    if opening == -1 or "]]" in before_cursor[opening:]:
        return []

    start = opening + len(LINK_OPENING)
    typed = before_cursor[start:].lower()
    offered = [
        Completion(node_id=node.id, title=node.title, start=start)
        for node in graph.nodes.values()
        if node.id.lower().startswith(typed)
    ]
    return sorted(offered, key=lambda completion: completion.node_id)


def findings_by_path(graph: Graph) -> dict[str, list[Finding]]:
    """Return the graph's findings grouped by the file they are in. Findings that are not in a file are left out.

    The language server shows each file's findings as its diagnostics ([[REQ-EDT-011]]).
    """
    grouped: dict[str, list[Finding]] = {}
    for finding in graph.findings:
        if finding.location is None:
            continue
        grouped.setdefault(finding.location.path, []).append(finding)
    return grouped


def _describe_link(graph: Graph, node_id: str, link: Link) -> str:
    other = link.target if link.origin == node_id else link.origin
    if subject_of(graph, link) == node_id:
        label = ACTIVE_LABELS[link.relation]
    else:
        label = PASSIVE_LABELS[link.relation]
    return f"{label} `{other}`"


def _shortened(text: str) -> str:
    if len(text) <= HOVER_TEXT_LIMIT:
        return text
    return text[:HOVER_TEXT_LIMIT].rstrip() + " …"


def _is_inside(location: Location, node: Node) -> bool:
    if location.path != node.location.path:
        return False
    return node.location.line <= location.line <= node.end_line
