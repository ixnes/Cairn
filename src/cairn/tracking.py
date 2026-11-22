"""Tracking: comparing the link graph with the lock file, and clearing, accepting and rejecting what differs.

Every tracked link is compared with its entry in the lock file. A link with no entry is **added**; an entry with no
link is **removed**, or, paired with an added link, a **relation changed** or **moved** event. A link whose watched end
changed since its last review is **suspect** or **warned**, as the rules say. Each of these is a review item; its state
says what it waits for: a clearance, a new clearance (stale), nothing while deferred, or a review.

The CLI and the editor's review panel both call these functions; neither holds review logic of its own.

Design: [[design/tracking]]
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from cairn.graph import Graph, Link
from cairn.lock import Clearance, Lock, LockEntry, LockKey, read_snapshot, write_snapshot
from cairn.model import NodeKind, Relation
from cairn.rules import End, Level, Rule, level_for, upstream_is_origin

CLEARANCE_KINDS = ("updated", "no-impact", "deferred")
DOC_KINDS = (NodeKind.PAGE, NodeKind.SECTION)


class TrackingError(Exception):
    """An operation cannot be done: an unknown link, a clearance that is not allowed, a reason that is too short."""


class ItemKind(StrEnum):
    """Why a link waits for someone."""

    ADDED = "added"
    SUSPECT = "suspect"
    WARNED = "warned"
    REMOVED = "removed"
    RELATION_CHANGED = "relation changed"
    MOVED = "moved"


class ItemState(StrEnum):
    """What a review item waits for."""

    NEEDS_CLEARANCE = "needs clearance"
    STALE = "stale"
    DEFERRED = "deferred"
    READY = "ready for review"


@dataclass(frozen=True)
class TrackedLink:
    """A link in the graph, named by its ends as the lock file names them."""

    downstream: str
    upstream: str
    relation: Relation

    @property
    def key(self) -> LockKey:
        """The link's downstream end, upstream end and relation, as the lock file keys it."""
        return (self.downstream, self.upstream, self.relation)

    def __str__(self) -> str:
        """Return the link as `downstream relation upstream`."""
        return f"{self.downstream} {self.relation.value} {self.upstream}"


@dataclass(frozen=True)
class Change:
    """A watched end of a link that changed since the link's last review.

    It keeps the end and the rule's level, so `cairn explain` can name the rule that fired ([[REQ-RUL-005]]).

    Attributes:
        node_id: The node that changed.
        end: Which end of the link it is.
        level: What the rule for that end says the change does.
        recorded: Its fingerprint at the last review, or None if none was recorded.
        current: Its fingerprint now.
    """

    node_id: str
    end: End
    level: Level
    recorded: str | None
    current: str


@dataclass(frozen=True)
class ReviewItem:
    """A link that waits for someone, and why.

    Attributes:
        kind: Why it waits.
        state: What it waits for.
        cause: The node it is grouped under ([[REQ-CLR-006]]): the end whose change made it suspect or warned, or, for
            a link-set event, the link's upstream end.
        link: The link as it is now, or None for a removed link.
        entry: The link's entry in the lock file, or None for an added link. For a relation changed or moved event, it
            is the old link's entry, which carries the event's clearance.
        changes: For a suspect or warned link, the watched ends that changed.
    """

    kind: ItemKind
    state: ItemState
    cause: str
    link: TrackedLink | None
    entry: LockEntry | None
    changes: tuple[Change, ...] = ()

    @property
    def clearance(self) -> Clearance | None:
        """The clearance waiting for review, if any."""
        if self.entry is None:
            return None
        return self.entry.clearance

    @property
    def relation(self) -> Relation:
        """The link's relation as it is now, or as it was for a removed link."""
        return _ends_of(self)[2]

    def describe(self) -> str:
        """Return the link the item is about, as `downstream relation upstream`."""
        if self.link is not None:
            return str(self.link)
        assert self.entry is not None
        return f"{self.entry.downstream} {self.entry.relation.value} {self.entry.upstream}"


