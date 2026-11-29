"""Tests for comparing two link graphs, which is what `cairn diff` reports."""

from cairn.diff import compare, format_diff
from cairn.model import Relation
from support import graph_of

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}

The boundary passes.
"""

CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

TEST = '''\
def test_boundary_passes():
    """The boundary passes. [[REQ-ACC-002]]"""
'''


def build() -> dict[str, str]:
    return {"docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE, "tests/test_accuracy.py": TEST}


def test_a_changed_requirement_is_reported_with_the_lines_that_changed() -> None:
    """A requirement whose statement changed is listed as changed, with the old and new lines.

    Internal: tested through the command line in `tests/requirements/test_diff_command.py`; this checks the comparison
    directly.
    """
    after = build()
    after["docs/spec/accuracy.md"] = SPEC.replace("larger tolerance", "smaller tolerance")

    diff = compare(graph_of(build()), graph_of(after))

    (change,) = diff.nodes
    assert (change.node_id, change.group, change.change) == ("REQ-ACC-001", "requirement", "changed")
    assert change.changed_lines == ("- Apply the larger tolerance.", "+ Apply the smaller tolerance.")


def test_added_and_removed_requirements_are_reported() -> None:
    """A requirement that only one side has is listed as added or removed.

    Internal: tested through the command line in `tests/requirements/test_diff_command.py`; this checks the comparison
    directly.
    """
    after = build()
    after["docs/spec/accuracy.md"] = SPEC.replace("Boundary rule {#REQ-ACC-002}", "Edge rule {#REQ-ACC-003}")
    after["tests/test_accuracy.py"] = TEST.replace("REQ-ACC-002", "REQ-ACC-003")

    diff = compare(graph_of(build()), graph_of(after))

    changes = {(change.node_id, change.change) for change in diff.nodes if change.group == "requirement"}
    assert changes == {("REQ-ACC-002", "removed"), ("REQ-ACC-003", "added")}


def test_a_test_whose_docstring_changed_is_reported() -> None:
    """A test whose docstring changed is listed under tests, because its docstring holds its claim.

    Design: [[design/diff#compared]]
    """
    after = build()
    after["tests/test_accuracy.py"] = TEST.replace("The boundary passes.", "The boundary always passes.")

    diff = compare(graph_of(build()), graph_of(after))

    assert [(change.node_id, change.group) for change in diff.nodes] == [
        ("tests/test_accuracy.py::test_boundary_passes", "test")
    ]


def test_code_that_is_not_a_test_is_not_compared() -> None:
    """A change to the docstring or body of code that is not a test is not reported as a change in intent.

    Design: [[design/diff#compared]]
    """
    after = build()
    after["src/accuracy.py"] = CODE.replace("Check one point", "Check a point").replace("return value", "return 0")

    assert compare(graph_of(build()), graph_of(after)).is_empty()


def test_tracked_links_added_and_removed_are_reported() -> None:
    """A tracked link that only one side has is listed as added or removed, with its relation.

    Internal: tested through the command line in `tests/requirements/test_diff_command.py`; this checks the comparison
    directly.
    """
    after = build()
    after["src/accuracy.py"] = CODE.replace("[[REQ-ACC-001]]", "[[REQ-ACC-002]]")

    diff = compare(graph_of(build()), graph_of(after))

    assert [(link.origin, link.relation, link.target) for link in diff.links_added] == [
        ("src/accuracy.py::within_tolerance", Relation.IMPLEMENTS, "REQ-ACC-002")
    ]
    assert [(link.origin, link.relation, link.target) for link in diff.links_removed] == [
        ("src/accuracy.py::within_tolerance", Relation.IMPLEMENTS, "REQ-ACC-001")
    ]


def test_a_link_written_in_another_place_is_not_a_change() -> None:
    """A tracked link that joins the same two nodes with the same relation, but is written somewhere else, is not
    listed as added or removed.

    Design: [[design/diff#compared]]
    """
    after = build()
    after["src/accuracy.py"] = (
        '# [[REQ-ACC-001]]\ndef within_tolerance(value):\n    """Check one point."""\n    return value\n'
    )

    diff = compare(graph_of(build()), graph_of(after))

    assert (diff.links_added, diff.links_removed) == ([], [])


def test_no_change_in_intent_says_so() -> None:
    """When nothing changed in intent, the output says so in one line.

    Internal: tested through the command line in `tests/requirements/test_diff_command.py`; this checks the text
    `format_diff` returns.
    """
    diff = compare(graph_of(build()), graph_of(build()))

    assert format_diff(diff, "main") == "No changes in intent since main."
