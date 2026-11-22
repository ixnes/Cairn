"""Tests for `cairn diff`: what changed in intent between a revision and the working tree."""

from pathlib import Path

import pytest

from cairn.cli import EXIT_CANNOT_RUN, EXIT_OK, main
from cairn.diff import compare, format_diff
from cairn.model import Relation
from support import CONFIG, commit_all, graph_of, make_repository, write_files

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

    Tests [[REQ-QRY-020]].
    """
    after = build()
    after["docs/spec/accuracy.md"] = SPEC.replace("larger tolerance", "smaller tolerance")

    diff = compare(graph_of(build()), graph_of(after))

    (change,) = diff.nodes
    assert (change.node_id, change.group, change.change) == ("REQ-ACC-001", "requirement", "changed")
    assert change.changed_lines == ("- Apply the larger tolerance.", "+ Apply the smaller tolerance.")


def test_added_and_removed_requirements_are_reported() -> None:
    """A requirement that only one side has is listed as added or removed.

    Tests [[REQ-QRY-020]].
    """
    after = build()
    after["docs/spec/accuracy.md"] = SPEC.replace("Boundary rule {#REQ-ACC-002}", "Edge rule {#REQ-ACC-003}")
    after["tests/test_accuracy.py"] = TEST.replace("REQ-ACC-002", "REQ-ACC-003")

    diff = compare(graph_of(build()), graph_of(after))

    changes = {(change.node_id, change.change) for change in diff.nodes if change.group == "requirement"}
    assert changes == {("REQ-ACC-002", "removed"), ("REQ-ACC-003", "added")}


def test_a_test_whose_docstring_changed_is_reported() -> None:
    """A test whose docstring changed is listed under tests, because its docstring holds its claim.

    Tests [[REQ-QRY-020]].
    """
    after = build()
    after["tests/test_accuracy.py"] = TEST.replace("The boundary passes.", "The boundary always passes.")

    diff = compare(graph_of(build()), graph_of(after))

    assert [(change.node_id, change.group) for change in diff.nodes] == [
        ("tests/test_accuracy.py::test_boundary_passes", "test")
    ]


def test_code_that_is_not_a_test_is_not_compared() -> None:
    """A change to the docstring or body of code that is not a test is not reported as a change in intent.

    Tests [[REQ-QRY-020]].
    """
    after = build()
    after["src/accuracy.py"] = CODE.replace("Check one point", "Check a point").replace("return value", "return 0")

    assert compare(graph_of(build()), graph_of(after)).is_empty()


def test_tracked_links_added_and_removed_are_reported() -> None:
    """A tracked link that only one side has is listed as added or removed, with its relation.

    Tests [[REQ-QRY-021]].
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

    Tests [[REQ-QRY-021]].
    """
    after = build()
    after["src/accuracy.py"] = (
        '# [[REQ-ACC-001]]\ndef within_tolerance(value):\n    """Check one point."""\n    return value\n'
    )

    diff = compare(graph_of(build()), graph_of(after))

    assert (diff.links_added, diff.links_removed) == ([], [])


def test_no_change_in_intent_says_so() -> None:
    """When nothing changed in intent, the output says so in one line.

    Tests [[REQ-QRY-020]] and [[REQ-QRY-021]].
    """
    diff = compare(graph_of(build()), graph_of(build()))

    assert format_diff(diff, "main") == "No changes in intent since main."


def test_diff_compares_the_working_tree_with_a_committed_revision(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """`cairn diff HEAD` reports a requirement edited in the working tree since the last commit.

    Tests [[REQ-QRY-020]].
    """
    make_repository(tmp_path, {"cairn.toml": CONFIG, **build()})
    commit_all(tmp_path, "first")
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger tolerance", "smaller tolerance")})

    exit_code = main(["--root", str(tmp_path), "diff", "HEAD"])

    output = capsys.readouterr().out
    assert exit_code == EXIT_OK
    assert "changed  REQ-ACC-001  Tolerance rule" in output
    assert "+ Apply the smaller tolerance." in output


def test_diff_with_an_unknown_revision_cannot_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`cairn diff` with a revision git does not know exits with code 2 and says why.

    Internal: the exit code is not a requirement; the test keeps the message helpful.
    """
    make_repository(tmp_path, {"cairn.toml": CONFIG, **build()})
    commit_all(tmp_path, "first")

    exit_code = main(["--root", str(tmp_path), "diff", "no-such-branch"])

    assert exit_code == EXIT_CANNOT_RUN
    assert "cairn: git worktree failed" in capsys.readouterr().err
