"""Requirement tests for clearing a link and reviewing it, from the command line.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

import tomllib
from datetime import date
from pathlib import Path

import pytest

from support import CONFIG, cairn, make_repository, read_file, set_git_identity, write_files

NOTHING_WAITS = "Every tracked link is reviewed and nothing has changed since.\n"

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""

# One function that implements the requirement.
ONE_FUNCTION = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

# Three functions that implement the requirement.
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


def make_reviewed_repository(folder: Path, code: str) -> None:
    """Make a repository with the requirement and `code`, and review every link in it.

    A tester would set the git identity `Reviewer <reviewer@example.invalid>` and run
    `cairn accept --cause REQ-ACC-001`.
    """
    make_repository(folder, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": code})
    set_git_identity(folder)
    cairn(folder, "accept", "--cause", "REQ-ACC-001")


# Clearing.


def test_a_suspect_link_cannot_be_accepted_until_it_is_cleared(tmp_path: Path) -> None:
    """A suspect link is refused for review until someone has cleared it; once cleared, it can be accepted.

    Tests [[REQ-CLR-001]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed. The
    # requirement's statement has then been changed, from `larger` to `smaller`, so the link is suspect.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})

    # Step: run `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance`.
    refused = cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: cairn says the link is not ready for review because it needs a clearance first, and exits with
    # code 1.
    assert (
        "cairn: src/accuracy.py::within_tolerance implements REQ-ACC-001 is not ready for review: "
        "it needs a clearance first\n"
    ) in refused.error
    assert refused.exit_code == 1

    # Step: clear the link, with `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind updated --reason
    # "the function now applies the smaller tolerance"`. Then run the same `cairn accept` again.
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "the function now applies the smaller tolerance",
    )
    accepted = cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: the link is accepted.
    assert accepted.output == "Accepted 1 link.\n"


