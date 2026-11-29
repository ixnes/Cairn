"""Requirement tests for `cairn.lock` and the snapshots kept beside it.

These tests read the files cairn writes: `cairn.lock`, which is TOML, and the files in `.cairn/snapshots/`. A tester
would open them in an editor; the tests read them with `read_file` and Python's TOML reader.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

import tomllib
from datetime import date
from pathlib import Path

from support import CONFIG, cairn, make_repository, read_file, set_git_identity, write_files

# A requirement with a field and a note, and a second requirement that refines it.
SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
tags: accuracy

Apply the larger tolerance.

Note: The tolerances are from the worksheet.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]

The boundary passes.
"""

# A design section that explains both requirements, naming the second one first.
DESIGN = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-002]], [[REQ-ACC-001]]

Two tolerances are computed.
"""

# A function that links the first requirement in its docstring, and has a comment.
CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    # Compare with the limit.
    return value
'''

# A test that links the first requirement.
TESTS = '''\
def test_the_larger_tolerance_is_applied():
    """The larger of the two tolerances is applied.

    Tests [[REQ-ACC-001]].
    """
'''


# What an entry records.


def test_a_reviewed_link_is_recorded_with_its_ends_its_relation_and_its_review(tmp_path: Path) -> None:
    """A reviewed link has an entry in `cairn.lock`: its two ends, its relation, a fingerprint for each, and its review.

    Tests [[REQ-LCK-001]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows the reviewer as
    # `Reviewer <reviewer@example.invalid>`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)

    # Step: review the link, with `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance`. Then open
    # `cairn.lock`.
    cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    (entry,) = tomllib.loads(read_file(tmp_path, "cairn.lock"))["link"]

    # Expected: the file is TOML with one `[[link]]` entry. It names the function as the downstream end, the
    # requirement as the upstream end and `implements` as the relation, has a fingerprint for each end, and says who
    # reviewed the link and on which day.
    assert entry["downstream"] == "src/accuracy.py::within_tolerance"
    assert entry["upstream"] == "REQ-ACC-001"
    assert entry["relation"] == "implements"
    assert entry["reviewed_by"] == "Reviewer <reviewer@example.invalid>"
    assert entry["reviewed_at"] == date.today().isoformat()
    assert sorted(entry) == [
        "downstream",
        "downstream_fingerprint",
        "relation",
        "reviewed_at",
        "reviewed_by",
        "upstream",
        "upstream_fingerprint",
    ]


def test_only_the_ends_a_links_rules_watch_get_a_fingerprint(tmp_path: Path) -> None:
    """An entry records a fingerprint only for the ends its rules watch: for `refines`, the refined requirement's alone.

    Tests [[REQ-LCK-001]].
    """
    # Setup: a repository with a requirement and a second one that refines it. By default only the refined end of a
    # `refines` link is watched. Git knows who the reviewer is.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})
    set_git_identity(tmp_path)

    # Step: review the link, with `cairn accept REQ-ACC-002 REQ-ACC-001`. Then open `cairn.lock`.
    cairn(tmp_path, "accept", "REQ-ACC-002", "REQ-ACC-001")
    (entry,) = tomllib.loads(read_file(tmp_path, "cairn.lock"))["link"]

    # Expected: the entry has a fingerprint for its upstream end, the refined requirement, and none for its downstream
    # end.
    assert entry["upstream"] == "REQ-ACC-001"
    assert "upstream_fingerprint" in entry
    assert "downstream_fingerprint" not in entry


def test_a_clearance_that_waits_for_review_is_recorded_on_the_links_entry(tmp_path: Path) -> None:
    """A clearance that waits for review is recorded on its link's entry, with its kind, its reason and who made it.

    Tests [[REQ-LCK-001]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows the reviewer as
    # `Reviewer <reviewer@example.invalid>`, and the link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Step: in the requirement's statement, change `larger` to `smaller`, which makes the link suspect. Clear it with
    # `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind no-impact --reason "the function compares
    # with whatever limit it is given"`. Then open `cairn.lock`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "no-impact",
        "--reason",
        "the function compares with whatever limit it is given",
    )
    (entry,) = tomllib.loads(read_file(tmp_path, "cairn.lock"))["link"]

    # Expected: the link's entry has a clearance with the kind, the reason, the requirement as its cause, and who
    # cleared it and on which day.
    clearance = entry["clearance"]
    assert clearance["kind"] == "no-impact"
    assert clearance["reason"] == "the function compares with whatever limit it is given"
    assert clearance["cause"] == "REQ-ACC-001"
    assert clearance["cleared_by"] == "Reviewer <reviewer@example.invalid>"
    assert clearance["cleared_at"] == date.today().isoformat()


# How the file is laid out.


def test_entries_are_sorted_by_their_downstream_end_and_then_their_upstream_end(tmp_path: Path) -> None:
    """Entries in `cairn.lock` are in the order of their downstream ends, and of their upstream ends where those match.

    Tests [[REQ-LCK-002]].
    """
    # Setup: a repository with five links: a requirement refines another, a design section explains both of them, and
    # a function and a test each link the first. Git knows who the reviewer is.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/design.md": DESIGN,
            "src/accuracy.py": CODE,
            "tests/test_accuracy.py": TESTS,
        },
    )
    set_git_identity(tmp_path)

    # Step: review the links of the second requirement first, with `cairn accept --cause REQ-ACC-002`, and then those
    # of the first, with `cairn accept --cause REQ-ACC-001`. Then open `cairn.lock`.
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-002")
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    entries = tomllib.loads(read_file(tmp_path, "cairn.lock"))["link"]

    # Expected: the five entries are in the order of their downstream ends, and the design section's two entries are
    # in the order of their upstream ends, whatever order the links were reviewed in.
    assert [(entry["downstream"], entry["upstream"]) for entry in entries] == [
        ("REQ-ACC-002", "REQ-ACC-001"),
        ("design#tolerances", "REQ-ACC-001"),
        ("design#tolerances", "REQ-ACC-002"),
        ("src/accuracy.py::within_tolerance", "REQ-ACC-001"),
        ("tests/test_accuracy.py::test_the_larger_tolerance_is_applied", "REQ-ACC-001"),
    ]


def test_the_lock_file_is_the_same_whatever_order_the_links_were_reviewed_in(tmp_path: Path) -> None:
    """`cairn.lock` is written the same way every time: two orders of reviewing the same links give the same file.

    Tests [[REQ-LCK-002]].
    """
    # Setup: two repositories with the same five links, in the folders `first` and `second`. Git knows who the
    # reviewer is in both.
    files = {
        "cairn.toml": CONFIG,
        "docs/spec/accuracy.md": SPEC,
        "docs/design.md": DESIGN,
        "src/accuracy.py": CODE,
        "tests/test_accuracy.py": TESTS,
    }
    make_repository(tmp_path / "first", files)
    set_git_identity(tmp_path / "first")
    make_repository(tmp_path / "second", files)
    set_git_identity(tmp_path / "second")

    # Step: in `first`, run `cairn accept --cause REQ-ACC-001` and then `cairn accept --cause REQ-ACC-002`.
    cairn(tmp_path / "first", "accept", "--cause", "REQ-ACC-001")
    cairn(tmp_path / "first", "accept", "--cause", "REQ-ACC-002")

    # Step: in `second`, run the same two commands in the other order.
    cairn(tmp_path / "second", "accept", "--cause", "REQ-ACC-002")
    cairn(tmp_path / "second", "accept", "--cause", "REQ-ACC-001")

    # Expected: the two `cairn.lock` files are the same, character for character.
    assert read_file(tmp_path / "first", "cairn.lock") == read_file(tmp_path / "second", "cairn.lock")


# Snapshots.


def test_each_recorded_fingerprint_has_a_snapshot_of_the_nodes_text_as_written(tmp_path: Path) -> None:
    """Each fingerprint in `cairn.lock` names a file in `.cairn/snapshots/` that holds its node's text as written.

    Tests [[REQ-LCK-003]].
    """
    # Setup: a repository with a requirement that has a field and a note, and a function that implements it and has a
    # comment. Git knows who the reviewer is.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)

    # Step: review the link, with `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance`. Then open
    # `cairn.lock` and read the link's two fingerprints.
    cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    (entry,) = tomllib.loads(read_file(tmp_path, "cairn.lock"))["link"]

    # Step: in `.cairn/snapshots/`, open the file named by the upstream fingerprint.
    upstream_snapshot = read_file(tmp_path, ".cairn/snapshots/" + entry["upstream_fingerprint"])

    # Expected: it holds the requirement as it is written in the spec page: its heading, its field, its statement
    # and its note.
    assert upstream_snapshot == (
        "### Tolerance rule {#REQ-ACC-001}\n"
        "tags: accuracy\n"
        "\n"
        "Apply the larger tolerance.\n"
        "\n"
        "Note: The tolerances are from the worksheet."
    )

    # Step: open the file named by the downstream fingerprint.
    downstream_snapshot = read_file(tmp_path, ".cairn/snapshots/" + entry["downstream_fingerprint"])

    # Expected: it holds the function as it is written in the Python file, comment included.
    assert downstream_snapshot == (
        "def within_tolerance(value):\n"
        '    """Check one point against [[REQ-ACC-001]]."""\n'
        "    # Compare with the limit.\n"
        "    return value"
    )
