"""Requirement tests for `cairn impact` and `cairn status`.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository, set_git_identity, write_files

# impact.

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

# A function that implements the first requirement.
CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

# A test of the first requirement.
TESTS = '''\
def test_the_larger_tolerance_is_applied():
    """The larger of the two tolerances is applied.

    Tests [[REQ-ACC-001]].
    """
'''

FILES = {
    "cairn.toml": CONFIG,
    "docs/spec/accuracy.md": SPEC,
    "docs/design.md": DESIGN,
    "src/accuracy.py": CODE,
    "tests/test_accuracy.py": TESTS,
}


def test_impact_lists_the_links_a_change_to_a_requirement_would_make_suspect(tmp_path: Path) -> None:
    """`cairn impact` on a requirement lists every link that a change to it would make suspect, by the rules.

    Tests [[REQ-QRY-011]].
    """
    # Setup: a repository with a requirement that a second requirement refines, a design section explains, a function
    # implements and a test tests.
    make_repository(tmp_path, FILES)

    # Step: run `cairn impact REQ-ACC-001`.
    result = cairn(tmp_path, "impact", "REQ-ACC-001")

    # Expected: the four links to the requirement, each as one that would become suspect.
    assert result.output == (
        "A change to REQ-ACC-001 would make 4 links suspect or warned:\n"
        "  suspect  REQ-ACC-002 refines REQ-ACC-001\n"
        "  suspect  design#tolerances explains REQ-ACC-001\n"
        "  suspect  src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
        "  suspect  tests/test_accuracy.py::test_the_larger_tolerance_is_applied tests REQ-ACC-001\n"
    )


def test_impact_gives_the_level_of_the_rule_for_the_end_the_node_is_at(tmp_path: Path) -> None:
    """`cairn impact` gives the level of the rule for the node's end: for implementing code, the link would be warned.

    Tests [[REQ-QRY-011]].
    """
    # Setup: a repository with a function that implements a requirement. By default a change to implementing code
    # only warns.
    make_repository(tmp_path, FILES)

    # Step: run `cairn impact src/accuracy.py::within_tolerance`.
    result = cairn(tmp_path, "impact", "src/accuracy.py::within_tolerance")

    # Expected: the function's one link, with the level `warn`.
    assert result.output == (
        "A change to src/accuracy.py::within_tolerance would make 1 link suspect or warned:\n"
        "  warn     src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    )


def test_impact_lists_nothing_for_a_node_that_no_rule_watches(tmp_path: Path) -> None:
    """`cairn impact` on a node whose links are not watched from its end says a change would disturb no link.

    Tests [[REQ-QRY-011]].
    """
    # Setup: a repository with a requirement that refines another. By default a `refines` link is watched only from
    # the refined requirement's end.
    make_repository(tmp_path, FILES)

    # Step: run `cairn impact REQ-ACC-002`, the requirement that refines.
    result = cairn(tmp_path, "impact", "REQ-ACC-002")

    # Expected: no link would become suspect or warned.
    assert result.output == "A change to REQ-ACC-002 would make no link suspect or warned.\n"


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


def test_impact_applies_the_rules_of_the_config(tmp_path: Path) -> None:
    """`cairn impact` applies the rules as `cairn.toml` sets them: with a rule for implementing code, it says suspect.

    Tests [[REQ-QRY-011]].
    """
    # Setup: the same repository, with a rule added to `cairn.toml` that makes a link suspect when the code that
    # implements a requirement changes.
    make_repository(tmp_path, {**FILES, "cairn.toml": IMPLEMENTING_CODE_MAKES_LINKS_SUSPECT})

    # Step: run `cairn impact src/accuracy.py::within_tolerance`.
    result = cairn(tmp_path, "impact", "src/accuracy.py::within_tolerance")

    # Expected: the function's link, now with the level `suspect`.
    assert result.output == (
        "A change to src/accuracy.py::within_tolerance would make 1 link suspect or warned:\n"
        "  suspect  src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    )


# status.

# Two requirements that do not refine each other.
TWO_REQUIREMENTS = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Rounding rule {#REQ-ACC-002}

Round every reading.
"""