def test_a_clearance_is_shown_with_its_kind_its_reason_its_cause_and_who_made_it(tmp_path: Path) -> None:
    """A clearance records its kind, its reason, the node whose change caused it and who made it, and review shows them.

    Tests [[REQ-CLR-001]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed by
    # `Reviewer <reviewer@example.invalid>`. The requirement's statement has then been changed.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})

    # Step: run `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind updated --reason "the function now
    # applies the smaller tolerance"`.
    cleared = cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "the function now applies the smaller tolerance",
    )

    # Expected: cairn says the link is cleared as `updated`.
    assert cleared.output == "Cleared src/accuracy.py::within_tolerance implements REQ-ACC-001 as updated.\n"

    # Step: run `cairn review`.
    review = cairn(tmp_path, "review")

    # Expected: the link is listed under its cause, the requirement that changed, with the kind, who cleared it and
    # the reason.
    assert "== REQ-ACC-001  Tolerance rule  (docs/spec/accuracy.md:3)\n" in review.output
    assert (
        "  suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
        "    cleared updated by Reviewer <reviewer@example.invalid>: the function now applies the smaller tolerance\n"
    ) in review.output


def test_a_suspect_link_can_be_cleared_as_updated_as_no_impact_or_as_deferred(tmp_path: Path) -> None:
    """A suspect link can be cleared with any of three kinds: `updated`, `no-impact` or `deferred`.

    Tests [[REQ-CLR-001]].
    """
    # Setup: a repository with a requirement and three functions that implement it, whose links have been reviewed.
    # The requirement's statement has then been changed, so the three links are suspect.
    make_reviewed_repository(tmp_path, THREE_FUNCTIONS)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})

    # Step: clear the first link with `--kind updated`, the second with `--kind no-impact` and the third with
    # `--kind deferred`, each with a reason.
    updated = cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "the function now applies the smaller tolerance",
    )
    no_impact = cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::rounded",
        "--kind",
        "no-impact",
        "--reason",
        "rounding does not use the tolerance",
    )
    deferred = cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::scaled",
        "--kind",
        "deferred",
        "--reason",
        "scaling is reworked next week",
    )

    # Expected: each clearance is taken, with its kind.
    assert updated.output == "Cleared src/accuracy.py::within_tolerance implements REQ-ACC-001 as updated.\n"
    assert no_impact.output == "Cleared src/accuracy.py::rounded implements REQ-ACC-001 as no-impact.\n"
    assert deferred.output == "Cleared src/accuracy.py::scaled implements REQ-ACC-001 as deferred.\n"


def test_intended_clears_a_removed_link_and_is_refused_for_a_suspect_one(tmp_path: Path) -> None:
    """The kind `intended` is for a link removed on purpose: it clears a removed link, and is refused for a suspect one.

    Tests [[REQ-CLR-001]].
    """
    # Setup: a repository with a requirement and three functions that implement it, whose links have been reviewed.
    make_reviewed_repository(tmp_path, THREE_FUNCTIONS)

    # Step: take the link out of the docstring of the third function, `scaled`, so that its link is removed. Then run
    # `cairn clear REQ-ACC-001 src/accuracy.py::scaled --kind intended --reason "the function no longer uses the
    # tolerance"`.
    without_the_third_link = THREE_FUNCTIONS.replace("Scale a reading, as [[REQ-ACC-001]] says.", "Scale a reading.")
    write_files(tmp_path, {"src/accuracy.py": without_the_third_link})
    for_the_removed_link = cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::scaled",
        "--kind",
        "intended",
        "--reason",
        "the function no longer uses the tolerance",
    )

    # Expected: the removed link is cleared as `intended`.
    assert for_the_removed_link.output == "Cleared src/accuracy.py::scaled implements REQ-ACC-001 as intended.\n"

    # Step: in the requirement's statement, change `larger` to `smaller`, so that the links of the other two functions
    # are suspect. Then run `cairn clear REQ-ACC-001 src/accuracy.py::rounded --kind intended --reason "it was meant
    # to change"`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    for_the_suspect_link = cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::rounded",
        "--kind",
        "intended",
        "--reason",
        "it was meant to change",
    )

    # Expected: cairn refuses, saying what `intended` is for, and exits with code 1.
    assert "cairn: 'intended' is for a removed, moved or changed link" in for_the_suspect_link.error
    assert for_the_suspect_link.exit_code == 1


def test_a_reason_of_one_word_or_none_is_refused(tmp_path: Path) -> None:
    """A clearance whose reason is empty or a single word is refused, and the link still needs a clearance.

    Tests [[REQ-CLR-002]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed. The
    # requirement's statement has then been changed, so the link is suspect.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})

    # Step: run `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind no-impact --reason fine`.
    one_word = cairn(
        tmp_path, "clear", "REQ-ACC-001", "src/accuracy.py::within_tolerance", "--kind", "no-impact", "--reason", "fine"
    )

    # Expected: cairn refuses, saying a reason must say why in more than one word, and exits with code 1.
    assert "cairn: a reason must say why in more than one word" in one_word.error
    assert one_word.exit_code == 1

    # Step: run the same command with an empty reason, `--reason ""`.
    empty = cairn(
        tmp_path, "clear", "REQ-ACC-001", "src/accuracy.py::within_tolerance", "--kind", "no-impact", "--reason", ""
    )

    # Expected: cairn refuses in the same way.
    assert "cairn: a reason must say why in more than one word" in empty.error
    assert empty.exit_code == 1

    # Step: run `cairn status`.
    status = cairn(tmp_path, "status")

    # Expected: the link still needs a clearance.
    assert "Needs clearance (1):\n" in status.output


def test_a_deferred_link_stays_suspect_with_its_clearance_shown(tmp_path: Path) -> None:
    """A link cleared as `deferred` is still reported as suspect, with its clearance, and is not offered for review.

    Tests [[REQ-CLR-003]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed by
    # `Reviewer <reviewer@example.invalid>`. The requirement's statement has then been changed.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})

    # Step: run `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind deferred --reason "the limit is
    # reworked next week"`. Then run `cairn status`.
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "deferred",
        "--reason",
        "the limit is reworked next week",
    )
    status = cairn(tmp_path, "status")

    # Expected: the link is still listed as suspect, under what is deferred.
    assert status.output == (
        "1 link waits for someone, under 1 cause (1 suspect).\n"
        "\n"
        "Deferred (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    )

    # Step: run `cairn explain REQ-ACC-001 src/accuracy.py::within_tolerance`.
    explained = cairn(tmp_path, "explain", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: cairn shows the clearance: its kind, who made it and the reason.
    assert "  Cleared deferred by Reviewer <reviewer@example.invalid> on " in explained.output
    assert ": the limit is reworked next week\n" in explained.output

    # Step: run `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance`.
    refused = cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: cairn refuses, saying the link is deferred, and exits with code 1.
    assert "is not ready for review: it is deferred" in refused.error
    assert refused.exit_code == 1


# Who did the clearing.


def test_the_actor_given_with_by_is_shown_with_the_person_responsible(tmp_path: Path) -> None:
    """A clearance made with `--by` records that actor, and review shows the actor and the person it was made for.

    Tests [[REQ-CLR-008]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed. The git
    # identity of the checkout is `Reviewer <reviewer@example.invalid>`. The requirement's statement has then been
    # changed.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})

    # Step: run `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind no-impact --reason "the tolerance
    # is applied by the caller" --by "Claude Code"`. Then run `cairn review`.
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
        "--by",
        "Claude Code",
    )
    review = cairn(tmp_path, "review")

    # Expected: the clearance is shown as made by the actor for the person whose checkout it is.
    assert (
        "    cleared no-impact by Claude Code for Reviewer <reviewer@example.invalid>: "
        "the tolerance is applied by the caller\n"
    ) in review.output


def test_the_actor_can_be_given_by_the_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """With `CAIRN_ACTOR` set in the environment, a clearance records that actor without `--by`.

    Tests [[REQ-CLR-008]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed. The git
    # identity of the checkout is `Reviewer <reviewer@example.invalid>`. The requirement's statement has then been
    # changed. The environment variable `CAIRN_ACTOR` is set to `Claude Code`.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    monkeypatch.setenv("CAIRN_ACTOR", "Claude Code")

    # Step: run `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind no-impact --reason "the tolerance
    # is applied by the caller"`, without `--by`. Then run `cairn review`.
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )
    review = cairn(tmp_path, "review")

    # Expected: the clearance is shown as made by the actor for the person whose checkout it is.
    assert (
        "    cleared no-impact by Claude Code for Reviewer <reviewer@example.invalid>: "
        "the tolerance is applied by the caller\n"
    ) in review.output


# Clearing a whole cause.


def test_clearing_a_cause_clears_every_link_under_it_that_needs_a_clearance(tmp_path: Path) -> None:
    """`cairn clear --cause` clears, with one kind and reason, every link under the cause that needs a clearance.

    Tests [[REQ-CLR-009]].
    """
    # Setup: a repository with a requirement and three functions that implement it, whose links have been reviewed.
    # The requirement's statement has then been changed, so the three links are suspect.
    make_reviewed_repository(tmp_path, THREE_FUNCTIONS)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})

    # Step: run `cairn clear --cause REQ-ACC-001 --kind no-impact --reason "the tolerance is applied by the caller"`.
    cleared = cairn(
        tmp_path,
        "clear",
        "--cause",
        "REQ-ACC-001",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )

    # Expected: all three links are cleared.
    assert cleared.output == (
        "Cleared src/accuracy.py::rounded implements REQ-ACC-001 as no-impact.\n"
        "Cleared src/accuracy.py::scaled implements REQ-ACC-001 as no-impact.\n"
        "Cleared src/accuracy.py::within_tolerance implements REQ-ACC-001 as no-impact.\n"
    )

    # Step: run `cairn status`.
    status = cairn(tmp_path, "status")

    # Expected: all three are ready for review.
    assert "Ready for review (3):\n" in status.output


def test_clearing_a_cause_leaves_links_that_are_ready_or_deferred_as_they_are(tmp_path: Path) -> None:
    """`cairn clear --cause` leaves alone the links under the cause that are already cleared or are deferred.

    Tests [[REQ-CLR-009]].
    """
    # Setup: a repository with a requirement and three functions that implement it, whose links have been reviewed.
    # The requirement's statement has then been changed. The first link has been cleared as `updated`, and the second
    # as `deferred`; the third still needs a clearance.
    make_reviewed_repository(tmp_path, THREE_FUNCTIONS)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "the function now applies the smaller tolerance",
    )
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::rounded",
        "--kind",
        "deferred",
        "--reason",
        "rounding is reworked next week",
    )

    # Step: run `cairn clear --cause REQ-ACC-001 --kind no-impact --reason "scaling does not use the tolerance"`.
    cleared = cairn(
        tmp_path,
        "clear",
        "--cause",
        "REQ-ACC-001",
        "--kind",
        "no-impact",
        "--reason",
        "scaling does not use the tolerance",
    )

    # Expected: only the third link is cleared.
    assert cleared.output == "Cleared src/accuracy.py::scaled implements REQ-ACC-001 as no-impact.\n"

    # Step: run `cairn review`, and then `cairn status`.
    review = cairn(tmp_path, "review")
    status = cairn(tmp_path, "status")

    # Expected: the first link still has its own clearance, and the second is still deferred.
    assert (
        "    cleared updated by Reviewer <reviewer@example.invalid>: the function now applies the smaller tolerance\n"
    ) in review.output
    assert (
        "Deferred (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    suspect          src/accuracy.py::rounded implements REQ-ACC-001\n"
    ) in status.output


def test_clearing_a_cause_clears_a_stale_clearance_again(tmp_path: Path) -> None:
    """`cairn clear --cause` also clears again a link under the cause whose clearance has gone stale.

    Tests [[REQ-CLR-009]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed. The
    # requirement's statement has been changed from `larger` to `smaller` and the link cleared; then the statement
    # has been changed again, to `smallest`, so the clearance is stale.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smallest")})

    # Step: run `cairn clear --cause REQ-ACC-001 --kind no-impact --reason "the caller still applies the
    # tolerance"`.
    cleared = cairn(
        tmp_path,
        "clear",
        "--cause",
        "REQ-ACC-001",
        "--kind",
        "no-impact",
        "--reason",
        "the caller still applies the tolerance",
    )

    # Expected: the link is cleared again.
    assert cleared.output == "Cleared src/accuracy.py::within_tolerance implements REQ-ACC-001 as no-impact.\n"

    # Step: run `cairn status`.
    status = cairn(tmp_path, "status")

    # Expected: the link is ready for review, and no longer stale.
    assert "Ready for review (1):\n" in status.output
    assert "Stale" not in status.output


# Review.


def test_an_added_link_and_a_warned_link_are_accepted_directly(tmp_path: Path) -> None:
    """An added link and a link that is only warned are reviewed directly: each is accepted with no clearance.

    Tests [[REQ-CLR-004]].
    """
    # Setup: a repository with a requirement and a function that implements it. Nothing has been reviewed, so the
    # link is added. Git knows who the reviewer is.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": ONE_FUNCTION})
    set_git_identity(tmp_path)

    # Step: run `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance`.
    for_the_added_link = cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: the link is accepted.
    assert for_the_added_link.output == "Accepted 1 link.\n"

    # Step: in the function, change `return value` to `return abs(value)`, which makes the link warned. Then run the
    # same `cairn accept` again, and then `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": ONE_FUNCTION.replace("return value", "return abs(value)")})
    for_the_warned_link = cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    status = cairn(tmp_path, "status")

    # Expected: the link is accepted again, and nothing waits.
    assert for_the_warned_link.output == "Accepted 1 link.\n"
    assert status.output == NOTHING_WAITS


def test_an_added_link_and_a_warned_link_take_no_clearance(tmp_path: Path) -> None:
    """Clearing an added link, or one that is only warned, is refused: there is no change to explain.

    Tests [[REQ-CLR-004]].
    """
    # Setup: a repository with a requirement and a function that implements it. Nothing has been reviewed, so the
    # link is added. Git knows who the reviewer is.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": ONE_FUNCTION})
    set_git_identity(tmp_path)

    # Step: run `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind updated --reason "it is new here"`.
    for_the_added_link = cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "it is new here",
    )

    # Expected: cairn refuses, saying the link is added and is reviewed directly, and exits with code 1.
    assert "is added: review it directly, it needs no clearance" in for_the_added_link.error
    assert for_the_added_link.exit_code == 1

    # Step: review the link with `cairn accept --cause REQ-ACC-001`. In the function, change `return value` to
    # `return abs(value)`, which makes the link warned. Then run the same `cairn clear` again.
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    write_files(tmp_path, {"src/accuracy.py": ONE_FUNCTION.replace("return value", "return abs(value)")})
    for_the_warned_link = cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "it is new here",
    )

    # Expected: cairn refuses, saying the link is warned and is reviewed directly, and exits with code 1.
    assert "is warned: review it directly, it needs no clearance" in for_the_warned_link.error
    assert for_the_warned_link.exit_code == 1


