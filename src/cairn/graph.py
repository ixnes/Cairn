"""The link graph: every node and every link in the repository, with each link's target resolved and relation decided.

The graph is built from what the readers found in each file. Building it is also where most problems are found:
targets that do not exist, IDs used twice, and relations that cannot hold.

Design: [[design/graph]]
"""

from __future__ import annotations

import difflib
from collections.abc import Callable
from dataclasses import dataclass, field

from cairn.adapters import python
from cairn.config import Config
from cairn.model import (
    Finding,
    LinkContext,
    Location,
    Node,
    NodeKind,
    ParsedFile,
    Relation,
    Severity,
    WrittenLink,
)

DOC_KINDS = (NodeKind.PAGE, NodeKind.SECTION)
CODE_KINDS = (NodeKind.MODULE, NodeKind.SYMBOL)


@dataclass(frozen=True)
class Link:
    """A tracked link between two nodes.

    A link written in more than one place, from either end, is one link with several locations.

    Attributes:
        origin: The node the link was first written in.
        target: The node it points at.
        relation: Its relation.
        locations: Every place it is written.
    """

    origin: str
    target: str
    relation: Relation
    locations: tuple[Location, ...]


@dataclass(frozen=True)
class Reference:
    """A link without a relation: checked for existence only.

    It has no fingerprint, rule or clearance ([[REQ-LNK-006]]).

    Attributes:
        origin: The node it is written in, or None when its file is not a node.
        target: The node it points at.
        location: Where it is written.
    """

    origin: str | None
    target: str
    location: Location


@dataclass
class Graph:
    """Every node and link in a repository, and the problems found while building it."""

    nodes: dict[str, Node] = field(default_factory=dict)
    links: list[Link] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    resolver: _Resolver | None = None

    def resolve(self, target: str, written_in: str) -> str | None:
        """Return the ID of the node a link target names, or None if there is none.

        Args:
            target: The link target, as written between the brackets.
            written_in: The path of the file the link is written in, which a same-page `#anchor` needs.
        """
        if self.resolver is None:
            return None
        return self.resolver.resolve_target(target, written_in)

    def links_of(self, node_id: str) -> list[Link]:
        """Return the tracked links that have the node at either end."""
        return [link for link in self.links if node_id in (link.origin, link.target)]

    def references_to(self, node_id: str) -> list[Reference]:
        """Return the references that point at the node."""
        return [reference for reference in self.references if reference.target == node_id]

    def anchors_at(self, path: str, line: int) -> list[Node]:
        """Return the code anchors that enclose a line of a file, innermost first.

        Their links are the intent that governs the line ([[REQ-ANC-004]]).
        """
        enclosing = [
            node
            for node in self.nodes.values()
            if node.kind in CODE_KINDS and node.location.path == path and node.location.line <= line <= node.end_line
        ]
        return sorted(enclosing, key=lambda node: (node.location.line, -node.end_line), reverse=True)


def build_graph(config: Config, parsed_files: list[ParsedFile]) -> Graph:
    """Build the link graph from what the readers found.

    Every finding from the readers is carried into the graph's findings, followed by those found while resolving links.
    """
    graph = Graph()
    for parsed in parsed_files:
        graph.findings.extend(parsed.findings)
        for node in parsed.nodes:
            _add_node(graph, node)

    resolver = _Resolver(config, graph.nodes, parsed_files)
    graph.resolver = resolver
    links_by_key: dict[tuple[str, str, Relation], Link] = {}
    for parsed in parsed_files:
        for written in parsed.links:
            _add_written_link(graph, resolver, written, links_by_key)
    graph.links = list(links_by_key.values())
    graph.findings.extend(_unlinked_tests(graph))
    graph.findings.extend(_links_to_withdrawn(graph))
    return graph


def _links_to_withdrawn(graph: Graph) -> list[Finding]:
    """Return a warning at each place a tracked link to or from a withdrawn requirement is written ([[REQ-LNK-020]]).

    References, such as mentions on change pages, are not warned about: only tracked links claim something about the
    requirement.
    """
    findings: list[Finding] = []
    for link in graph.links:
        for end in (link.origin, link.target):
            node = graph.nodes[end]
            if not node.is_withdrawn:
                continue
            other = link.target if end == link.origin else link.origin
            message = f"{other} {link.relation.value} the withdrawn requirement {end}; remove the link"
            findings.extend(Finding(Severity.WARNING, message, location) for location in link.locations)
    return findings


