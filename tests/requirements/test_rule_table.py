"""Requirement tests for the rules table: what a change at each end of a link does, and how `cairn.toml` changes that.

Each test reviews the links of a small repository, makes one edit, and reads `cairn status`, `cairn explain` or
`cairn.lock`.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

import tomllib
from pathlib import Path

from support import CONFIG, cairn, make_repository, read_file, set_git_identity, write_files

NOTHING_WAITS = "Every tracked link is reviewed and nothing has changed since.\n"

# A requirement, and a second requirement that refines it.
SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]

The boundary passes.
"""

# A design section that explains the first requirement.
DESIGN = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-001]]

Two tolerances are computed.
"""

# A module that the design section explains, with a function that implements the first requirement.
CODE = '''\
"""Accuracy checks.

Design: [[design#tolerances]]
"""


def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

# One test of each requirement.
TESTS = '''\
def test_the_larger_tolerance_is_applied():
    """The larger of the two tolerances is applied.

    Tests [[REQ-ACC-001]].
    """
    assert True


def test_the_boundary_passes():
    """The boundary passes.

    Tests [[REQ-ACC-002]].
    """
    assert 1 + 1 == 2
'''

# The six links of those files, with the usual `cairn.toml`, which has no rules of its own.
FILES = {
    "cairn.toml": CONFIG,
    "docs/spec/accuracy.md": SPEC,
    "docs/design.md": DESIGN,
    "src/accuracy.py": CODE,
    "tests/test_accuracy.py": TESTS,
}


def review_every_link(repository: Path) -> None:
    """Review the six links, as a tester would with `cairn accept --cause` for each of the three causes."""
    cairn(repository, "accept", "--cause", "REQ-ACC-001")
    cairn(repository, "accept", "--cause", "REQ-ACC-002")
    cairn(repository, "accept", "--cause", "design#tolerances")


# Which end is upstream.


def test_the_upstream_end_of_each_link_is_its_intent_side(tmp_path: Path) -> None:
    """The upstream end of a link is the requirement, the refined requirement, or the doc that explains code.

    Tests [[REQ-RUL-002]].
    """
    # Setup: a repository with six links: a requirement refines another, a design section explains the first
    # requirement, the same section explains a module, a function implements the first requirement, and a test tests
    # each requirement. Git knows who the reviewer is.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)

    # Step: review every link, with `cairn accept --cause` for `REQ-ACC-001`, `REQ-ACC-002` and
    # `design#tolerances`. Then open `cairn.lock`.
    review_every_link(tmp_path)
    entries = tomllib.loads(read_file(tmp_path, "cairn.lock"))["link"]

    # Expected: each entry names its ends as the table of the requirement says. For `refines`, `implements` and
    # `tests`, and for the section that explains a requirement, the requirement is upstream. For the section that
    # explains the module, the section is upstream.
    assert [(entry["downstream"], entry["relation"], entry["upstream"]) for entry in entries] == [
        ("REQ-ACC-002", "refines", "REQ-ACC-001"),
        ("design#tolerances", "explains", "REQ-ACC-001"),
        ("src/accuracy.py", "explains", "design#tolerances"),
        ("src/accuracy.py::within_tolerance", "implements", "REQ-ACC-001"),
        ("tests/test_accuracy.py::test_the_boundary_passes", "tests", "REQ-ACC-002"),
        ("tests/test_accuracy.py::test_the_larger_tolerance_is_applied", "tests", "REQ-ACC-001"),
    ]


# The default rules.


def test_a_changed_requirement_makes_every_link_it_is_upstream_of_suspect(tmp_path: Path) -> None:
    """By default, a changed requirement makes suspect the links of what refines, explains, implements and tests it.

    Tests [[REQ-RUL-003]].
    """
    # Setup: a repository with a requirement that a second requirement refines, a design section explains, a function
    # implements and a test tests. Git knows who the reviewer is, and every link has been reviewed.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the first requirement's statement, change `larger` to `smaller`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    result = cairn(tmp_path, "status")

    # Expected: the four links to that requirement are suspect.
    assert "    suspect          REQ-ACC-002 refines REQ-ACC-001\n" in result.output
    assert "    suspect          design#tolerances explains REQ-ACC-001\n" in result.output
    assert "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output
    assert (
        "    suspect          tests/test_accuracy.py::test_the_larger_tolerance_is_applied tests REQ-ACC-001\n"
    ) in result.output


def test_changed_code_that_implements_a_requirement_only_warns(tmp_path: Path) -> None:
    """By default, a change to code that implements a requirement makes the link warned, not suspect.

    Tests [[REQ-RUL-003]].
    """
    # Setup: a repository with a function that implements a requirement. Git knows who the reviewer is, and every link
    # has been reviewed.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the function, change `return value` to `return abs(value)`. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE.replace("return value", "return abs(value)")})
    result = cairn(tmp_path, "status")

    # Expected: one link waits, the function's, and it is warned.
    assert "1 link waits for someone, under 1 cause (1 warned)." in result.output
    assert "    warned           src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output


def test_a_changed_test_makes_its_link_suspect(tmp_path: Path) -> None:
    """By default, a change to a test makes its link to the requirement it tests suspect.

    Tests [[REQ-RUL-003]].
    """
    # Setup: a repository with a test that tests a requirement. Git knows who the reviewer is, and every link has been
    # reviewed.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the first test, change `assert True` to `assert 1 == 1`. Then run `cairn status`.
    write_files(tmp_path, {"tests/test_accuracy.py": TESTS.replace("assert True", "assert 1 == 1")})
    result = cairn(tmp_path, "status")

    # Expected: one link waits, that test's, and it is suspect.
    assert "1 link waits for someone, under 1 cause (1 suspect)." in result.output
    assert (
        "    suspect          tests/test_accuracy.py::test_the_larger_tolerance_is_applied tests REQ-ACC-001\n"
    ) in result.output


def test_a_changed_doc_section_makes_its_link_to_the_code_it_explains_suspect(tmp_path: Path) -> None:
    """By default, a changed doc section makes its link to the code it explains suspect, and no other link.

    Tests [[REQ-RUL-003]].
    """
    # Setup: a repository with a design section that explains a requirement and also explains a module. Git knows who
    # the reviewer is, and every link has been reviewed.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the design section, change `computed` to `worked out`. Then run `cairn status`.
    write_files(tmp_path, {"docs/design.md": DESIGN.replace("computed", "worked out")})
    result = cairn(tmp_path, "status")

    # Expected: one link waits: the section's link to the module, where the section is the upstream end. Its link to
    # the requirement, where it is the downstream end, is not listed.
    assert "1 link waits for someone, under 1 cause (1 suspect)." in result.output
    assert "    suspect          src/accuracy.py explains design#tolerances\n" in result.output


def test_a_change_at_an_end_no_rule_watches_leaves_the_link_quiet(tmp_path: Path) -> None:
    """A change at an end no default rule watches leaves the link quiet: a changed refining requirement, for `refines`.

    Tests [[REQ-RUL-003]].
    """
    # Setup: a repository with a requirement that refines another and has a test of its own. Git knows who the
    # reviewer is, and every link has been reviewed.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the statement of the second requirement, the one that refines, change `passes` to `always passes`.
    # Then run `cairn status`.
    write_files(
        tmp_path, {"docs/spec/accuracy.md": SPEC.replace("The boundary passes.", "The boundary always passes.")}
    )
    result = cairn(tmp_path, "status")

    # Expected: one link waits: the test of the second requirement, of which that requirement is the upstream end. The
    # `refines` link, of which it is the downstream end, is not listed.
    assert "1 link waits for someone, under 1 cause (1 suspect)." in result.output
    assert "    suspect          tests/test_accuracy.py::test_the_boundary_passes tests REQ-ACC-002\n" in result.output
    assert "refines" not in result.output


# One hop.


def test_a_suspect_link_does_not_make_other_links_suspect(tmp_path: Path) -> None:
    """Suspicion goes one hop: when a requirement changes, the test of a requirement that refines it stays quiet.

    Tests [[REQ-RUL-004]].
    """
    # Setup: a repository where a second requirement refines the first, and each has a test of its own. Git knows who
    # the reviewer is, and every link has been reviewed.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the first requirement's statement, change `larger` to `smaller`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    result = cairn(tmp_path, "status")

    # Expected: the `refines` link of the second requirement is suspect, and it stops there: four links wait, all to
    # the first requirement, and the test of the second requirement is not among them.
    assert "4 links wait for someone, under 1 cause (4 suspect)." in result.output
    assert "    suspect          REQ-ACC-002 refines REQ-ACC-001\n" in result.output
    assert "test_the_boundary_passes" not in result.output


# Rules in `cairn.toml`.


IMPLEMENTING_CODE_MAKES_LINKS_SUSPECT = """\
docs_root = "docs"

[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'

[[rule]]
relation = "implements"
watches = "downstream"
level = "suspect"
"""


def test_a_rule_in_the_config_replaces_the_default_for_its_relation_and_end(tmp_path: Path) -> None:
    """A `[[rule]]` in `cairn.toml` replaces the default: with one for implementing code, a code change is suspect.

    Tests [[REQ-RUL-001]].
    """
    # Setup: the same repository, with a rule added to `cairn.toml` that sets the level for the downstream end of
    # `implements` to `suspect`, where the default is `warn`. Git knows who the reviewer is, and every link has been
    # reviewed.
    make_repository(tmp_path, {**FILES, "cairn.toml": IMPLEMENTING_CODE_MAKES_LINKS_SUSPECT})
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the function, change `return value` to `return abs(value)`. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE.replace("return value", "return abs(value)")})
    result = cairn(tmp_path, "status")

    # Expected: the function's link is suspect, where the default rules would only warn.
    assert "1 link waits for someone, under 1 cause (1 suspect)." in result.output
    assert "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output


IMPLEMENTING_CODE_IS_NOT_WATCHED = """\
docs_root = "docs"

[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'

[[rule]]
relation = "implements"
watches = "downstream"
level = "none"
"""


def test_a_rule_with_the_level_none_stops_an_end_from_being_watched(tmp_path: Path) -> None:
    """A rule whose level is `none` stops that end from being watched: a change there leaves the link quiet.

    Tests [[REQ-RUL-001]].
    """
    # Setup: the same repository, with a rule added to `cairn.toml` that sets the level for the downstream end of
    # `implements` to `none`. Git knows who the reviewer is, and every link has been reviewed.
    make_repository(tmp_path, {**FILES, "cairn.toml": IMPLEMENTING_CODE_IS_NOT_WATCHED})
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the function, change `return value` to `return abs(value)`. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE.replace("return value", "return abs(value)")})
    result = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert result.output == NOTHING_WAITS


def test_a_rule_leaves_the_other_end_of_its_relation_as_it_was(tmp_path: Path) -> None:
    """A rule for one end of `implements` leaves the default for its other end: a changed requirement is still suspect.

    Tests [[REQ-RUL-001]].
    """
    # Setup: the same repository, with the rule that sets the level for the downstream end of `implements` to `none`.
    # Git knows who the reviewer is, and every link has been reviewed.
    make_repository(tmp_path, {**FILES, "cairn.toml": IMPLEMENTING_CODE_IS_NOT_WATCHED})
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the first requirement's statement, change `larger` to `smaller`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    result = cairn(tmp_path, "status")

    # Expected: the function's link is suspect, as by default: the rule changed nothing at the upstream end.
    assert "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output


TESTS_ONLY_WARN_AT_BOTH_ENDS = """\
docs_root = "docs"

[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'

[[rule]]
relation = "tests"
watches = "both"
level = "warn"
"""


def test_a_rule_that_watches_both_ends_sets_the_level_at_both(tmp_path: Path) -> None:
    """A rule that watches `both` ends sets the level at both: with `tests` at `warn`, either change only warns.

    Tests [[REQ-RUL-001]].
    """
    # Setup: the same repository, with a rule added to `cairn.toml` that sets the level for both ends of `tests` to
    # `warn`, where the default is `suspect`. Git knows who the reviewer is, and every link has been reviewed.
    make_repository(tmp_path, {**FILES, "cairn.toml": TESTS_ONLY_WARN_AT_BOTH_ENDS})
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the first test, change `assert True` to `assert 1 == 1`. Then run `cairn status`.
    write_files(tmp_path, {"tests/test_accuracy.py": TESTS.replace("assert True", "assert 1 == 1")})
    after_the_test = cairn(tmp_path, "status")

    # Expected: the test's link is warned.
    assert (
        "    warned           tests/test_accuracy.py::test_the_larger_tolerance_is_applied tests REQ-ACC-001\n"
    ) in after_the_test.output

    # Step: put the test back as it was. In the first requirement's statement, change `larger` to `smaller`. Then run
    # `cairn status`.
    write_files(
        tmp_path,
        {"tests/test_accuracy.py": TESTS, "docs/spec/accuracy.md": SPEC.replace("larger", "smaller")},
    )
    after_the_requirement = cairn(tmp_path, "status")

    # Expected: the test's link is warned again, while the function's link is suspect, as by default.
    assert (
        "    warned           tests/test_accuracy.py::test_the_larger_tolerance_is_applied tests REQ-ACC-001\n"
    ) in after_the_requirement.output
    assert (
        "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    ) in after_the_requirement.output


# Explaining a result.


def test_explain_names_the_end_that_changed_and_the_rule_for_a_suspect_link(tmp_path: Path) -> None:
    """For a suspect link, `cairn explain` names the end that changed and the rule that made the link suspect.

    Tests [[REQ-RUL-005]].
    """
    # Setup: a repository with a function that implements a requirement. Git knows who the reviewer is, and every link
    # has been reviewed.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the first requirement's statement, change `larger` to `smaller`. Then run
    # `cairn explain REQ-ACC-001 src/accuracy.py::within_tolerance`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    result = cairn(tmp_path, "explain", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: the link, that it is suspect and needs a clearance, that its upstream end, the requirement, changed,
    # and that the rule for `implements` at the upstream end says `suspect`.
    assert "src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output
    assert "  suspect, needs clearance; cause: REQ-ACC-001\n" in result.output
    assert "  REQ-ACC-001 (upstream) changed: " in result.output
    assert "the rule for implements at the upstream end says suspect\n" in result.output


def test_explain_names_the_end_that_changed_and_the_rule_for_a_warned_link(tmp_path: Path) -> None:
    """For a warned link, `cairn explain` names the end that changed and the rule that made the link warned.

    Tests [[REQ-RUL-005]].
    """
    # Setup: a repository with a function that implements a requirement. Git knows who the reviewer is, and every link
    # has been reviewed.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    review_every_link(tmp_path)

    # Step: in the function, change `return value` to `return abs(value)`. Then run
    # `cairn explain REQ-ACC-001 src/accuracy.py::within_tolerance`.
    write_files(tmp_path, {"src/accuracy.py": CODE.replace("return value", "return abs(value)")})
    result = cairn(tmp_path, "explain", "REQ-ACC-001", "src/accuracy.py::within_tolerance")

    # Expected: the link, that it is warned and ready for review, that its downstream end, the function, changed, and
    # that the rule for `implements` at the downstream end says `warn`.
    assert "src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output
    assert "  warned, ready for review; cause: src/accuracy.py::within_tolerance\n" in result.output
    assert "  src/accuracy.py::within_tolerance (downstream) changed: " in result.output
    assert "the rule for implements at the downstream end says warn\n" in result.output