def test_accepting_a_cleared_link_records_the_review_and_the_version_reviewed(tmp_path: Path) -> None:
    """Accepting a cleared link records who reviewed it, when and with what note, and keeps the version reviewed.

    Tests [[REQ-CLR-004]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed by
    # `Reviewer <reviewer@example.invalid>`. The requirement's statement has then been changed, from `larger` to
    # `smaller`, and the link cleared.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )

    # Step: run `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance --note "checked against the caller"`.
    # Then run `cairn status`.
    accepted = cairn(
        tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance", "--note", "checked against the caller"
    )
    status = cairn(tmp_path, "status")

    # Expected: the link is accepted, and nothing waits.
    assert accepted.output == "Accepted 1 link.\n"
    assert status.output == NOTHING_WAITS

    # Step: open `cairn.lock`.
    (entry,) = tomllib.loads(read_file(tmp_path, "cairn.lock"))["link"]

    # Expected: the link's entry says who reviewed it, on which day and with what note, and has no clearance left.
    assert entry["reviewed_by"] == "Reviewer <reviewer@example.invalid>"
    assert entry["reviewed_at"] == date.today().isoformat()
    assert entry["note"] == "checked against the caller"
    assert "clearance" not in entry

    # Step: in `.cairn/snapshots/`, open the file named by the entry's upstream fingerprint.
    snapshot = read_file(tmp_path, ".cairn/snapshots/" + entry["upstream_fingerprint"])

    # Expected: it holds the requirement as it was reviewed now, with `smaller`.
    assert "Apply the smaller tolerance." in snapshot


def test_rejecting_a_clearance_returns_the_link_to_needing_one_with_the_note(tmp_path: Path) -> None:
    """Rejecting a clearance returns the link to needing one, and keeps the reviewer's note with it.

    Tests [[REQ-CLR-004]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed. The
    # requirement's statement has then been changed, and the link cleared.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "the function now applies the smaller tolerance",
    )

    # Step: run `cairn reject REQ-ACC-001 src/accuracy.py::within_tolerance --note "the function still returns the
    # value unchanged"`.
    rejected = cairn(
        tmp_path,
        "reject",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--note",
        "the function still returns the value unchanged",
    )

    # Expected: cairn says the clearance is rejected and the link needs a new one.
    assert rejected.output == (
        "Rejected the clearance of src/accuracy.py::within_tolerance implements REQ-ACC-001; it needs a new one.\n"
    )

    # Step: run `cairn status`.
    status = cairn(tmp_path, "status")

    # Expected: the link needs a clearance again.
    assert "Needs clearance (1):\n" in status.output

    # Step: run `cairn explain REQ-ACC-001 src/accuracy.py::within_tolerance`.
    explained = cairn(tmp_path, "explain", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: cairn shows the note of the rejection.
    assert "  Last clearance rejected: the function still returns the value unchanged" in explained.output


def test_accepting_a_cause_accepts_the_links_under_it_that_are_ready_and_leaves_the_rest(tmp_path: Path) -> None:
    """`cairn accept --cause` accepts every link under the cause that is ready for review, and leaves the others.

    Tests [[REQ-CLR-010]].
    """
    # Setup: a repository with a requirement and three functions that implement it, whose links have been reviewed.
    # The requirement's statement has then been changed. The first link has been cleared as `no-impact`, so it is
    # ready for review; the second has been cleared as `deferred`; the third still needs a clearance.
    make_reviewed_repository(tmp_path, THREE_FUNCTIONS)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::rounded",
        "--kind",
        "deferred",
        "--reason",
        "rounding is reworked next week",
    )

    # Step: run `cairn accept --cause REQ-ACC-001`. Then run `cairn status`.
    accepted = cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    status = cairn(tmp_path, "status")

    # Expected: the one link that was ready is accepted. The link that needs a clearance and the deferred link are
    # left as they were.
    assert accepted.output == "Accepted 1 link.\n"
    assert status.output == (
        "2 links wait for someone, under 1 cause (2 suspect).\n"
        "\n"
        "Needs clearance (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    suspect          src/accuracy.py::scaled implements REQ-ACC-001\n"
        "\n"
        "Deferred (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    suspect          src/accuracy.py::rounded implements REQ-ACC-001\n"
    )


