"""The lock file and the snapshot store: what each tracked link looked like when it was last reviewed.

`cairn.lock` is TOML at the repository root, one `[[link]]` entry per reviewed link, sorted and always written the same
way, so that two branches touching different links touch different lines. Each fingerprint it mentions has a snapshot
in `.cairn/snapshots/`: the text of the node as written, named by the fingerprint. Snapshots no entry mentions are
deleted when the lock file is written; old ones stay in git history.

Design: [[design/tracking#lock-file]]
"""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cairn.model import Relation

LOCK_FILE = "cairn.lock"
SNAPSHOT_FOLDER = ".cairn/snapshots"

LockKey = tuple[str, str, Relation]
"""A link's identity in the lock file: its downstream node, its upstream node and its relation."""


class LockError(Exception):
    """`cairn.lock` cannot be read."""


@dataclass
class Clearance:
    """A clearance waiting for review.

    Attributes:
        kind: `updated`, `no-impact`, `deferred`, or `intended` for a link-set event.
        reason: Why the link still holds, or what was changed.
        cause: The node whose change made the link suspect, or the upstream node of a link-set event.
        cause_fingerprint: The cause's fingerprint when the clearance was made; if the cause has changed since, the
            clearance is stale ([[REQ-CLR-007]]).
        cleared_by: The git identity of the person responsible for the clearance.
        cleared_at: The date it was cleared, as `YYYY-MM-DD`.
        actor: Who did the clearing when it was not that person, such as a coding agent; empty otherwise
            ([[REQ-CLR-008]]).
    """

    kind: str
    reason: str
    cause: str
    cause_fingerprint: str
    cleared_by: str
    cleared_at: str
    actor: str = ""

    def who(self) -> str:
        """Return who cleared it, as cairn shows it: "Claude Code for Erik Lampe <...>", or just the person."""
        if self.actor:
            return f"{self.actor} for {self.cleared_by}"
        return self.cleared_by


@dataclass
class LockEntry:
    """A reviewed link, as `cairn.lock` records it ([[REQ-LCK-001]]).

    Attributes:
        downstream: The downstream node's ID.
        upstream: The upstream node's ID.
        relation: The link's relation.
        upstream_fingerprint: The upstream node's fingerprint at the last review, if a rule watches that end.
        downstream_fingerprint: The downstream node's fingerprint at the last review, if a rule watches that end.
        reviewed_by: Who last reviewed the link.
        reviewed_at: The date of the last review.
        note: The reviewer's note, if any.
        clearance: A clearance waiting for review, if any.
        rejection: The note of the last rejected clearance, until the link is cleared again.
    """

    downstream: str
    upstream: str
    relation: Relation
    upstream_fingerprint: str | None
    downstream_fingerprint: str | None
    reviewed_by: str
    reviewed_at: str
    note: str = ""
    clearance: Clearance | None = None
    rejection: str = ""

    @property
    def key(self) -> LockKey:
        """The entry's downstream end, upstream end and relation, which identify its link."""
        return (self.downstream, self.upstream, self.relation)

    def fingerprints(self) -> list[str]:
        """Return every fingerprint the entry mentions, so their snapshots are kept."""
        found = [self.upstream_fingerprint, self.downstream_fingerprint]
        if self.clearance is not None:
            found.append(self.clearance.cause_fingerprint)
        return [value for value in found if value]


@dataclass
class Withdrawal:
    """A requirement's withdrawal, as accepted by a reviewer ([[REQ-LST-003]]).

    Attributes:
        requirement: The withdrawn requirement's ID.
        reason: The reason its `withdrawn:` field gave when the withdrawal was accepted.
        reviewed_by: Who accepted the withdrawal.
        reviewed_at: The date it was accepted.
    """

    requirement: str
    reason: str
    reviewed_by: str
    reviewed_at: str


@dataclass
class Lock:
    """The lock file's entries, by key, and the withdrawals that have been accepted, by requirement."""

    entries: dict[LockKey, LockEntry] = field(default_factory=dict)
    withdrawn: dict[str, Withdrawal] = field(default_factory=dict)


def read_lock(root: Path) -> Lock:
    """Read `cairn.lock` from the repository root. A missing file is an empty lock.

    Raises:
        LockError: The file is not valid TOML or an entry is missing a key.
    """
    path = root / LOCK_FILE
    if not path.exists():
        return Lock()
    try:
        raw = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise LockError(f"{path} is not valid TOML: {error}") from error

    lock = Lock()
    for item in raw.get("link", []):
        try:
            entry = _entry_from_toml(item)
        except (KeyError, ValueError) as error:
            raise LockError(f"{path} has an entry that cannot be read: {error}") from error
        lock.entries[entry.key] = entry
    for item in raw.get("withdrawn", []):
        try:
            withdrawal = Withdrawal(item["requirement"], item["reason"], item["reviewed_by"], item["reviewed_at"])
        except KeyError as error:
            raise LockError(f"{path} has a withdrawal that cannot be read: {error}") from error
        lock.withdrawn[withdrawal.requirement] = withdrawal
    return lock