# Four functions. Three link a requirement; the fourth links nothing yet.
FOUR_FUNCTIONS = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value < 1


def rounded(value):
    """Round a reading, as [[REQ-ACC-002]] says."""
    return round(value)


def checked(value):
    """Check the boundary, as [[REQ-ACC-002]] says."""
    return value == 0


def scaled(value):
    """Scale a reading."""
    return value * 2
'''


def test_status_lists_suspect_and_warned_links_and_links_added_and_removed(tmp_path: Path) -> None:
    """`cairn status` lists every link that waits: suspect links, warned links, and links that were added or removed.

    Tests [[REQ-QRY-012]].
    """
    # Setup: a repository with two requirements and four functions, of which three implement a requirement. Git knows
    # who the reviewer is, and the three links have been reviewed with `cairn accept --cause` for each requirement.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": TWO_REQUIREMENTS, "src/accuracy.py": FOUR_FUNCTIONS}
    )
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-002")

    # Step: make four changes. In the first requirement's statement, change `larger` to `smaller`. In the function
    # `rounded`, change `round(value)` to `round(value, 1)`. Take the link out of the docstring of `checked`. Write a
    # link to the first requirement in the docstring of `scaled`. Then run `cairn status`.
    with_three_edits = (
        FOUR_FUNCTIONS.replace("return round(value)", "return round(value, 1)")
        .replace("Check the boundary, as [[REQ-ACC-002]] says.", "Check the boundary.")
        .replace("Scale a reading.", "Scale a reading, as [[REQ-ACC-001]] says.")
    )
    write_files(
        tmp_path,
        {"docs/spec/accuracy.md": TWO_REQUIREMENTS.replace("larger", "smaller"), "src/accuracy.py": with_three_edits},
    )
    result = cairn(tmp_path, "status")

    # Expected: four links wait. The link to the changed requirement is suspect and the removed link is removed, and
    # both need a clearance. The new link is added and the link from the changed function is warned, and both are
    # ready for review.
    assert result.output == (
        "4 links wait for someone, under 3 causes (1 added, 1 removed, 1 suspect, 1 warned).\n"
        "\n"
        "Needs clearance (2):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
        "  REQ-ACC-002  Rounding rule\n"
        "    removed          src/accuracy.py::checked implements REQ-ACC-002\n"
        "\n"
        "Ready for review (2):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    added            src/accuracy.py::scaled implements REQ-ACC-001\n"
        "  src/accuracy.py::rounded  rounded\n"
        "    warned           src/accuracy.py::rounded implements REQ-ACC-002\n"
    )


def test_status_lists_a_cleared_link_as_ready_for_review(tmp_path: Path) -> None:
    """`cairn status` lists a link whose clearance waits for review under what is ready for review.

    Tests [[REQ-QRY-012]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is, and the
    # link has been reviewed. The requirement's statement has then been changed, so the link is suspect.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": TWO_REQUIREMENTS, "src/accuracy.py": CODE}
    )
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    write_files(tmp_path, {"docs/spec/accuracy.md": TWO_REQUIREMENTS.replace("larger", "smaller")})

    # Step: clear the link, with `cairn clear REQ-ACC-001 src/accuracy.py::within_tolerance --kind no-impact --reason
    # "the tolerance is applied by the caller"`. Then run `cairn status`.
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
    result = cairn(tmp_path, "status")

    # Expected: the link is listed under what is ready for review.
    assert result.output == (
        "1 link waits for someone, under 1 cause (1 suspect).\n"
        "\n"
        "Ready for review (1):\n"
        "  REQ-ACC-001  Tolerance rule\n"
        "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    )


def test_status_says_so_when_nothing_waits(tmp_path: Path) -> None:
    """When every link has been reviewed and nothing has changed since, `cairn status` says so in one line.

    Tests [[REQ-QRY-012]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is, and the
    # link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": TWO_REQUIREMENTS, "src/accuracy.py": CODE}
    )
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: run `cairn status`.
    result = cairn(tmp_path, "status")

    # Expected: one line that says nothing waits; the exit code is 0.
    assert result.output == "Every tracked link is reviewed and nothing has changed since.\n"
    assert result.exit_code == 0