@dataclass(frozen=True)
class TextChange:
    """What one node looked like at the last review, and what the reviewer is asked to accept.

    Attributes:
        node_id: The node.
        before: Its text at the last review, or None if no snapshot was kept.
        after: Its text as cleared, or as it is now when there is no clearance.
    """

    node_id: str
    before: str | None
    after: str


def tracked(graph: Graph, link: Link) -> TrackedLink:
    """Return a graph link named by its downstream and upstream ends ([[REQ-RUL-002]])."""
    origin = graph.nodes[link.origin]
    target = graph.nodes[link.target]
    origin_is_doc = origin.kind in DOC_KINDS
    if upstream_is_origin(link.relation, origin.kind, target.kind, origin_is_doc):
        return TrackedLink(downstream=link.target, upstream=link.origin, relation=link.relation)
    return TrackedLink(downstream=link.origin, upstream=link.target, relation=link.relation)


def assess(graph: Graph, lock: Lock, rules: tuple[Rule, ...]) -> list[ReviewItem]:
    """Return every link that waits for someone, by comparing the graph with the lock file.

    These are what `status` returns ([[REQ-QRY-012]]): suspect and warned links, link-set events ([[REQ-LST-001]]) and
    clearances that wait for review.
    """
    current = {tracked(graph, link).key: tracked(graph, link) for link in graph.links}
    items: list[ReviewItem] = []
    added: list[TrackedLink] = []
    for key, link in sorted(current.items()):
        entry = lock.entries.get(key)
        if entry is None:
            added.append(link)
            continue
        item = _changed_item(graph, rules, link, entry)
        if item is not None:
            items.append(item)

    removed = [entry for key, entry in sorted(lock.entries.items()) if key not in current]
    items.extend(_link_set_events(graph, added, removed))
    return items


def clear(root: Path, graph: Graph, item: ReviewItem, kind: str, reason: str, who: str, today: str) -> None:
    """Clear a suspect link or a link-set event.

    Records the kind, the reason, the cause and who cleared it ([[REQ-CLR-001]]), and the version of the cause it was
    cleared against, so a later change to the cause makes the clearance stale ([[REQ-CLR-007]]). An empty or one-word
    reason is refused ([[REQ-CLR-002]]).

    Side effect: changes the item's lock entry and writes a snapshot of the cause. The caller writes the lock file.

    Raises:
        TrackingError: The item does not take a clearance, the kind is unknown, or the reason is too short.
    """
    if item.kind in (ItemKind.ADDED, ItemKind.WARNED):
        raise TrackingError(f"{item.describe()} is {item.kind.value}: review it directly, it needs no clearance")
    if kind not in CLEARANCE_KINDS:
        raise TrackingError(f"unknown clearance kind {kind!r}; use one of: {', '.join(CLEARANCE_KINDS)}")
    if len(reason.split()) < 2:
        raise TrackingError("a reason must say why in more than one word")
    assert item.entry is not None

    cause_node = graph.nodes.get(item.cause)
    cause_fingerprint = cause_node.fingerprint if cause_node is not None else ""
    if cause_node is not None:
        write_snapshot(root, cause_fingerprint, cause_node.source_text)
    item.entry.clearance = Clearance(
        kind=kind,
        reason=reason,
        cause=item.cause,
        cause_fingerprint=cause_fingerprint,
        cleared_by=who,
        cleared_at=today,
    )
    item.entry.rejection = ""


def accept(
    root: Path,
    graph: Graph,
    lock: Lock,
    rules: tuple[Rule, ...],
    item: ReviewItem,
    who: str,
    today: str,
    note: str = "",
) -> None:
    """Accept an item that is ready for review: record the link as reviewed as it is now, or forget a removed link.

    Implements the accept verdict of [[REQ-CLR-004]]: it records the reviewer and the current fingerprints and
    snapshots.

    Side effect: changes the lock and writes snapshots of the fingerprints it records. The caller writes the lock file.

    Raises:
        TrackingError: The item is not ready for review.
    """
    if item.state is not ItemState.READY:
        raise TrackingError(f"{item.describe()} is not ready for review: it is {item.state.value}")

    if item.entry is not None and (item.link is None or item.entry.key != item.link.key):
        del lock.entries[item.entry.key]
    if item.link is None:
        return

    fingerprints: dict[End, str | None] = {}
    for end, node_id in ((End.UPSTREAM, item.link.upstream), (End.DOWNSTREAM, item.link.downstream)):
        if level_for(rules, item.link.relation, end) is Level.NONE:
            fingerprints[end] = None
            continue
        node = graph.nodes[node_id]
        write_snapshot(root, node.fingerprint, node.source_text)
        fingerprints[end] = node.fingerprint

    lock.entries[item.link.key] = LockEntry(
        downstream=item.link.downstream,
        upstream=item.link.upstream,
        relation=item.link.relation,
        upstream_fingerprint=fingerprints[End.UPSTREAM],
        downstream_fingerprint=fingerprints[End.DOWNSTREAM],
        reviewed_by=who,
        reviewed_at=today,
        note=note,
    )