def test_a_rejection_without_a_note_is_refused(tmp_path: Path) -> None:
    """A rejection with an empty note is refused, and the clearance stays as it was, ready for review.

    Tests [[REQ-CLR-004]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed. The
    # requirement's statement has then been changed, and the link cleared.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "the function now applies the smaller tolerance",
    )

    # Step: run `cairn reject REQ-ACC-001 src/accuracy.py::within_tolerance --note ""`.
    rejected = cairn(tmp_path, "reject", "REQ-ACC-001", "src/accuracy.py::within_tolerance", "--note", "")

    # Expected: cairn refuses, saying a rejection needs a note that says what is wrong, and exits with code 1.
    assert "cairn: a rejection needs a note saying what is wrong" in rejected.error
    assert rejected.exit_code == 1

    # Step: run `cairn status`.
    status = cairn(tmp_path, "status")

    # Expected: the link is still ready for review, with its clearance.
    assert "Ready for review (1):\n" in status.output


# What the reviewer is shown.


def test_review_shows_how_the_cause_changed_since_the_last_review(tmp_path: Path) -> None:
    """For a cleared link, `cairn review` shows the changed end as it was at the last review against what it is now.

    Tests [[REQ-CLR-005]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed. The
    # requirement's statement has then been changed, from `larger` to `smaller`, and the link cleared.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "updated",
        "--reason",
        "the function now applies the smaller tolerance",
    )

    # Step: run `cairn review`.
    result = cairn(tmp_path, "review")

    # Expected: under the link, the requirement as reviewed is compared with the requirement now: the old line is
    # marked with `-` and the new one with `+`.
    assert "    --- REQ-ACC-001 (reviewed)\n    +++ REQ-ACC-001 (now)\n" in result.output
    assert "    -Apply the larger tolerance.\n    +Apply the smaller tolerance.\n" in result.output


