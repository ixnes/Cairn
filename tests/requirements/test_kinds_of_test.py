"""Requirement tests for what cairn asks of a test: that it says what it is for, and how its claim is shown.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The Python files written into the scratch repositories are text here, not tests of
cairn.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""

DESIGN = """\
# Design

## Tolerances {#tolerances}

Two tolerances are computed, and the larger is applied.
"""

# One test of each kind: it links a requirement, it names a design section, it is marked internal.
ONE_TEST_OF_EACH_KIND = '''\
def test_the_larger_tolerance_is_applied():
    """The larger of the two tolerances is applied.

    Tests [[REQ-ACC-001]].
    """


def test_both_tolerances_are_computed():
    """Both tolerances are computed before one is chosen.

    Design: [[design#tolerances]]
    """


def test_the_rounding_helper_rounds_half_up():
    """The rounding helper rounds half up.

    Internal: covers a helper that no requirement or design section mentions.
    """
'''


def test_a_test_that_says_what_it_is_for_in_one_of_the_three_ways_passes_the_check(tmp_path: Path) -> None:
    """A test that links a requirement, names a design section or is marked internal with a reason is accepted.

    Tests [[REQ-LNK-014]], [[REQ-LNK-015]] and [[REQ-LNK-021]].
    """
    # Setup: a repository with a requirement, a design page, and a test file with one test of each of the three kinds.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/design.md": DESIGN,
            "tests/test_accuracy.py": ONE_TEST_OF_EACH_KIND,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn reports no errors, and the exit code is 0.
    assert "0 errors" in result.output
    assert result.exit_code == 0


A_TEST_WITH_ONLY_A_CLAIM = '''\
def test_the_boundary_passes():
    """The boundary passes."""
'''


def test_a_test_that_does_not_say_what_it_is_for_is_an_error(tmp_path: Path) -> None:
    """A test that links no requirement, names no design section and is not marked internal is an error at the test.

    Tests [[REQ-LNK-014]].
    """
    # Setup: a repository with a test file whose one test has a claim and nothing else.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "tests/test_accuracy.py": A_TEST_WITH_ONLY_A_CLAIM},
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at the test's first line names the test and the three ways to fix it, and the exit code is 1.
    assert (
        "tests/test_accuracy.py:1: error: test 'tests/test_accuracy.py::test_the_boundary_passes' links no requirement "
        "or design section; link the requirement it tests, name the design section it checks with Design:, or mark it "
        "Internal: with why"
    ) in result.output
    assert result.exit_code == 1


AN_INTERNAL_MARK_WITHOUT_A_REASON = '''\
def test_the_boundary_passes():
    """The boundary passes.

    Internal:
    """
'''


def test_an_internal_mark_without_a_reason_is_an_error(tmp_path: Path) -> None:
    """A Python test marked `Internal:` with nothing after it is an error at the test.

    Tests [[REQ-LNK-015]].
    """
    # Setup: a repository with a test file whose one test says `Internal:` and gives no reason.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "tests/test_accuracy.py": AN_INTERNAL_MARK_WITHOUT_A_REASON,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at the test's first line says the mark has no reason, and the exit code is 1.
    assert (
        "tests/test_accuracy.py:1: error: test 'tests/test_accuracy.py::test_the_boundary_passes' is marked "
        "'Internal:' without a reason"
    ) in result.output
    assert result.exit_code == 1


def test_a_requirement_is_shown_with_the_claims_of_its_tests(tmp_path: Path) -> None:
    """`cairn show` lists each test linked to a requirement with the test's claim under it.

    Tests [[REQ-QRY-016]] and [[REQ-QRY-018]].
    """
    # Setup: a repository with a requirement and a test that links it, whose docstring starts with its claim.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/design.md": DESIGN,
            "tests/test_accuracy.py": ONE_TEST_OF_EACH_KIND,
        },
    )

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the test is listed as testing the requirement, with its claim on the line under it.
    assert (
        "  tested by tests/test_accuracy.py::test_the_larger_tolerance_is_applied  "
        "(written at tests/test_accuracy.py:4)\n"
        "      claim: The larger of the two tolerances is applied.\n"
    ) in result.output


def test_a_design_section_is_shown_with_the_claims_of_the_tests_that_check_it(tmp_path: Path) -> None:
    """`cairn show` lists each test that names a design section under that section, with the test's claim.

    Tests [[REQ-QRY-016]] and [[REQ-LNK-021]].
    """
    # Setup: a repository with a design section and a test whose `Design:` line names it.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/design.md": DESIGN,
            "tests/test_accuracy.py": ONE_TEST_OF_EACH_KIND,
        },
    )

    # Step: run `cairn show design#tolerances`.
    result = cairn(tmp_path, "show", "design#tolerances")

    # Expected: the section is shown as explaining the test, with the test's claim on the line under it.
    assert (
        "  explains tests/test_accuracy.py::test_both_tolerances_are_computed  "
        "(written at tests/test_accuracy.py:11)\n"
        "      claim: Both tolerances are computed before one is chosen.\n"
    ) in result.output


A_TEST_WITH_NO_DOCSTRING = """\
def test_the_larger_tolerance_is_applied():
    # Tests [[REQ-ACC-001]].
    assert True
"""


def test_a_linked_test_with_no_docstring_is_shown_as_having_no_claim(tmp_path: Path) -> None:
    """`cairn show` lists a linked test that has no docstring with `(no claim)` under it.

    Tests [[REQ-QRY-016]] and [[REQ-QRY-018]].
    """
    # Setup: a repository with a requirement, and a test that has no docstring and links the requirement in a comment.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "tests/test_accuracy.py": A_TEST_WITH_NO_DOCSTRING},
    )

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the test is listed as testing the requirement, and the line under it says it has no claim.
    assert (
        "  tested by tests/test_accuracy.py::test_the_larger_tolerance_is_applied  "
        "(written at tests/test_accuracy.py:2)\n"
        "      (no claim)\n"
    ) in result.output


A_CLAIM_WRITTEN_OVER_TWO_LINES = '''\
def test_the_larger_tolerance_is_applied():
    """The larger of the two tolerances is applied,
    whatever order they are given in.

    Tests [[REQ-ACC-001]].
    """
'''


def test_a_claim_written_over_two_lines_is_shown_on_one(tmp_path: Path) -> None:
    """A Python test's claim is the whole first paragraph of its docstring: written over two lines, it is shown on one.

    Tests [[REQ-QRY-018]].
    """
    # Setup: a repository with a requirement and a test that links it. The first paragraph of the test's docstring is
    # written over two lines, and a blank line follows it.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "tests/test_accuracy.py": A_CLAIM_WRITTEN_OVER_TWO_LINES,
        },
    )

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the claim is the two lines joined by a space, and it stops at the blank line.
    assert (
        "  tested by tests/test_accuracy.py::test_the_larger_tolerance_is_applied  "
        "(written at tests/test_accuracy.py:5)\n"
        "      claim: The larger of the two tolerances is applied, whatever order they are given in.\n"
    ) in result.output