def reject(item: ReviewItem, who: str, today: str, note: str) -> None:
    """Reject a clearance: the link goes back to needing one, with the reviewer's note.

    Implements the reject verdict of [[REQ-CLR-004]].

    Side effect: changes the item's lock entry. The caller writes the lock file.

    Raises:
        TrackingError: The item has no clearance to reject, it is not ready for review, or the note is empty.
    """
    if item.clearance is None:
        raise TrackingError(f"{item.describe()} has no clearance to reject; fix the link instead")
    if item.state is not ItemState.READY:
        raise TrackingError(f"{item.describe()} is not ready for review: it is {item.state.value}")
    if not note.strip():
        raise TrackingError("a rejection needs a note saying what is wrong")
    assert item.entry is not None
    item.entry.clearance = None
    item.entry.rejection = f"{note.strip()} ({who}, {today})"


def text_changes(root: Path, graph: Graph, item: ReviewItem) -> list[TextChange]:
    """Return each changed end of a suspect or warned link, with its text at the last review and now.

    The second text is the one to accept ([[REQ-CLR-005]]). Other items have no text change; their ends are shown as
    they are.
    """
    changes = []
    for change in item.changes:
        node = graph.nodes.get(change.node_id)
        after = node.source_text if node is not None else ""
        clearance = item.clearance
        if clearance is not None and clearance.cause == change.node_id:
            after = read_snapshot(root, clearance.cause_fingerprint) or after
        changes.append(TextChange(change.node_id, read_snapshot(root, change.recorded), after))
    return changes


def impact(graph: Graph, rules: tuple[Rule, ...], node_id: str) -> list[tuple[TrackedLink, Level]]:
    """Return the links that would become suspect or warned if a node changed ([[REQ-QRY-011]])."""
    affected = []
    for link in graph.links_of(node_id):
        named = tracked(graph, link)
        end = End.UPSTREAM if named.upstream == node_id else End.DOWNSTREAM
        level = level_for(rules, named.relation, end)
        if level is not Level.NONE:
            affected.append((named, level))
    return sorted(affected, key=lambda pair: (pair[1].value, str(pair[0])))


def find_item(items: list[ReviewItem], first: str, second: str, relation: str | None = None) -> ReviewItem:
    """Return the item for the link between two nodes, given in either order.

    Raises:
        TrackingError: No item, or more than one, matches.
    """
    matches = []
    for item in items:
        ends = _ends_of(item)
        if {first, second} != {ends[0], ends[1]}:
            continue
        if relation is not None and ends[2].value != relation:
            continue
        matches.append(item)
    if not matches:
        raise TrackingError(f"nothing waits for review between {first!r} and {second!r}")
    if len(matches) > 1:
        relations = ", ".join(_ends_of(item)[2].value for item in matches)
        raise TrackingError(f"more than one link between them ({relations}); name the relation")
    return matches[0]


def git_identity(root: Path) -> str:
    """Return the git identity of whoever runs cairn, as `Name <email>`.

    Clearances and reviews are recorded with it ([[REQ-CLR-001]], [[REQ-CLR-004]]).

    Raises:
        TrackingError: git has no user name or email configured.
    """
    name = _git_config(root, "user.name")
    email = _git_config(root, "user.email")
    if not name or not email:
        raise TrackingError("git has no user.name or user.email; cairn records who clears and reviews")
    return f"{name} <{email}>"