def _unlinked_tests(graph: Graph) -> list[Finding]:
    """Return an error for each test that says nothing about what it is for ([[REQ-LNK-014]]).

    A test says it by testing a requirement (a `tests` link), by naming the design section it checks (an `explains`
    link from a doc, which a `Design:` line gives), or by being marked internal.
    """
    linked: set[str] = set()
    for link in graph.links:
        if link.relation in (Relation.TESTS, Relation.EXPLAINS):
            linked.update((link.origin, link.target))
    findings = []
    for node in graph.nodes.values():
        if not node.is_test or node.id in linked or node.internal_reason is not None:
            continue
        message = (
            f"test {node.id!r} links no requirement or design section; link the requirement it tests, "
            "name the design section it checks with Design:, or mark it Internal: with why"
        )
        findings.append(Finding(Severity.ERROR, message, node.location))
    return findings


def _add_node(graph: Graph, node: Node) -> None:
    """Add a node to the graph, or report an error if its ID is already used ([[REQ-SRC-004]])."""
    existing = graph.nodes.get(node.id)
    if existing is None:
        graph.nodes[node.id] = node
        return
    message = f"ID {node.id!r} is already used at {existing.location}"
    graph.findings.append(Finding(Severity.ERROR, message, node.location))


def _add_written_link(
    graph: Graph,
    resolver: _Resolver,
    written: WrittenLink,
    links_by_key: dict[tuple[str, str, Relation], Link],
) -> None:
    """Resolve one written link and add it to the graph as a tracked link, a reference or a finding.

    A tracked link between the same two nodes with the same relation, written again, is added to the existing link as
    another location ([[REQ-LNK-010]]).
    """
    target_id = resolver.resolve(written)
    if target_id is None:
        graph.findings.append(_broken_link_finding(resolver, written))
        return

    origin = graph.nodes.get(written.origin) if written.origin else None
    target = graph.nodes[target_id]
    relation, finding = _decide_relation(written, origin, target)
    if finding is not None:
        graph.findings.append(finding)

    if relation is None or origin is None:
        graph.references.append(Reference(origin=written.origin, target=target_id, location=written.location))
        return

    first, second = sorted((origin.id, target_id))
    key = (first, second, relation)
    existing = links_by_key.get(key)
    if existing is None:
        links_by_key[key] = Link(origin.id, target_id, relation, (written.location,))
    else:
        links_by_key[key] = Link(existing.origin, existing.target, relation, (*existing.locations, written.location))


class _Resolver:
    """Finds the node a link target names."""

    def __init__(self, config: Config, nodes: dict[str, Node], parsed_files: list[ParsedFile]) -> None:
        self.config = config
        self.nodes = nodes
        self.anchors_by_page = {parsed.page_id: parsed.anchors for parsed in parsed_files if parsed.page_id}
        self.page_by_path = {node.location.path: node.id for node in nodes.values() if node.kind is NodeKind.PAGE}

    def resolve(self, written: WrittenLink) -> str | None:
        """Return the ID of the node the link points at, or None if there is no such node."""
        return self.resolve_target(written.target, written.location.path)

    def resolve_target(self, target: str, written_in: str) -> str | None:
        """Return the ID of the node a target names, for a link written in the file at `written_in`.

        The target's shape says what kind of node it names: a requirement, a code node, or a doc page or section
        ([[REQ-LNK-002]]).
        """
        if target.startswith("#"):
            page_id = self.page_by_path.get(written_in)
            if page_id is None:
                return None
            return self._resolve_in_page(page_id, target[1:])

        if self.config.looks_like_requirement_id(target) or "::" in target or target.endswith(python.EXTENSIONS):
            if target in self.nodes:
                return target
            return None

        page_id, _, anchor = target.partition("#")
        if page_id not in self.anchors_by_page:
            return None
        if anchor == "":
            return page_id
        return self._resolve_in_page(page_id, anchor)

    def _resolve_in_page(self, page_id: str, anchor: str) -> str | None:
        return self.anchors_by_page.get(page_id, {}).get(anchor)

    def candidates_for(self, target: str) -> list[str]:
        """Return the IDs a link target could have meant, for suggestions."""
        if self.config.looks_like_requirement_id(target):
            return [node.id for node in self.nodes.values() if node.kind is NodeKind.REQUIREMENT]
        if "::" in target or target.endswith(python.EXTENSIONS):
            return [node.id for node in self.nodes.values() if node.kind in CODE_KINDS]
        # A target that matches no pattern may be a mistyped requirement ID as easily as a doc page, so offer both.
        candidates = [node.id for node in self.nodes.values() if node.kind is NodeKind.REQUIREMENT]
        candidates.extend(self.anchors_by_page)
        for page_id, anchors in self.anchors_by_page.items():
            candidates.extend(f"{page_id}#{anchor}" for anchor in anchors)
        return candidates


def _broken_link_finding(resolver: _Resolver, written: WrittenLink) -> Finding:
    """Return the error for a link whose target does not exist, suggesting the closest existing targets.

    Implements [[REQ-LNK-004]].
    """
    message = f"link target {written.target!r} does not exist"
    if not written.target.startswith("#"):
        suggestions = difflib.get_close_matches(written.target, resolver.candidates_for(written.target), n=3)
        if suggestions:
            message += "; did you mean " + ", ".join(repr(suggestion) for suggestion in suggestions) + "?"
    return Finding(Severity.ERROR, message, written.location, written.columns)


