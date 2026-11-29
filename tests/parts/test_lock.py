"""Tests for the lock file and the snapshot store."""

from pathlib import Path

from cairn.lock import (
    SNAPSHOT_FOLDER,
    Clearance,
    Lock,
    LockEntry,
    Withdrawal,
    read_lock,
    write_lock,
    write_snapshot,
)
from cairn.model import Relation


def entry(downstream: str, upstream: str, clearance: Clearance | None = None) -> LockEntry:
    return LockEntry(
        downstream=downstream,
        upstream=upstream,
        relation=Relation.IMPLEMENTS,
        upstream_fingerprint="aaa111",
        downstream_fingerprint="bbb222",
        reviewed_by="Reviewer <r@example.invalid>",
        reviewed_at="2026-11-22",
        clearance=clearance,
    )


CLEARANCE = Clearance(
    kind="no-impact",
    reason='still holds, "quoted" and\nsplit',
    cause="REQ-ACC-001",
    cause_fingerprint="ccc333",
    cleared_by="Owner <o@example.invalid>",
    cleared_at="2026-11-22",
    actor="Claude Code",
)


def test_the_lock_file_keeps_every_field_of_every_entry(tmp_path: Path) -> None:
    """Writing the lock file and reading it back gives the same entries, clearances included.

    Design: [[design/tracking#lock-file]]
    """
    lock = Lock()
    for written in (entry("src/a.py::f", "REQ-ACC-001", CLEARANCE), entry("src/b.py::g", "REQ-ACC-002")):
        lock.entries[written.key] = written

    write_lock(tmp_path, lock)

    assert read_lock(tmp_path).entries == lock.entries


def test_the_lock_file_is_sorted_and_written_the_same_way_every_time(tmp_path: Path) -> None:
    """Entries are sorted by downstream, upstream and relation, so the same lock always gives the same file.

    Design: [[design/tracking#lock-file]]
    """
    first, second = entry("src/b.py::g", "REQ-ACC-002"), entry("src/a.py::f", "REQ-ACC-001")
    lock = Lock({first.key: first, second.key: second})

    write_lock(tmp_path, lock)
    written_once = (tmp_path / "cairn.lock").read_text(encoding="utf-8")
    write_lock(tmp_path, read_lock(tmp_path))

    assert (tmp_path / "cairn.lock").read_text(encoding="utf-8") == written_once
    assert written_once.index("src/a.py::f") < written_once.index("src/b.py::g")


def test_snapshots_no_entry_mentions_are_deleted_when_the_lock_is_written(tmp_path: Path) -> None:
    """Writing the lock file keeps the snapshots its entries mention, clearances included, and deletes the rest.

    Design: [[design/tracking#snapshots]]
    """
    for fingerprint in ("aaa111", "bbb222", "ccc333", "old999"):
        write_snapshot(tmp_path, fingerprint, f"text of {fingerprint}")
    kept = entry("src/a.py::f", "REQ-ACC-001", CLEARANCE)

    write_lock(tmp_path, Lock({kept.key: kept}))

    remaining = sorted(path.name for path in (tmp_path / SNAPSHOT_FOLDER).iterdir())
    assert remaining == ["aaa111", "bbb222", "ccc333"]


def test_the_lock_file_keeps_each_accepted_withdrawal(tmp_path: Path) -> None:
    """An accepted withdrawal is written to the lock file with its reason and reviewer, and read back the same.

    Design: [[design/tracking#lock-file]]
    """
    withdrawal = Withdrawal(
        "REQ-ACC-001", "merged into the boundary rule", "Reviewer <r@example.invalid>", "2026-11-23"
    )
    lock = Lock(withdrawn={withdrawal.requirement: withdrawal})

    write_lock(tmp_path, lock)

    assert read_lock(tmp_path).withdrawn == lock.withdrawn