def _changed_item(graph: Graph, rules: tuple[Rule, ...], link: TrackedLink, entry: LockEntry) -> ReviewItem | None:
    """Return a suspect or warned item if an end the link's rules watch changed since its last review, or None.

    Only the link's own ends are compared, so a suspect link never makes another suspect ([[REQ-RUL-004]]).
    """
    changes = []
    ends = (
        (End.UPSTREAM, link.upstream, entry.upstream_fingerprint),
        (End.DOWNSTREAM, link.downstream, entry.downstream_fingerprint),
    )
    for end, node_id, recorded in ends:
        level = level_for(rules, link.relation, end)
        current = graph.nodes[node_id].fingerprint
        if level is not Level.NONE and recorded != current:
            changes.append(Change(node_id, end, level, recorded, current))
    if not changes:
        return None

    suspect = [change for change in changes if change.level is Level.SUSPECT]
    if not suspect:
        return ReviewItem(ItemKind.WARNED, ItemState.READY, changes[0].node_id, link, entry, tuple(changes))
    cause = suspect[0].node_id
    state = _clearance_state(graph, entry, cause)
    return ReviewItem(ItemKind.SUSPECT, state, cause, link, entry, tuple(changes))


def _link_set_events(graph: Graph, added: list[TrackedLink], removed: list[LockEntry]) -> list[ReviewItem]:
    """Return link-set events, pairing a removed and an added link into one relation changed or moved event.

    Implements [[REQ-LST-001]].
    """
    events = []
    unpaired_added = list(added)
    for entry in removed:
        partner, kind = _partner_of(entry, unpaired_added)
        if partner is not None:
            unpaired_added.remove(partner)
            state = _clearance_state(graph, entry, partner.upstream)
            events.append(ReviewItem(kind, state, partner.upstream, partner, entry))
        else:
            state = _clearance_state(graph, entry, entry.upstream)
            events.append(ReviewItem(ItemKind.REMOVED, state, entry.upstream, None, entry))
    for link in unpaired_added:
        events.append(ReviewItem(ItemKind.ADDED, ItemState.READY, link.upstream, link, None))
    return events


def _partner_of(entry: LockEntry, added: list[TrackedLink]) -> tuple[TrackedLink | None, ItemKind]:
    """Return the added link that a removed one pairs with, and the event the pair is.

    The same two ends is a relation changed event; the same upstream end and relation is a moved event
    ([[REQ-LST-002]]).
    """
    for link in added:
        if (link.downstream, link.upstream) == (entry.downstream, entry.upstream):
            return link, ItemKind.RELATION_CHANGED
    for link in added:
        if (link.upstream, link.relation) == (entry.upstream, entry.relation):
            return link, ItemKind.MOVED
    return None, ItemKind.REMOVED


def _clearance_state(graph: Graph, entry: LockEntry, cause: str) -> ItemState:
    """Return what a link waits for, given its clearance.

    A clearance made against an older version of the cause is stale ([[REQ-CLR-007]]), and a link cleared as
    `deferred` is not ready for review ([[REQ-CLR-003]]).
    """
    clearance = entry.clearance
    if clearance is None:
        return ItemState.NEEDS_CLEARANCE
    cause_node = graph.nodes.get(cause)
    cause_now = cause_node.fingerprint if cause_node is not None else ""
    if clearance.cause_fingerprint != cause_now:
        return ItemState.STALE
    if clearance.kind == "deferred":
        return ItemState.DEFERRED
    return ItemState.READY


def _ends_of(item: ReviewItem) -> tuple[str, str, Relation]:
    if item.link is not None:
        return (item.link.downstream, item.link.upstream, item.link.relation)
    assert item.entry is not None
    return (item.entry.downstream, item.entry.upstream, item.entry.relation)


def _git_config(root: Path, key: str) -> str:
    try:
        completed = subprocess.run(
            ["git", "config", key], cwd=root, capture_output=True, text=True, encoding="utf-8", check=False
        )
    except FileNotFoundError as error:
        raise TrackingError("git is not installed or not on the PATH") from error
    return completed.stdout.strip()