def _decide_relation(written: WrittenLink, origin: Node | None, target: Node) -> tuple[Relation | None, Finding | None]:
    """Return the link's relation (None for a reference) and a finding if the relation cannot hold."""
    if written.explicit_relation is not None:
        return _explicit_relation(written, origin, target)
    return _inferred_relation(written, origin, target)


def _explicit_relation(
    written: WrittenLink, origin: Node | None, target: Node
) -> tuple[Relation | None, Finding | None]:
    """Return the relation written after a link as `{relation}`, or an error if it is unknown or cannot hold.

    Implements [[REQ-LNK-008]].
    """
    assert written.explicit_relation is not None
    try:
        relation = Relation(written.explicit_relation)
    except ValueError:
        allowed = ", ".join(relation.value for relation in Relation)
        message = f"unknown relation {written.explicit_relation!r}; use one of: {allowed}"
        return None, Finding(Severity.ERROR, message, written.location, written.columns)

    if origin is None or not _can_hold(relation, origin, target):
        origin_kind = _describe_kind(origin)
        message = f"{relation.value!r} cannot link {origin_kind} to {_describe_kind(target)} {target.id!r}"
        return None, Finding(Severity.ERROR, message, written.location, written.columns)
    return relation, None


def _inferred_relation(
    written: WrittenLink, origin: Node | None, target: Node
) -> tuple[Relation | None, Finding | None]:
    """Return the relation a link gets from where it is written, or None for a reference ([[REQ-LNK-007]]).

    A link from code to a requirement is `tests` when the code is a test ([[REQ-LNK-017]]) and `implements` otherwise
    ([[REQ-LNK-016]]).
    """
    if origin is None:
        return None, None

    if written.context is LinkContext.CODE_ANCHOR:
        if target.kind is not NodeKind.REQUIREMENT:
            return None, None
        if origin.is_test:
            return Relation.TESTS, None
        return Relation.IMPLEMENTS, None

    if written.context is LinkContext.DESIGN_LINE:
        return _field_relation(Relation.EXPLAINS, "Design:", written, origin, target)
    if written.context is LinkContext.REFINES_FIELD:
        return _field_relation(Relation.REFINES, "refines:", written, origin, target)
    if written.context is LinkContext.EXPLAINS_FIELD:
        return _field_relation(Relation.EXPLAINS, "explains:", written, origin, target)
    return None, None


def _field_relation(
    relation: Relation, label: str, written: WrittenLink, origin: Node, target: Node
) -> tuple[Relation | None, Finding | None]:
    """Return the relation a field or `Design:` line gives, or an error if it cannot hold between these nodes.

    Implements [[REQ-LNK-018]] for `refines:` and `explains:` lines and [[REQ-LNK-019]] for `Design:` lines.
    """
    if _can_hold(relation, origin, target):
        return relation, None
    message = f"{label} link cannot link {_describe_kind(origin)} to {_describe_kind(target)} {target.id!r}"
    return None, Finding(Severity.ERROR, message, written.location, written.columns)


def _can_hold(relation: Relation, origin: Node, target: Node) -> bool:
    """Return whether a relation can link these two nodes. Only `refines` has a direction."""
    if relation is Relation.REFINES:
        return origin.kind is NodeKind.REQUIREMENT and target.kind is NodeKind.REQUIREMENT
    if relation is Relation.IMPLEMENTS:
        return _one_each(origin, target, _is_non_test_code, _is_requirement)
    if relation is Relation.TESTS:
        return _one_each(origin, target, _is_test, _is_requirement)
    return _one_each(origin, target, _is_doc, _is_code_or_requirement)


def _one_each(first: Node, second: Node, is_one: Callable[[Node], bool], is_other: Callable[[Node], bool]) -> bool:
    """Return whether one of the two nodes passes `is_one` and the other passes `is_other`."""
    return (is_one(first) and is_other(second)) or (is_one(second) and is_other(first))


def _is_requirement(node: Node) -> bool:
    return node.kind is NodeKind.REQUIREMENT


def _is_doc(node: Node) -> bool:
    return node.kind in DOC_KINDS


def _is_test(node: Node) -> bool:
    return node.kind in CODE_KINDS and node.is_test


def _is_non_test_code(node: Node) -> bool:
    return node.kind in CODE_KINDS and not node.is_test


def _is_code_or_requirement(node: Node) -> bool:
    return node.kind in CODE_KINDS or node.kind is NodeKind.REQUIREMENT


def _describe_kind(node: Node | None) -> str:
    if node is None:
        return "a file that is not a node"
    if node.is_test:
        return "a test"
    return f"a {node.kind.value}"
