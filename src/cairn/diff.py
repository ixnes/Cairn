"""What changed in intent between a git revision and the working tree, for `cairn diff`.

The graph at the revision is built the same way as the current one, from a temporary git worktree checked out at that
revision, so there is one way of reading files. The two graphs are then compared: requirements, pages, doc sections
and tests by their content, and tracked links by their ends and relation. Other code is not compared, because
`cairn diff` reports intent, and a code change shows up as a link added or removed, or later as a suspect.

Design: [[design/diff]]
"""

from __future__ import annotations

import difflib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from cairn.config import load_config
from cairn.graph import Graph, Link, build_graph
from cairn.model import Node, NodeKind
from cairn.repository import RepositoryError, list_files, read_files

# The groups `cairn diff` reports, in order, with the heading each is printed under.
GROUPS = (
    ("requirement", "Requirements"),
    ("page", "Pages"),
    ("section", "Doc sections"),
    ("test", "Tests"),
)


@dataclass(frozen=True)
class NodeChange:
    """A node that was added, removed or changed.

    Attributes:
        node_id: The node's ID.
        group: Which group it is reported in: "requirement", "page", "section" or "test".
        change: "added", "removed" or "changed".
        title: The node's title, from the working tree, or from the revision if it was removed.
        changed_lines: For a changed node, the lines that differ, each starting with "- " or "+ ".
    """

    node_id: str
    group: str
    change: str
    title: str
    changed_lines: tuple[str, ...] = ()


@dataclass
class IntentDiff:
    """Everything that changed in intent between two graphs."""

    nodes: list[NodeChange] = field(default_factory=list)
    links_added: list[Link] = field(default_factory=list)
    links_removed: list[Link] = field(default_factory=list)

    def is_empty(self) -> bool:
        """Return whether nothing changed."""
        return not (self.nodes or self.links_added or self.links_removed)


def graph_at_revision(root: Path, revision: str) -> Graph:
    """Build the link graph of the repository as it was at a git revision.

    Args:
        root: The folder that holds `cairn.toml` in the working tree.
        revision: Anything git accepts as a commit: a branch, a tag, a hash, `HEAD~2`.

    Raises:
        RepositoryError: git cannot check out the revision.
        ConfigError: the revision has no valid `cairn.toml` where the working tree has one.
    """
    prefix = _git(root, "rev-parse", "--show-prefix").strip()
    checkout = Path(tempfile.mkdtemp(prefix="cairn-diff-"))
    try:
        _git(root, "worktree", "add", "--detach", "--quiet", str(checkout), revision)
        config_root = checkout / prefix
        config = load_config(config_root)
        return build_graph(config, read_files(config, list_files(config_root)))
    finally:
        _git(root, "worktree", "remove", "--force", str(checkout), check=False)
        shutil.rmtree(checkout, ignore_errors=True)


def compare(before: Graph, after: Graph) -> IntentDiff:
    """Return what changed in intent from `before` to `after`.

    That is the nodes added, removed or changed ([[REQ-QRY-020]]) and the tracked links added or removed
    ([[REQ-QRY-021]]).
    """
    diff = IntentDiff()
    for node_id in sorted(set(before.nodes) | set(after.nodes)):
        old = before.nodes.get(node_id)
        new = after.nodes.get(node_id)
        change = _compare_node(old, new)
        if change is not None:
            diff.nodes.append(change)

    before_links = {_link_key(link): link for link in before.links}
    after_links = {_link_key(link): link for link in after.links}
    diff.links_added = [after_links[key] for key in sorted(set(after_links) - set(before_links))]
    diff.links_removed = [before_links[key] for key in sorted(set(before_links) - set(after_links))]
    return diff


def format_diff(diff: IntentDiff, revision: str) -> str:
    """Return the diff as text, grouped by kind of node, then links."""
    if diff.is_empty():
        return f"No changes in intent since {revision}."

    lines = [f"Changes in intent since {revision}:"]
    for group, heading in GROUPS:
        changes = [change for change in diff.nodes if change.group == group]
        if not changes:
            continue
        lines.append("")
        lines.append(heading)
        for change in changes:
            lines.append(f"  {change.change:<8} {change.node_id}  {change.title}".rstrip())
            lines.extend(f"             {changed}" for changed in change.changed_lines)

    if diff.links_added or diff.links_removed:
        lines.append("")
        lines.append("Tracked links")
        for link in diff.links_added:
            lines.append(f"  added    {link.origin} {link.relation.value} {link.target}")
        for link in diff.links_removed:
            lines.append(f"  removed  {link.origin} {link.relation.value} {link.target}")
    return "\n".join(lines)


def _compare_node(old: Node | None, new: Node | None) -> NodeChange | None:
    """Return how one node changed, with the lines that differ, or None if it did not or is not compared.

    Implements [[REQ-QRY-020]].
    """
    either = new or old
    assert either is not None
    group = _group_of(either)
    if group is None:
        return None
    if old is None:
        return NodeChange(either.id, group, "added", either.title)
    if new is None:
        return NodeChange(either.id, group, "removed", either.title)

    old_lines = _content_lines(old)
    new_lines = _content_lines(new)
    if old_lines == new_lines:
        return None
    return NodeChange(either.id, group, "changed", new.title, _changed_lines(old_lines, new_lines))


def _group_of(node: Node) -> str | None:
    """Return the group a node is reported in, or None for code that is not a test, which is not compared.

    Implements [[REQ-QRY-020]].
    """
    if node.kind is NodeKind.REQUIREMENT:
        return "requirement"
    if node.kind is NodeKind.PAGE:
        return "page"
    if node.kind is NodeKind.SECTION:
        return "section"
    if node.is_test:
        return "test"
    return None


def _content_lines(node: Node) -> list[str]:
    """Return the parts of a node that carry intent, as lines: title, fields, text and notes."""
    lines = [f"title: {node.title}"]
    lines.extend(f"{node_field.key}: {node_field.value}" for node_field in node.fields)
    lines.extend(node.text.splitlines())
    lines.extend(node.notes.splitlines())
    return [line for line in lines if line.strip()]


def _changed_lines(old_lines: list[str], new_lines: list[str]) -> tuple[str, ...]:
    changed = []
    for line in difflib.unified_diff(old_lines, new_lines, n=0, lineterm=""):
        if line.startswith(("---", "+++", "@@")):
            continue
        changed.append(f"{line[0]} {line[1:]}")
    return tuple(changed)


def _link_key(link: Link) -> tuple[str, str, str]:
    """Return what a link is compared by: its two ends and its relation, not where it is written ([[REQ-QRY-021]])."""
    first, second = sorted((link.origin, link.target))
    return (first, second, link.relation.value)


def _git(root: Path, *arguments: str, check: bool = True) -> str:
    command = ["git", *arguments]
    try:
        completed = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", check=check)
    except FileNotFoundError as error:
        raise RepositoryError("git is not installed or not on the PATH") from error
    except subprocess.CalledProcessError as error:
        raise RepositoryError(f"git {arguments[0]} failed: {error.stderr.strip()}") from error
    return completed.stdout
