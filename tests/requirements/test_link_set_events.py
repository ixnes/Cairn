"""Requirement tests for link-set events: links that are added, removed or moved, and requirements that are withdrawn.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

import tomllib
from datetime import date
from pathlib import Path

from support import CONFIG, cairn, make_repository, read_file, set_git_identity, write_files

NOTHING_WAITS = "Every tracked link is reviewed and nothing has changed since.\n"

# Two requirements.
SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Rounding rule {#REQ-ACC-002}

Round every reading.
"""

# Two functions. The first links the first requirement; the second links nothing yet.
CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value


def rounded(value):
    """Round a reading."""
    return value
'''

# The same file with the link taken out of the first function.
CODE_WITHOUT_THE_LINK = '''\
def within_tolerance(value):
    """Check one point."""
    return value


def rounded(value):
    """Round a reading."""
    return value
'''

# The same file with the link in the second function instead of the first.
CODE_WITH_THE_LINK_MOVED = '''\
def within_tolerance(value):
    """Check one point."""
    return value


def rounded(value):
    """Round a reading, as [[REQ-ACC-001]] says."""
    return value
'''

# The same file with the first function's link gone, and the second function linking the other requirement.
CODE_WITH_A_LINK_TO_THE_OTHER_REQUIREMENT = '''\
def within_tolerance(value):
    """Check one point."""
    return value


def rounded(value):
    """Round a reading, as [[REQ-ACC-002]] says."""
    return value
'''


# Added and removed links.


def test_with_no_lock_file_every_link_is_added_and_ready_for_review(tmp_path: Path) -> None:
    """A link that `cairn.lock` does not record is reported as added, ready for review: at first, that is every link.

    Tests [[REQ-LST-001]].
    """
    # Setup: a repository with a function that implements a requirement, and no `cairn.lock` yet.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})

    # Step: run `cairn status`.
    result = cairn(tmp_path, "status")

    # Expected: the one link is listed as added, under what is ready for review.
    assert result.output == (
        "1 link waits for someone, under 1 cause (1 added).\n"
        "\n"
        "Ready for review (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    added            src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    )


def test_a_link_written_after_the_review_is_reported_as_added(tmp_path: Path) -> None:
    """A link written after the others were reviewed is reported as added, and the reviewed ones stay quiet.

    Tests [[REQ-LST-001]].
    """
    # Setup: a repository with a function that implements a requirement. Git knows who the reviewer is, and the link
    # has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: in the docstring of the second function, `rounded`, add a link to the second requirement. Then run
    # `cairn status`.
    with_a_new_link = CODE.replace('"""Round a reading."""', '"""Round a reading, as [[REQ-ACC-002]] says."""')
    write_files(tmp_path, {"src/accuracy.py": with_a_new_link})
    result = cairn(tmp_path, "status")

    # Expected: one link waits, the new one, as added.
    assert "1 link waits for someone, under 1 cause (1 added)." in result.output
    assert "    added            src/accuracy.py::rounded implements REQ-ACC-002\n" in result.output


def test_a_reviewed_link_that_is_no_longer_written_is_reported_as_removed(tmp_path: Path) -> None:
    """A reviewed link that is no longer written anywhere is reported as removed, and needs a clearance.

    Tests [[REQ-LST-001]].
    """
    # Setup: a repository with a function that implements a requirement. Git knows who the reviewer is, and the link
    # has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: take the link out of the function's docstring. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE_WITHOUT_THE_LINK})
    result = cairn(tmp_path, "status")

    # Expected: the link is listed as removed, under what needs a clearance.
    assert result.output == (
        "1 link waits for someone, under 1 cause (1 removed).\n"
        "\n"
        "Needs clearance (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    removed          src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    )


# Moved links.


def test_a_link_moved_to_another_function_is_one_moved_event(tmp_path: Path) -> None:
    """A link taken out of one function and written in another, to the same requirement, is one moved event.

    Tests [[REQ-LST-002]].
    """
    # Setup: a repository with a function that implements a requirement. Git knows who the reviewer is, and the link
    # has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: take the link out of the first function's docstring and write it in the second function's. Then run
    # `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE_WITH_THE_LINK_MOVED})
    status = cairn(tmp_path, "status")

    # Expected: one event, not two: the link is listed as moved, at the function it is in now.
    assert "1 link waits for someone, under 1 cause (1 moved)." in status.output
    assert "    moved            src/accuracy.py::rounded implements REQ-ACC-001\n" in status.output

    # Step: run `cairn explain REQ-ACC-001 src/accuracy.py::rounded`.
    explained = cairn(tmp_path, "explain", "REQ-ACC-001", "src/accuracy.py::rounded")

    # Expected: cairn says where the link was before.
    assert "  It was: src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in explained.output


def test_a_link_removed_and_a_link_added_to_another_requirement_are_two_events(tmp_path: Path) -> None:
    """A removed link and an added link to a different requirement are not a move: they are reported as two events.

    Tests [[REQ-LST-002]].
    """
    # Setup: a repository with two requirements and a function that implements the first. Git knows who the reviewer
    # is, and the link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: take the link out of the first function's docstring, and in the second function's write a link to the
    # second requirement. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE_WITH_A_LINK_TO_THE_OTHER_REQUIREMENT})
    result = cairn(tmp_path, "status")

    # Expected: two events: the old link is removed, and the new one is added.
    assert "2 links wait for someone, under 2 causes (1 added, 1 removed)." in result.output
    assert "    removed          src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output
    assert "    added            src/accuracy.py::rounded implements REQ-ACC-002\n" in result.output


# Withdrawn requirements.


# The spec page with the first requirement withdrawn.
SPEC_WITH_THE_FIRST_WITHDRAWN = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
withdrawn: merged into the rounding rule

Apply the larger tolerance.

### Rounding rule {#REQ-ACC-002}

Round every reading.
"""

# Three functions that all link the first requirement.
THREE_FUNCTIONS = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value


def rounded(value):
    """Round a reading, as [[REQ-ACC-001]] says."""
    return value


def scaled(value):
    """Scale a reading, as [[REQ-ACC-001]] says."""
    return value
'''