def test_review_groups_cleared_links_under_their_cause_and_shows_its_change_once(tmp_path: Path) -> None:
    """`cairn review` lists the cleared links under the node whose change caused them, and shows that change once.

    Tests [[REQ-CLR-006]].
    """
    # Setup: a repository with a requirement and three functions that implement it, whose links have been reviewed.
    # The requirement's statement has then been changed, from `larger` to `smaller`, and all three links cleared with
    # `cairn clear --cause REQ-ACC-001`.
    make_reviewed_repository(tmp_path, THREE_FUNCTIONS)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "--cause",
        "REQ-ACC-001",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )

    # Step: run `cairn review`.
    result = cairn(tmp_path, "review")

    # Expected: one heading for the requirement, the three links under it, and the requirement's change shown one
    # time, not three.
    assert result.output.count("== REQ-ACC-001  Tolerance rule  (docs/spec/accuracy.md:3)\n") == 1
    assert "  suspect          src/accuracy.py::rounded implements REQ-ACC-001\n" in result.output
    assert "  suspect          src/accuracy.py::scaled implements REQ-ACC-001\n" in result.output
    assert "  suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output
    assert result.output.count("+Apply the smaller tolerance.\n") == 1


# Stale clearances.


def test_a_clearance_made_before_the_cause_changed_again_is_stale(tmp_path: Path) -> None:
    """If the cause changes again after a clearance, the clearance is stale: shown, not reviewable, to be made again.

    Tests [[REQ-CLR-007]].
    """
    # Setup: a repository with a requirement and a function that implements it, whose link has been reviewed by
    # `Reviewer <reviewer@example.invalid>`. The requirement's statement has been changed from `larger` to `smaller`,
    # and the link cleared.
    make_reviewed_repository(tmp_path, ONE_FUNCTION)
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )

    # Step: change the statement again, to `smallest`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smallest")})
    status = cairn(tmp_path, "status")

    # Expected: the link is reported as suspect again, under what is stale.
    assert status.output == (
        "1 link waits for someone, under 1 cause (1 suspect).\n"
        "\n"
        "Stale (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    )

    # Step: run `cairn explain REQ-ACC-001 src/accuracy.py::within_tolerance`.
    explained = cairn(tmp_path, "explain", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: cairn shows the clearance and says it is stale because the requirement changed after it.
    assert "  Cleared no-impact by Reviewer <reviewer@example.invalid> on " in explained.output
    assert "  The clearance is stale: REQ-ACC-001 has changed since it was cleared.\n" in explained.output

    # Step: run `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance`.
    refused = cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: cairn refuses, saying the link's clearance is stale and it needs a new one, and exits with code 1.
    assert "is not ready for review: its clearance is stale, so it needs a new one" in refused.error
    assert refused.exit_code == 1

    # Step: clear the link again, with `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind no-impact
    # --reason "the caller still applies the tolerance"`. Then run `cairn status`.
    cairn(
        tmp_path,
        "clear",
        "REQ-ACC-001",
        "src/accuracy.py::within_tolerance",
        "--kind",
        "no-impact",
        "--reason",
        "the caller still applies the tolerance",
    )
    cleared_again = cairn(tmp_path, "status")

    # Expected: the link is ready for review.
    assert "Ready for review (1):\n" in cleared_again.output