def write_lock(root: Path, lock: Lock) -> None:
    """Write `cairn.lock`, sorted by downstream, upstream and relation, and delete snapshots no entry mentions.

    Implements [[REQ-LCK-002]].

    Side effect: writes `cairn.lock` and removes files from `.cairn/snapshots/`.
    """
    lines = ["# Written by cairn: the reviewed state of every tracked link. Do not edit by hand.", ""]
    for key in sorted(lock.entries):
        lines.extend(_entry_to_toml(lock.entries[key]))
        lines.append("")
    for requirement in sorted(lock.withdrawn):
        withdrawal = lock.withdrawn[requirement]
        lines.extend(
            [
                "[[withdrawn]]",
                f"requirement = {_toml_string(withdrawal.requirement)}",
                f"reason = {_toml_string(withdrawal.reason)}",
                f"reviewed_by = {_toml_string(withdrawal.reviewed_by)}",
                f"reviewed_at = {_toml_string(withdrawal.reviewed_at)}",
                "",
            ]
        )
    (root / LOCK_FILE).write_text("\n".join(lines), encoding="utf-8", newline="\n")
    _prune_snapshots(root, lock)


def write_snapshot(root: Path, fingerprint: str, text: str) -> None:
    """Keep the text behind a fingerprint, unless it is already kept.

    Implements [[REQ-LCK-003]].

    Side effect: writes a file in `.cairn/snapshots/`.
    """
    folder = root / SNAPSHOT_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / fingerprint
    if not path.exists():
        path.write_text(text, encoding="utf-8", newline="\n")


def read_snapshot(root: Path, fingerprint: str | None) -> str | None:
    """Return the text kept for a fingerprint, or None if there is none."""
    if not fingerprint:
        return None
    path = root / SNAPSHOT_FOLDER / fingerprint
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def _prune_snapshots(root: Path, lock: Lock) -> None:
    folder = root / SNAPSHOT_FOLDER
    if not folder.exists():
        return
    mentioned = {fingerprint for entry in lock.entries.values() for fingerprint in entry.fingerprints()}
    for path in folder.iterdir():
        if path.is_file() and path.name not in mentioned:
            path.unlink()


def _entry_from_toml(item: dict[str, Any]) -> LockEntry:
    clearance = None
    if "clearance" in item:
        raw = item["clearance"]
        clearance = Clearance(
            kind=raw["kind"],
            reason=raw["reason"],
            cause=raw["cause"],
            cause_fingerprint=raw["cause_fingerprint"],
            cleared_by=raw["cleared_by"],
            cleared_at=raw["cleared_at"],
            actor=raw.get("actor", ""),
        )
    return LockEntry(
        downstream=item["downstream"],
        upstream=item["upstream"],
        relation=Relation(item["relation"]),
        upstream_fingerprint=item.get("upstream_fingerprint"),
        downstream_fingerprint=item.get("downstream_fingerprint"),
        reviewed_by=item["reviewed_by"],
        reviewed_at=item["reviewed_at"],
        note=item.get("note", ""),
        clearance=clearance,
        rejection=item.get("rejection", ""),
    )


def _entry_to_toml(entry: LockEntry) -> list[str]:
    """Return one entry as TOML lines, its keys always in the same order ([[REQ-LCK-001]], [[REQ-LCK-002]])."""
    lines = [
        "[[link]]",
        f"downstream = {_toml_string(entry.downstream)}",
        f"upstream = {_toml_string(entry.upstream)}",
        f"relation = {_toml_string(entry.relation.value)}",
    ]
    if entry.upstream_fingerprint:
        lines.append(f"upstream_fingerprint = {_toml_string(entry.upstream_fingerprint)}")
    if entry.downstream_fingerprint:
        lines.append(f"downstream_fingerprint = {_toml_string(entry.downstream_fingerprint)}")
    lines.append(f"reviewed_by = {_toml_string(entry.reviewed_by)}")
    lines.append(f"reviewed_at = {_toml_string(entry.reviewed_at)}")
    if entry.note:
        lines.append(f"note = {_toml_string(entry.note)}")
    if entry.rejection:
        lines.append(f"rejection = {_toml_string(entry.rejection)}")
    if entry.clearance is not None:
        clearance = entry.clearance
        lines.extend(
            [
                "[link.clearance]",
                f"kind = {_toml_string(clearance.kind)}",
                f"reason = {_toml_string(clearance.reason)}",
                f"cause = {_toml_string(clearance.cause)}",
                f"cause_fingerprint = {_toml_string(clearance.cause_fingerprint)}",
                f"cleared_by = {_toml_string(clearance.cleared_by)}",
                f"cleared_at = {_toml_string(clearance.cleared_at)}",
            ]
        )
        if clearance.actor:
            lines.append(f"actor = {_toml_string(clearance.actor)}")
    return lines


def _toml_string(value: str) -> str:
    """Return a TOML basic string. JSON's string escapes are a subset of TOML's, so JSON's quoting is valid TOML."""
    return json.dumps(value, ensure_ascii=False)