def test_a_withdrawn_requirement_is_one_item_with_its_reason_and_its_reviewed_links(tmp_path: Path) -> None:
    """Withdrawing a requirement gives one item to review, with the reason and the links to it that were reviewed.

    Tests [[REQ-LST-003]].
    """
    # Setup: a repository with a requirement that three functions implement. Git knows who the reviewer is, and one
    # of the three links has been reviewed, with `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": THREE_FUNCTIONS})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Step: withdraw the requirement, with the field `withdrawn: merged into the rounding rule` under its heading.
    # Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC_WITH_THE_FIRST_WITHDRAWN})
    status = cairn(tmp_path, "status")

    # Expected: one item waits, the withdrawal, ready for review.
    assert status.output == (
        "1 link waits for someone, under 1 cause (1 withdrawn).\n"
        "\n"
        "Ready for review (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    withdrawn        REQ-ACC-001 withdrawn\n"
    )

    # Step: run `cairn review`.
    review = cairn(tmp_path, "review")

    # Expected: the withdrawal is shown with its reason and the one link that had been reviewed.
    assert (
        "  withdrawn        REQ-ACC-001 withdrawn\n"
        "    Reason: merged into the rounding rule\n"
        "    Accepting it forgets these reviewed links:\n"
        "      src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    ) in review.output


def test_a_withdrawal_is_reviewed_directly_and_has_nothing_to_clear(tmp_path: Path) -> None:
    """A withdrawal is reviewed directly: a clearance for its requirement is refused, because nothing needs one.

    Tests [[REQ-LST-003]].
    """
    # Setup: a repository with a requirement that a function implements. Git knows who the reviewer is, and the link
    # has been reviewed with `cairn accept --cause REQ-ACC-001`. The requirement has then been withdrawn.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC_WITH_THE_FIRST_WITHDRAWN})

    # Step: run `cairn clear --cause REQ-ACC-001 --kind intended --reason "it was withdrawn on purpose"`.
    result = cairn(
        tmp_path, "clear", "--cause", "REQ-ACC-001", "--kind", "intended", "--reason", "it was withdrawn on purpose"
    )

    # Expected: cairn says nothing under the requirement needs a clearance, and exits with code 1.
    assert "cairn: nothing under 'REQ-ACC-001' needs a clearance" in result.error
    assert result.exit_code == 1


def test_accepting_a_withdrawal_records_it_and_forgets_the_reviewed_links(tmp_path: Path) -> None:
    """Accepting a withdrawal records it in `cairn.lock`, with the reviewer, and drops the reviewed links to it.

    Tests [[REQ-LST-003]].
    """
    # Setup: a repository with a requirement that a function implements. Git knows the reviewer as
    # `Reviewer <reviewer@example.invalid>`, and the link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    # The requirement has then been withdrawn, with the reason `merged into the rounding rule`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC_WITH_THE_FIRST_WITHDRAWN})

    # Step: run `cairn accept REQ-ACC-001`.
    accepted = cairn(tmp_path, "accept", "REQ-ACC-001")

    # Expected: cairn says the withdrawal is accepted.
    assert accepted.output == "Accepted the withdrawal of REQ-ACC-001; cairn now ignores links to it.\n"

    # Step: open `cairn.lock`.
    lock = tomllib.loads(read_file(tmp_path, "cairn.lock"))

    # Expected: it records the withdrawal, with its reason, who reviewed it and on which day, and it no longer has an
    # entry for the link.
    assert lock["withdrawn"] == [
        {
            "requirement": "REQ-ACC-001",
            "reason": "merged into the rounding rule",
            "reviewed_by": "Reviewer <reviewer@example.invalid>",
            "reviewed_at": date.today().isoformat(),
        }
    ]
    assert "link" not in lock

    # Step: run `cairn status`.
    status = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert status.output == NOTHING_WAITS


def test_links_to_a_withdrawn_requirement_are_never_reported_as_added(tmp_path: Path) -> None:
    """Links to a withdrawn requirement that were never reviewed are not reported as added: only the withdrawal waits.

    Tests [[REQ-LST-004]].
    """
    # Setup: a repository with a withdrawn requirement that three functions still link, and no `cairn.lock`: none of
    # the three links was ever reviewed.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC_WITH_THE_FIRST_WITHDRAWN,
            "src/accuracy.py": THREE_FUNCTIONS,
        },
    )

    # Step: run `cairn status`.
    result = cairn(tmp_path, "status")

    # Expected: one item waits, the withdrawal. None of the three links is listed.
    assert result.output == (
        "1 link waits for someone, under 1 cause (1 withdrawn).\n"
        "\n"
        "Ready for review (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    withdrawn        REQ-ACC-001 withdrawn\n"
    )


def test_once_its_withdrawal_is_accepted_a_requirement_has_no_review_items(tmp_path: Path) -> None:
    """After a withdrawal is accepted, nothing about the requirement waits, whatever changes around it.

    Tests [[REQ-LST-004]].
    """
    # Setup: a repository with a withdrawn requirement that a function still links. Git knows who the reviewer is, and
    # the withdrawal has been accepted with `cairn accept REQ-ACC-001`.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC_WITH_THE_FIRST_WITHDRAWN, "src/accuracy.py": CODE},
    )
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "REQ-ACC-001")

    # Step: in the withdrawn requirement's statement, change `larger` to `smaller`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC_WITH_THE_FIRST_WITHDRAWN.replace("larger", "smaller")})
    after_the_statement = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_the_statement.output == NOTHING_WAITS

    # Step: in the function that links it, change `return value` to `return abs(value)`. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE.replace("return value\n\n\ndef", "return abs(value)\n\n\ndef")})
    after_the_code = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_the_code.output == NOTHING_WAITS

    # Step: write a new link to the withdrawn requirement, in the second function's docstring. Then run
    # `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE_WITH_THE_LINK_MOVED})
    after_a_new_link = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_a_new_link.output == NOTHING_WAITS
