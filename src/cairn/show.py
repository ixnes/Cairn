"""Describing one node and its links, for `cairn show`.

Implements the `cairn show` command of [[plan#slice-1]].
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
    """Return a plain-text description of a node: what it is, where it is, its text, and its links.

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
        lines.extend(f"  {line}" for line in described)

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


def _describe_link(graph: Graph, link: Link, node_id: str) -> str:
    other = _other_end(link, node_id)
    if subject_of(graph, link) == node_id:
        label = ACTIVE_LABELS[link.relation]
    else:
        label = PASSIVE_LABELS[link.relation]
    written_at = ", ".join(str(location) for location in link.locations)
    return f"{label} {other}  (written at {written_at})"


def subject_of(graph: Graph, link: Link) -> str:
    """Return the end of the link that does the implementing, testing, refining or explaining."""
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
