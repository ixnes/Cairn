"""Tests for tracking: what waits for a clearance or a review, and what clearing, accepting and rejecting do."""

from pathlib import Path

import pytest

from cairn.graph import Graph
from cairn.lock import Lock
from cairn.model import Relation
from cairn.report import format_explain, format_impact, format_review, format_status
from cairn.rules import DEFAULT_RULES
from cairn.tracking import (
    ItemKind,
    ItemState,
    ReviewItem,
    TrackingError,
    accept,
    assess,
    clear,
    find_item,
    find_withdrawal,
    reject,
    text_changes,
)
from support import graph_of

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]

The boundary passes.
"""

DESIGN = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-001]]

Two tolerances are computed.
"""

CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value


def helper():
    return 1
'''

TEST = '''\
def test_boundary_passes():
    """The boundary passes. [[REQ-ACC-002]]"""
    assert True
'''

WHO = "Reviewer <reviewer@example.invalid>"
TODAY = "2026-11-22"


def build() -> dict[str, str]:
    return {
        "docs/spec/accuracy.md": SPEC,
        "docs/design.md": DESIGN,
        "src/accuracy.py": CODE,
        "tests/test_accuracy.py": TEST,
    }


def reviewed(root: Path) -> Lock:
    """Return a lock in which every link of `build()` has been reviewed."""
    graph = graph_of(build())
    lock = Lock()
    for item in assess(graph, lock, DEFAULT_RULES):
        accept(root, graph, lock, DEFAULT_RULES, item, WHO, TODAY)
    return lock


def items_after(files: dict[str, str], lock: Lock) -> tuple[Graph, list[ReviewItem]]:
    graph = graph_of(files)
    return graph, assess(graph, lock, DEFAULT_RULES)


def with_spec(old: str, new: str) -> dict[str, str]:
    files = build()
    files["docs/spec/accuracy.md"] = SPEC.replace(old, new)
    return files


def test_on_the_first_run_every_link_is_added_and_ready_for_review() -> None:
    """With no lock file, every tracked link is an added link, ready to be reviewed directly, grouped under its
    upstream end.

    Design: [[design/tracking#states]]
    """
    _, items = items_after(build(), Lock())

    assert {(item.kind, item.state) for item in items} == {(ItemKind.ADDED, ItemState.READY)}
    assert sorted(item.cause for item in items) == ["REQ-ACC-001", "REQ-ACC-001", "REQ-ACC-001", "REQ-ACC-002"]


def test_accepting_records_the_watched_fingerprints_and_quiets_the_link(tmp_path: Path) -> None:
    """Accepting a link records the fingerprints its rules watch, keeps their snapshots, and leaves nothing waiting.

    Design: [[design/tracking#states]]
    """
    lock = reviewed(tmp_path)

    _, items = items_after(build(), lock)
    implements = lock.entries[("src/accuracy.py::within_tolerance", "REQ-ACC-001", Relation.IMPLEMENTS)]
    assert items == []
    assert implements.upstream_fingerprint and implements.downstream_fingerprint
    assert (tmp_path / ".cairn/snapshots" / implements.upstream_fingerprint).exists()


def test_a_changed_requirement_makes_the_links_it_governs_suspect(tmp_path: Path) -> None:
    """When a requirement's statement changes, the links upstream of which it sits become suspect, caused by it.

    Design: [[design/tracking#rules]]
    """
    lock = reviewed(tmp_path)

    _, items = items_after(with_spec("larger", "smaller"), lock)

    assert {(item.describe(), item.kind, item.cause) for item in items} == {
        ("src/accuracy.py::within_tolerance implements REQ-ACC-001", ItemKind.SUSPECT, "REQ-ACC-001"),
        ("REQ-ACC-002 refines REQ-ACC-001", ItemKind.SUSPECT, "REQ-ACC-001"),
        ("design#tolerances explains REQ-ACC-001", ItemKind.SUSPECT, "REQ-ACC-001"),
    }


def test_suspicion_goes_one_hop(tmp_path: Path) -> None:
    """A suspect link does not make others suspect: the test of a refining requirement stays quiet when only the
    refined requirement changed.

    Design: [[design/tracking#rules]]
    """
    lock = reviewed(tmp_path)

    _, items = items_after(with_spec("larger", "smaller"), lock)

    assert all("test_boundary_passes" not in item.describe() for item in items)


def test_a_change_to_implementing_code_only_warns_and_is_reviewed_directly(tmp_path: Path) -> None:
    """Changing code that implements a requirement makes its link warned, ready for review without a clearance.

    Design: [[design/tracking#rules]]
    """
    lock = reviewed(tmp_path)
    files = build()
    files["src/accuracy.py"] = CODE.replace("return value", "return abs(value)")

    _, items = items_after(files, lock)

    assert [(item.kind, item.state, item.cause) for item in items] == [
        (ItemKind.WARNED, ItemState.READY, "src/accuracy.py::within_tolerance")
    ]


def test_a_changed_test_makes_its_link_suspect(tmp_path: Path) -> None:
    """Changing a test makes its `tests` link suspect, because a quietly weakened test is a common failure.

    Design: [[design/tracking#rules]]
    """
    lock = reviewed(tmp_path)
    files = build()
    files["tests/test_accuracy.py"] = TEST.replace("assert True", "pass")

    _, items = items_after(files, lock)

    assert [(item.kind, item.cause) for item in items] == [
        (ItemKind.SUSPECT, "tests/test_accuracy.py::test_boundary_passes")
    ]


def test_a_suspect_link_needs_a_clearance_before_it_can_be_accepted(tmp_path: Path) -> None:
    """A suspect link cannot be accepted until someone has cleared it.

    Design: [[design/tracking#states]]
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(with_spec("larger", "smaller"), lock)
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    assert item.state is ItemState.NEEDS_CLEARANCE
    with pytest.raises(TrackingError, match="needs a clearance first"):
        accept(tmp_path, graph, lock, DEFAULT_RULES, item, WHO, TODAY)


def test_a_clearance_with_a_one_word_reason_is_refused(tmp_path: Path) -> None:
    """A reason must say why in more than one word.

    Internal: tested through the command line in `tests/requirements/test_clearance_and_review.py`; this checks the
    error `clear` raises.
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(with_spec("larger", "smaller"), lock)
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    with pytest.raises(TrackingError, match="more than one word"):
        clear(tmp_path, graph, item, "no-impact", "fine", WHO, TODAY)


def test_an_added_link_takes_no_clearance(tmp_path: Path) -> None:
    """An added link is reviewed directly; clearing it is refused.

    Design: [[design/tracking#states]]
    """
    graph, items = items_after(build(), Lock())
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    with pytest.raises(TrackingError, match="review it directly"):
        clear(tmp_path, graph, item, "no-impact", "it is fine as written", WHO, TODAY)


def test_a_cleared_link_is_ready_for_review_and_accepting_it_quiets_it(tmp_path: Path) -> None:
    """After a clearance, the link is ready for review; accepting it records the new version as reviewed.

    Design: [[design/tracking#states]]
    """
    lock = reviewed(tmp_path)
    changed = with_spec("larger", "smaller")
    graph, items = items_after(changed, lock)
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    clear(tmp_path, graph, item, "updated", "the code now applies the smaller tolerance", WHO, TODAY)
    ready = find_item(assess(graph, lock, DEFAULT_RULES), "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    accept(tmp_path, graph, lock, DEFAULT_RULES, ready, WHO, TODAY)

    assert ready.state is ItemState.READY
    remaining = [each.describe() for each in assess(graph, lock, DEFAULT_RULES)]
    assert "src/accuracy.py::within_tolerance implements REQ-ACC-001" not in remaining


def test_a_deferred_link_stays_suspect_and_cannot_be_accepted(tmp_path: Path) -> None:
    """A link cleared as deferred is still reported, with its clearance, and is not offered for review.

    Design: [[design/tracking#states]]
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(with_spec("larger", "smaller"), lock)
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    clear(tmp_path, graph, item, "deferred", "fixed with the tolerance rework next sprint", WHO, TODAY)
    deferred = find_item(assess(graph, lock, DEFAULT_RULES), "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    assert (deferred.kind, deferred.state) == (ItemKind.SUSPECT, ItemState.DEFERRED)
    with pytest.raises(TrackingError, match="deferred"):
        accept(tmp_path, graph, lock, DEFAULT_RULES, deferred, WHO, TODAY)


def test_a_clearance_of_an_older_version_is_stale(tmp_path: Path) -> None:
    """If the cause changes again after a clearance, the clearance is stale and the link needs a new one.

    Design: [[design/tracking#states]]
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(with_spec("larger", "smaller"), lock)
    clear(
        tmp_path,
        graph,
        find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance"),
        "updated",
        "the code now applies the smaller tolerance",
        WHO,
        TODAY,
    )

    graph, items = items_after(with_spec("larger", "smallest"), lock)
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    assert item.state is ItemState.STALE
    with pytest.raises(TrackingError, match="stale"):
        accept(tmp_path, graph, lock, DEFAULT_RULES, item, WHO, TODAY)


def test_rejecting_a_clearance_returns_the_link_to_needing_one_with_the_note(tmp_path: Path) -> None:
    """Rejecting a clearance removes it and keeps the reviewer's note, so the link needs a new clearance.

    Design: [[design/tracking#states]]
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(with_spec("larger", "smaller"), lock)
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    clear(tmp_path, graph, item, "no-impact", "the larger one is still applied", WHO, TODAY)
    ready = find_item(assess(graph, lock, DEFAULT_RULES), "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    reject(ready, WHO, TODAY, "the code must apply the smaller one now")

    again = find_item(assess(graph, lock, DEFAULT_RULES), "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    assert again.state is ItemState.NEEDS_CLEARANCE
    assert again.entry is not None
    assert again.entry.rejection.startswith("the code must apply the smaller one now")


def test_review_shows_the_cause_as_reviewed_next_to_the_version_cleared(tmp_path: Path) -> None:
    """The reviewer sees the cause's text from the last review next to the text it was cleared against.

    Design: [[design/tracking#snapshots]]
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(with_spec("larger", "smaller"), lock)
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    clear(tmp_path, graph, item, "updated", "the code now applies the smaller tolerance", WHO, TODAY)

    (change,) = text_changes(tmp_path, graph, item)

    assert change.before is not None
    assert "Apply the larger tolerance." in change.before
    assert "Apply the smaller tolerance." in change.after


def test_review_shows_a_causes_change_once_for_all_its_links(tmp_path: Path) -> None:
    """When one cause makes several links suspect, review groups them under it and shows its change once.

    Internal: tested through the command line in `tests/requirements/test_clearance_and_review.py`; this checks the text
    `format_review` returns.
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(with_spec("larger", "smaller"), lock)
    for item in items:
        clear(tmp_path, graph, item, "no-impact", "the wording changed, not what is required", WHO, TODAY)

    text = format_review(tmp_path, graph, assess(graph, lock, DEFAULT_RULES))

    assert text.count("== REQ-ACC-001") == 1
    assert text.count("+Apply the smaller tolerance.") == 1
    assert text.count("suspect ") == 3


def test_a_removed_link_is_an_event_and_accepting_it_forgets_the_link(tmp_path: Path) -> None:
    """A reviewed link that is no longer written is a removed event; once cleared and accepted, it leaves the lock.

    Design: [[design/tracking#link-set]]
    """
    lock = reviewed(tmp_path)
    files = build()
    files["src/accuracy.py"] = CODE.replace(" against [[REQ-ACC-001]]", "")
    graph, items = items_after(files, lock)
    (item,) = items

    clear(tmp_path, graph, item, "updated", "the function no longer implements the rule", WHO, TODAY)
    cleared = find_item(assess(graph, lock, DEFAULT_RULES), "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    accept(tmp_path, graph, lock, DEFAULT_RULES, cleared, WHO, TODAY)

    assert item.kind is ItemKind.REMOVED
    assert assess(graph, lock, DEFAULT_RULES) == []


def test_a_link_moved_to_another_anchor_is_one_moved_event(tmp_path: Path) -> None:
    """A link removed from one anchor and added to another with the same target and relation is one moved event.

    Design: [[design/tracking#link-set]]
    """
    lock = reviewed(tmp_path)
    files = build()
    files["src/accuracy.py"] = CODE.replace(" against [[REQ-ACC-001]]", "").replace(
        "def helper():\n", 'def helper():\n    """Does the checking for [[REQ-ACC-001]]."""\n'
    )

    _, items = items_after(files, lock)

    assert [(item.kind, item.describe()) for item in items] == [
        (ItemKind.MOVED, "src/accuracy.py::helper implements REQ-ACC-001")
    ]


def test_impact_lists_what_a_change_to_a_node_would_make_suspect_or_warned() -> None:
    """Impact applies the rules to every link of a node, from that node's end.

    Internal: tested through the command line in `tests/requirements/test_impact_and_status.py`; this checks the text
    `format_impact` returns.
    """
    graph = graph_of(build())

    text = format_impact(graph, DEFAULT_RULES, "REQ-ACC-001")

    assert text.splitlines() == [
        "A change to REQ-ACC-001 would make 3 links suspect or warned:",
        "  suspect  REQ-ACC-002 refines REQ-ACC-001",
        "  suspect  design#tolerances explains REQ-ACC-001",
        "  suspect  src/accuracy.py::within_tolerance implements REQ-ACC-001",
    ]


def test_explain_names_the_end_that_changed_and_the_rule(tmp_path: Path) -> None:
    """Explain says which end changed, from which fingerprint to which, and the rule that made the link suspect.

    Internal: tested through the command line in `tests/requirements/test_rule_table.py`; this checks the text
    `format_explain` returns.
    """
    lock = reviewed(tmp_path)
    _, items = items_after(with_spec("larger", "smaller"), lock)

    text = format_explain(find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance"))

    assert "suspect, needs clearance; cause: REQ-ACC-001" in text
    assert "REQ-ACC-001 (upstream) changed:" in text
    assert "the rule for implements at the upstream end says suspect" in text


def test_status_lists_what_waits_by_state_then_by_cause(tmp_path: Path) -> None:
    """Status lists what needs a clearance before what is ready for review, each grouped under its cause.

    Internal: tested through the command line in `tests/requirements/test_impact_and_status.py`; this checks the text
    `format_status` returns.
    """
    lock = reviewed(tmp_path)
    files = with_spec("larger", "smaller")
    files["src/accuracy.py"] = CODE.replace("def helper():\n    return 1", "def helper():\n    return 2")
    files["src/accuracy.py"] += '\n\ndef extra():\n    """Also [[REQ-ACC-002]]."""\n'
    graph, items = items_after(files, lock)

    lines = format_status(graph, items).splitlines()

    assert lines[0] == "4 links wait for someone, under 2 causes (1 added, 3 suspect)."
    assert lines.index("Needs clearance (3):") < lines.index("Ready for review (1):")


def test_a_clearance_records_the_actor_and_shows_who_did_it_for_whom(tmp_path: Path) -> None:
    """A clearance made by an agent records the agent as the actor, and review shows it as done for the person.

    Internal: tested through the command line in `tests/requirements/test_clearance_and_review.py`; this checks the
    clearance and the review text directly.
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(with_spec("larger", "smaller"), lock)
    item = find_item(items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    clear(tmp_path, graph, item, "updated", "the code now applies the smaller tolerance", WHO, TODAY, "Claude Code")

    assert item.clearance is not None
    assert item.clearance.actor == "Claude Code"
    text = format_review(tmp_path, graph, assess(graph, lock, DEFAULT_RULES))
    assert f"cleared updated by Claude Code for {WHO}" in text


def test_intended_is_for_a_removed_link_not_a_suspect_one(tmp_path: Path) -> None:
    """A link removed on purpose can be cleared as intended; a suspect link cannot, since nothing was meant by it.

    Internal: tested through the command line in `tests/requirements/test_clearance_and_review.py`; this checks what
    `clear` accepts and refuses.
    """
    lock = reviewed(tmp_path)
    graph, suspect_items = items_after(with_spec("larger", "smaller"), lock)
    suspect = find_item(suspect_items, "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    files = build()
    files["src/accuracy.py"] = CODE.replace(" against [[REQ-ACC-001]]", "")
    removed_graph, (removed,) = items_after(files, lock)

    with pytest.raises(TrackingError, match="a suspect link is updated or no-impact"):
        clear(tmp_path, graph, suspect, "intended", "the wording changed on purpose", WHO, TODAY)
    clear(tmp_path, removed_graph, removed, "intended", "the function no longer implements the rule", WHO, TODAY)

    assert removed.clearance is not None
    assert removed.clearance.kind == "intended"


def withdrawn_tolerance_rule() -> dict[str, str]:
    """Return `build()` with REQ-ACC-001 withdrawn, and every link to it still written."""
    files = build()
    files["docs/spec/accuracy.md"] = SPEC.replace(
        "### Tolerance rule {#REQ-ACC-001}\n",
        "### Tolerance rule {#REQ-ACC-001}\nwithdrawn: merged into the boundary rule\n",
    )
    return files


def test_a_withdrawal_is_one_item_that_folds_in_the_reviewed_links_to_the_requirement(tmp_path: Path) -> None:
    """Withdrawing a requirement gives one withdrawn item, ready for review, with its reason and its reviewed links.

    Design: [[design/tracking#withdrawn]]
    """
    lock = reviewed(tmp_path)
    _, items = items_after(withdrawn_tolerance_rule(), lock)

    (item,) = items
    assert (item.kind, item.state, item.cause) == (ItemKind.WITHDRAWN, ItemState.READY, "REQ-ACC-001")
    assert item.reason == "merged into the boundary rule"
    assert sorted(entry.downstream for entry in item.withdrawn_links) == [
        "REQ-ACC-002",
        "design#tolerances",
        "src/accuracy.py::within_tolerance",
    ]


def test_a_withdrawal_is_reviewed_directly_and_takes_no_clearance(tmp_path: Path) -> None:
    """A withdrawn item is accepted directly; clearing it is refused.

    Design: [[design/tracking#withdrawn]]
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(withdrawn_tolerance_rule(), lock)

    with pytest.raises(TrackingError, match="needs no clearance"):
        clear(tmp_path, graph, find_withdrawal(items, "REQ-ACC-001"), "no-impact", "it is only withdrawn", WHO, TODAY)


def test_accepting_a_withdrawal_records_it_and_forgets_the_links_to_the_requirement(tmp_path: Path) -> None:
    """Accepting a withdrawal records it, with the reviewer, and forgets the reviewed links to the requirement.

    Design: [[design/tracking#withdrawn]]
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(withdrawn_tolerance_rule(), lock)

    accept(tmp_path, graph, lock, DEFAULT_RULES, find_withdrawal(items, "REQ-ACC-001"), WHO, TODAY)

    withdrawal = lock.withdrawn["REQ-ACC-001"]
    assert (withdrawal.reason, withdrawal.reviewed_by, withdrawal.reviewed_at) == (
        "merged into the boundary rule",
        WHO,
        TODAY,
    )
    assert all("REQ-ACC-001" not in (entry.upstream, entry.downstream) for entry in lock.entries.values())


def test_once_its_withdrawal_is_accepted_links_to_a_requirement_are_never_reviewed(tmp_path: Path) -> None:
    """After a withdrawal is accepted, links to the requirement, old or new, wait for nobody.

    Design: [[design/tracking#withdrawn]]
    """
    lock = reviewed(tmp_path)
    files = withdrawn_tolerance_rule()
    graph, items = items_after(files, lock)
    accept(tmp_path, graph, lock, DEFAULT_RULES, find_withdrawal(items, "REQ-ACC-001"), WHO, TODAY)
    files["src/accuracy.py"] = CODE.replace("return 1", "return 1  # [[REQ-ACC-001]]")

    assert items_after(files, lock)[1] == []


def test_a_requirement_withdrawn_before_its_links_were_reviewed_adds_none_of_them(tmp_path: Path) -> None:
    """Links to a requirement withdrawn before any review are never reported as added; only its withdrawal waits.

    Design: [[design/tracking#withdrawn]]
    """
    _, items = items_after(withdrawn_tolerance_rule(), Lock())

    assert [item.describe() for item in items if "REQ-ACC-001" in item.describe()] == ["REQ-ACC-001 withdrawn"]
    assert find_withdrawal(items, "REQ-ACC-001").withdrawn_links == ()


def test_review_shows_a_withdrawals_reason_and_the_links_it_forgets(tmp_path: Path) -> None:
    """`cairn review` shows a withdrawal with its reason and each reviewed link that accepting it forgets.

    Internal: tested through the command line in `tests/requirements/test_link_set_events.py`; this checks the text
    `format_review` returns.
    """
    lock = reviewed(tmp_path)
    graph, items = items_after(withdrawn_tolerance_rule(), lock)

    text = format_review(tmp_path, graph, items)

    assert "withdrawn        REQ-ACC-001 withdrawn" in text
    assert "Reason: merged into the boundary rule" in text
    assert "src/accuracy.py::within_tolerance implements REQ-ACC-001" in text
