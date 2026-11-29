"""Describing one node and its links, for `cairn show`.

Design: [[design/graph#commands]]
"""

from __future__ import annotations

from cairn.graph import Graph, Link
from cairn.model import Node, NodeKind, Relation

# How a link reads from the node that does the implementing, testing, refining or explaining, and from the other end.
ACTIVE_LABELS = {
    Relation.IMPLEMENTS: "implements",
    Relation.TESTS: "tests",
    Relation.REFINES: "refines",
    Relation.EXPLAINS: "explains",
}
PASSIVE_LABELS = {
    Relation.IMPLEMENTS: "implemented by",
    Relation.TESTS: "tested by",
    Relation.REFINES: "refined by",
    Relation.EXPLAINS: "explained by",
}


def describe(graph: Graph, node_id: str) -> str:
    """Return a plain-text description of a node: what it is, where it is, its text, its links and what refers to it.

    Implements what `show` prints for a node ([[REQ-QRY-022]]).

    Raises:
        KeyError: There is no node with this ID.
    """
    node = graph.nodes[node_id]
    lines = [f"{node.id}  ({kind_label(node)})", f"  at {node.location}"]
    if node.title and node.title != node.id:
        lines.append(f"  title: {node.title}")
    for node_field in node.fields:
        lines.append(f"  {node_field.key}: {node_field.value}")
    if node.text:
        lines.append("")
        lines.extend(_indent(node.text))
    if node.notes:
        lines.append("")
        lines.extend(_indent(node.notes))

    links = graph.links_of(node_id)
    if links:
        lines.append("")
        lines.append("Links:")
        described = sorted(_describe_link(graph, link, node_id) for link in links)
        for link_line, claim_line in described:
            lines.append(f"  {link_line}")
            if claim_line:
                lines.append(f"      {claim_line}")

    references_in = graph.references_to(node_id)
    if references_in:
        lines.append("")
        lines.append("Referenced from:")
        for reference in references_in:
            origin = reference.origin or "(a file that is not a node)"
            lines.append(f"  {origin}  at {reference.location}")

    return "\n".join(lines)


def kind_label(node: Node) -> str:
    """Return what kind of node this is, in words: "requirement in source spec", "test", "section"."""
    if node.kind is NodeKind.REQUIREMENT:
        return f"requirement in source {node.source_id}"
    if node.is_test:
        return "test"
    return node.kind.value


def _describe_link(graph: Graph, link: Link, node_id: str) -> tuple[str, str]:
    """Return a link read from one node's side, and the claim of the other end when it is a test ("" otherwise)."""
    other = _other_end(link, node_id)
    if subject_of(graph, link) == node_id:
        label = ACTIVE_LABELS[link.relation]
    else:
        label = PASSIVE_LABELS[link.relation]
    written_at = ", ".join(str(location) for location in link.locations)
    return f"{label} {other}  (written at {written_at})", _claim_line(graph.nodes[other])


def _claim_line(node: Node) -> str:
    """Return the line that shows a test's claim, "(no claim)" for a test without one, or "" for any other node.

    Implements the `cairn show` part of [[REQ-QRY-016]].
    """
    if not node.is_test:
        return ""
    if node.claim is None:
        return "(no claim)"
    return f"claim: {node.claim}"


def subject_of(graph: Graph, link: Link) -> str:
    """Return the end of the link that does the implementing, testing, refining or explaining.

    `show` words each link from the side of the node it describes ([[REQ-QRY-022]]), which needs to know which end
    acts.
    """
    if link.relation is Relation.REFINES:
        return link.origin
    origin = graph.nodes[link.origin]
    origin_is_the_requirement = origin.kind is NodeKind.REQUIREMENT
    if link.relation is Relation.EXPLAINS:
        origin_is_the_doc = origin.kind in (NodeKind.PAGE, NodeKind.SECTION)
        if origin_is_the_doc:
            return link.origin
        return link.target
    if origin_is_the_requirement:
        return link.target
    return link.origin


def _other_end(link: Link, node_id: str) -> str:
    if link.origin == node_id:
        return link.target
    return link.origin


def _indent(text: str) -> list[str]:
    return ["  " + line if line else "" for line in text.splitlines()]
