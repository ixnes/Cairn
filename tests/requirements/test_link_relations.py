"""Requirement tests for the relations of links: which links are tracked, and which relation each one gets.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants above the tests
that use them.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository, write_files

# One requirement, and a second that refines it.
SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]

The boundary passes.
"""

# One requirement and nothing else.
ONE_REQUIREMENT = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""

# A design section that explains the first requirement.
DESIGN = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-001]]

Two tolerances are computed.
"""

# A function that links the first requirement in its docstring.
CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

# A test that links the first requirement.
TESTS = '''\
def test_the_larger_tolerance_is_applied():
    """The larger of the two tolerances is applied.

    Tests [[REQ-ACC-001]].
    """
'''

# A notes page that mentions the first requirement in a sentence.
NOTES = """\
# Notes

See [[REQ-ACC-001]].
"""


# Tracked links and references.


def test_a_link_with_a_relation_is_tracked_and_any_other_link_is_a_reference(tmp_path: Path) -> None:
    """A link that `implements`, `tests`, `refines` or `explains` is tracked and shown with its relation; others refer.

    Tests [[REQ-LNK-005]].
    """
    # Setup: a repository with a requirement that a second requirement refines, a design section explains, a function
    # implements and a test tests, and that a notes page mentions in a sentence.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/design.md": DESIGN,
            "docs/notes.md": NOTES,
            "src/accuracy.py": CODE,
            "tests/test_accuracy.py": TESTS,
        },
    )

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: cairn counts four tracked links and one reference.
    assert "4 tracked links, 1 references" in checked.output

    # Step: run `cairn show REQ-ACC-001`.
    shown = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the four are listed as links, each with its relation, and the notes page as a reference.
    assert "  explained by design#tolerances  (written at docs/design.md:4)\n" in shown.output
    assert "  implemented by src/accuracy.py::within_tolerance  (written at src/accuracy.py:2)\n" in shown.output
    assert "  refined by REQ-ACC-002  (written at docs/spec/accuracy.md:8)\n" in shown.output
    assert (
        "  tested by tests/test_accuracy.py::test_the_larger_tolerance_is_applied  "
        "(written at tests/test_accuracy.py:4)\n"
    ) in shown.output
    assert "Referenced from:\n  notes#notes  at docs/notes.md:3\n" in shown.output


def test_a_reference_never_waits_for_review(tmp_path: Path) -> None:
    """A reference is never offered for review, and a change to what it points at does not make it suspect.

    Tests [[REQ-LNK-006]].
    """
    # Setup: a repository with a requirement, and a notes page that mentions it in a sentence, which is a reference.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_REQUIREMENT, "docs/notes.md": NOTES})

    # Step: run `cairn status`.
    at_first = cairn(tmp_path, "status")

    # Expected: nothing waits: the reference is not listed as a new link to review.
    assert at_first.output == "Every tracked link is reviewed and nothing has changed since.\n"

    # Step: in the requirement's statement, change `larger` to `smaller`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": ONE_REQUIREMENT.replace("larger", "smaller")})
    after_the_change = cairn(tmp_path, "status")

    # Expected: still nothing waits: the change to the requirement did not make the reference suspect.
    assert after_the_change.output == "Every tracked link is reviewed and nothing has changed since.\n"


# The relation a link gets from where it is written.


def test_a_link_in_the_prose_of_a_doc_is_a_reference(tmp_path: Path) -> None:
    """A link in the running text of a doc is a reference, even when it points at a requirement.

    Tests [[REQ-LNK-007]].
    """
    # Setup: a repository with a requirement, and a notes page that names it in a sentence.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_REQUIREMENT, "docs/notes.md": NOTES})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn counts no tracked link and one reference.
    assert "0 tracked links, 1 references" in result.output


A_MODULE_THAT_LINKS_A_PAGE_AND_ANOTHER_MODULE = '''\
"""Accuracy checks. The background is on [[notes]], and the rounding is in [[src/rounding.py]]."""
'''

A_PAGE_WITH_NO_LINKS = """\
# Notes

Why the tolerances are what they are.
"""

ANOTHER_MODULE = '''\
"""Rounding."""
'''


def test_a_link_in_code_to_a_doc_or_to_other_code_is_a_reference(tmp_path: Path) -> None:
    """A link in code that points at anything but a requirement, such as a doc page or another module, is a reference.

    Tests [[REQ-LNK-007]].
    """
    # Setup: a repository with a Python module whose docstring links a notes page and another module.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "docs/notes.md": A_PAGE_WITH_NO_LINKS,
            "src/accuracy.py": A_MODULE_THAT_LINKS_A_PAGE_AND_ANOTHER_MODULE,
            "src/rounding.py": ANOTHER_MODULE,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn counts no tracked link and two references.
    assert "0 tracked links, 2 references" in result.output


def test_code_that_links_a_requirement_implements_it(tmp_path: Path) -> None:
    """A link to a requirement from code that is not a test is `implements`.

    Tests [[REQ-LNK-016]].
    """
    # Setup: a repository with a requirement, and a function that names it in its docstring.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_REQUIREMENT, "src/accuracy.py": CODE})

    # Step: run `cairn show src/accuracy.py::within_tolerance`.
    function = cairn(tmp_path, "show", "src/accuracy.py::within_tolerance")

    # Expected: the function implements the requirement.
    assert "  implements REQ-ACC-001  (written at src/accuracy.py:2)\n" in function.output

    # Step: run `cairn show REQ-ACC-001`.
    requirement = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the requirement is implemented by the function.
    assert "  implemented by src/accuracy.py::within_tolerance  (written at src/accuracy.py:2)\n" in requirement.output


def test_a_test_that_links_a_requirement_tests_it(tmp_path: Path) -> None:
    """A link to a requirement from a test is `tests`.

    Tests [[REQ-LNK-017]].
    """
    # Setup: a repository with a requirement, and a test function, in a test file, that names it in its docstring.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_REQUIREMENT, "tests/test_accuracy.py": TESTS}
    )

    # Step: run `cairn show tests/test_accuracy.py::test_the_larger_tolerance_is_applied`.
    test = cairn(tmp_path, "show", "tests/test_accuracy.py::test_the_larger_tolerance_is_applied")

    # Expected: the test tests the requirement.
    assert "  tests REQ-ACC-001  (written at tests/test_accuracy.py:4)\n" in test.output

    # Step: run `cairn show REQ-ACC-001`.
    requirement = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the requirement is tested by the test.
    assert (
        "  tested by tests/test_accuracy.py::test_the_larger_tolerance_is_applied  "
        "(written at tests/test_accuracy.py:4)\n"
    ) in requirement.output


def test_a_link_on_a_refines_line_refines(tmp_path: Path) -> None:
    """A link on a requirement's `refines:` line is `refines`: the requirement refines the one it names.

    Tests [[REQ-LNK-018]].
    """
    # Setup: a repository with two requirements, the second of which has a `refines:` line naming the first.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn show REQ-ACC-002`.
    second = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: the second requirement refines the first.
    assert "  refines REQ-ACC-001  (written at docs/spec/accuracy.md:8)\n" in second.output

    # Step: run `cairn show REQ-ACC-001`.
    first = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the first requirement is refined by the second.
    assert "  refined by REQ-ACC-002  (written at docs/spec/accuracy.md:8)\n" in first.output


def test_a_link_on_an_explains_line_explains(tmp_path: Path) -> None:
    """A link on a doc section's `explains:` line is `explains`: the section explains what it names.

    Tests [[REQ-LNK-018]].
    """
    # Setup: a repository with a requirement, and a design section with an `explains:` line that names it.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_REQUIREMENT, "docs/design.md": DESIGN}
    )

    # Step: run `cairn show design#tolerances`.
    section = cairn(tmp_path, "show", "design#tolerances")

    # Expected: the section explains the requirement.
    assert "  explains REQ-ACC-001  (written at docs/design.md:4)\n" in section.output

    # Step: run `cairn show REQ-ACC-001`.
    requirement = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the requirement is explained by the section.
    assert "  explained by design#tolerances  (written at docs/design.md:4)\n" in requirement.output


A_REQUIREMENT_THAT_REFINES_A_PAGE = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
refines: [[notes]]

Apply the larger tolerance.
"""


def test_a_refines_line_that_names_something_other_than_a_requirement_is_an_error(tmp_path: Path) -> None:
    """A `refines:` line that names a doc page is an error, because a requirement can only refine a requirement.

    Tests [[REQ-LNK-018]].
    """
    # Setup: a repository with a requirement whose `refines:` line names the notes page.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": A_REQUIREMENT_THAT_REFINES_A_PAGE,
            "docs/notes.md": A_PAGE_WITH_NO_LINKS,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at the `refines:` line says it cannot link a requirement to a page; the exit code is 1.
    assert "docs/spec/accuracy.md:4: error: refines: link cannot link a requirement to a page 'notes'" in result.output
    assert result.exit_code == 1


A_SECTION_THAT_EXPLAINS_A_SECTION = """\
# Design

## Tolerances {#tolerances}
explains: [[design#rounding]]

Two tolerances are computed.

## Rounding {#rounding}

Readings are rounded.
"""


def test_an_explains_line_that_names_another_doc_section_is_an_error(tmp_path: Path) -> None:
    """An `explains:` line that names a doc section is an error: a doc explains requirements and code, not docs.

    Tests [[REQ-LNK-018]].
    """
    # Setup: a repository with a design page whose first section has an `explains:` line naming its second section.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "docs/design.md": A_SECTION_THAT_EXPLAINS_A_SECTION,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at the `explains:` line says it cannot link a section to a section; the exit code is 1.
    assert (
        "docs/design.md:4: error: explains: link cannot link a section to a section 'design#rounding'"
    ) in result.output
    assert result.exit_code == 1


A_PLAIN_DESIGN_SECTION = """\
# Design

## Tolerances {#tolerances}

Two tolerances are computed.
"""

A_MODULE_WITH_A_DESIGN_LINE = '''\
"""Accuracy checks.

Design: [[design#tolerances]]
"""
'''

A_TEST_WITH_A_DESIGN_LINE = '''\
def test_both_tolerances_are_computed():
    """Both tolerances are computed before one is chosen.

    Design: [[design#tolerances]]
    """
'''


def test_a_design_line_names_the_doc_that_explains_a_module_or_a_test(tmp_path: Path) -> None:
    """A link on a `Design:` line in the docstring of a module or of a test is `explains`: that doc explains the code.

    Tests [[REQ-LNK-019]].
    """
    # Setup: a repository with a design section, a module whose docstring has a `Design:` line that names the section,
    # and a test whose docstring has one too.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "docs/design.md": A_PLAIN_DESIGN_SECTION,
            "src/accuracy.py": A_MODULE_WITH_A_DESIGN_LINE,
            "tests/test_accuracy.py": A_TEST_WITH_A_DESIGN_LINE,
        },
    )

    # Step: run `cairn show design#tolerances`.
    result = cairn(tmp_path, "show", "design#tolerances")

    # Expected: the section explains the module and the test, each link written at its `Design:` line.
    assert "  explains src/accuracy.py  (written at src/accuracy.py:3)\n" in result.output
    assert (
        "  explains tests/test_accuracy.py::test_both_tolerances_are_computed  (written at tests/test_accuracy.py:4)\n"
    ) in result.output


A_DESIGN_LINE_THAT_NAMES_A_REQUIREMENT = '''\
"""Accuracy checks.

Design: [[REQ-ACC-001]]
"""
'''


def test_a_design_line_that_names_a_requirement_is_an_error(tmp_path: Path) -> None:
    """A `Design:` line that names a requirement is an error, because only a doc can explain code.

    Tests [[REQ-LNK-019]].
    """
    # Setup: a repository with a requirement, and a module whose `Design:` line names the requirement.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "src/accuracy.py": A_DESIGN_LINE_THAT_NAMES_A_REQUIREMENT,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at the `Design:` line says it cannot link a module to a requirement; the exit code is 1.
    assert (
        "src/accuracy.py:3: error: Design: link cannot link a module to a requirement 'REQ-ACC-001'"
    ) in result.output
    assert result.exit_code == 1


# A relation written out.


A_SENTENCE_THAT_SAYS_IT_EXPLAINS = """\
# Notes

This page is about [[REQ-ACC-001]]{explains}.
"""


def test_a_relation_written_after_a_link_overrides_what_its_place_would_give(tmp_path: Path) -> None:
    """`{explains}` right after a link in the text of a doc makes it a tracked `explains` link, not a reference.

    Tests [[REQ-LNK-008]].
    """
    # Setup: a repository with a requirement, and a notes page that names it in a sentence, with `{explains}` right
    # after the link. Without the braces, that link would be a reference.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "docs/notes.md": A_SENTENCE_THAT_SAYS_IT_EXPLAINS,
        },
    )

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: cairn counts one tracked link and no reference.
    assert "1 tracked links, 0 references" in checked.output

    # Step: run `cairn show REQ-ACC-001`.
    shown = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the requirement is explained by the notes page.
    assert "  explained by notes#notes  (written at docs/notes.md:3)\n" in shown.output


A_RELATION_CAIRN_DOES_NOT_KNOW = """\
# Notes

This page is about [[REQ-ACC-001]]{verifies}.
"""


def test_a_relation_cairn_does_not_know_is_an_error(tmp_path: Path) -> None:
    """A relation after a link that is not one of cairn's relations is reported as an error at the link.

    Tests [[REQ-LNK-008]].
    """
    # Setup: a repository with a requirement, and a notes page that names it with `{verifies}` right after the link.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "docs/notes.md": A_RELATION_CAIRN_DOES_NOT_KNOW,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at the link's line says `verifies` is an unknown relation; the exit code is 1.
    assert "docs/notes.md:3: error: unknown relation 'verifies'" in result.output
    assert result.exit_code == 1


A_DOC_THAT_SAYS_IT_TESTS = """\
# Notes

This page checks [[REQ-ACC-001]]{tests}.
"""


def test_a_relation_that_cannot_hold_between_the_two_ends_is_an_error(tmp_path: Path) -> None:
    """A written relation that cannot hold between the two kinds of node, such as a doc that `tests`, is an error.

    Tests [[REQ-LNK-008]].
    """
    # Setup: a repository with a requirement, and a notes page that names it with `{tests}` right after the link.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_REQUIREMENT, "docs/notes.md": A_DOC_THAT_SAYS_IT_TESTS},
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at the link's line says `tests` cannot link a section to a requirement; the exit code is 1.
    assert "docs/notes.md:3: error: 'tests' cannot link a section to a requirement 'REQ-ACC-001'" in result.output
    assert result.exit_code == 1


# What counts as a test.


A_TEST_FUNCTION_A_TEST_METHOD_AND_TWO_HELPERS = '''\
def test_the_larger_tolerance_is_applied():
    """The larger of the two tolerances is applied.

    Tests [[REQ-ACC-001]].
    """


class TestBoundary:
    def test_the_boundary_passes(self):
        """The boundary passes.

        Tests [[REQ-ACC-001]].
        """

    def reading(self):
        return 1


def make_reading():
    return 1
'''


def test_functions_and_methods_named_test_in_a_test_file_are_tests(tmp_path: Path) -> None:
    """In a Python file named `test_*.py`, the functions and methods whose names start with `test` are tests.

    Tests [[REQ-LNK-009]].
    """
    # Setup: a repository with `tests/test_accuracy.py`, which has a function and a method whose names start with
    # `test`.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "tests/test_accuracy.py": A_TEST_FUNCTION_A_TEST_METHOD_AND_TWO_HELPERS,
        },
    )

    # Step: run `cairn show tests/test_accuracy.py::test_the_larger_tolerance_is_applied`.
    function = cairn(tmp_path, "show", "tests/test_accuracy.py::test_the_larger_tolerance_is_applied")

    # Expected: the function is shown as a test.
    assert "tests/test_accuracy.py::test_the_larger_tolerance_is_applied  (test)\n" in function.output

    # Step: run `cairn show tests/test_accuracy.py::TestBoundary.test_the_boundary_passes`.
    method = cairn(tmp_path, "show", "tests/test_accuracy.py::TestBoundary.test_the_boundary_passes")

    # Expected: the method is shown as a test.
    assert "tests/test_accuracy.py::TestBoundary.test_the_boundary_passes  (test)\n" in method.output


A_TEST_IN_A_FILE_NAMED_WITH_A_SUFFIX = '''\
def test_the_reading_is_rounded():
    """The reading is rounded.

    Tests [[REQ-ACC-001]].
    """
'''


def test_a_file_whose_name_ends_in_test_is_a_test_file_too(tmp_path: Path) -> None:
    """A Python file named `*_test.py` is a test file as well: a function in it named `test...` is a test.

    Tests [[REQ-LNK-009]].
    """
    # Setup: a repository with `tests/accuracy_test.py`, which has a function whose name starts with `test`.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "tests/accuracy_test.py": A_TEST_IN_A_FILE_NAMED_WITH_A_SUFFIX,
        },
    )

    # Step: run `cairn show tests/accuracy_test.py::test_the_reading_is_rounded`.
    result = cairn(tmp_path, "show", "tests/accuracy_test.py::test_the_reading_is_rounded")

    # Expected: the function is shown as a test, and it tests the requirement it links.
    assert "tests/accuracy_test.py::test_the_reading_is_rounded  (test)\n" in result.output
    assert "  tests REQ-ACC-001  (written at tests/accuracy_test.py:4)\n" in result.output


A_FUNCTION_NAMED_LIKE_A_TEST_OUTSIDE_A_TEST_FILE = '''\
def test_pattern(value):
    """Check a reading against the test pattern of [[REQ-ACC-001]]."""
    return value
'''


def test_nothing_else_is_a_test(tmp_path: Path) -> None:
    """Other functions in a test file are not tests, and neither is a function named `test...` in any other file.

    Tests [[REQ-LNK-009]].
    """
    # Setup: a repository with `tests/test_accuracy.py`, which has a helper function and a helper method beside its
    # tests, and `src/accuracy.py`, which has a function called `test_pattern` that links a requirement.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "src/accuracy.py": A_FUNCTION_NAMED_LIKE_A_TEST_OUTSIDE_A_TEST_FILE,
            "tests/test_accuracy.py": A_TEST_FUNCTION_A_TEST_METHOD_AND_TWO_HELPERS,
        },
    )

    # Step: run `cairn show tests/test_accuracy.py::make_reading`, the helper function.
    helper_function = cairn(tmp_path, "show", "tests/test_accuracy.py::make_reading")

    # Expected: it is shown as a symbol, not as a test.
    assert "tests/test_accuracy.py::make_reading  (symbol)\n" in helper_function.output

    # Step: run `cairn show tests/test_accuracy.py::TestBoundary.reading`, the helper method.
    helper_method = cairn(tmp_path, "show", "tests/test_accuracy.py::TestBoundary.reading")

    # Expected: it is shown as a symbol, not as a test.
    assert "tests/test_accuracy.py::TestBoundary.reading  (symbol)\n" in helper_method.output

    # Step: run `cairn show src/accuracy.py::test_pattern`, the function outside a test file.
    outside = cairn(tmp_path, "show", "src/accuracy.py::test_pattern")

    # Expected: it is shown as a symbol, and its link to the requirement is `implements`, as for any code.
    assert "src/accuracy.py::test_pattern  (symbol)\n" in outside.output
    assert "  implements REQ-ACC-001  (written at src/accuracy.py:2)\n" in outside.output


# The same link written twice.


A_SECTION_THAT_EXPLAINS_A_MODULE = """\
# Design

## Tolerances {#tolerances}
explains: [[src/accuracy.py]]

Two tolerances are computed.
"""


def test_the_same_link_written_at_both_ends_is_one_link(tmp_path: Path) -> None:
    """A link written at both of its ends, as `explains:` in the doc and `Design:` in the code, is one tracked link.

    Tests [[REQ-LNK-010]].
    """
    # Setup: a repository with a design section whose `explains:` line names a module, and that module, whose
    # `Design:` line names the section.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_REQUIREMENT,
            "docs/design.md": A_SECTION_THAT_EXPLAINS_A_MODULE,
            "src/accuracy.py": A_MODULE_WITH_A_DESIGN_LINE,
        },
    )

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: cairn counts one tracked link, not two.
    assert "1 tracked links" in checked.output

    # Step: run `cairn show design#tolerances`.
    shown = cairn(tmp_path, "show", "design#tolerances")

    # Expected: the one link is listed with both places it is written.
    assert "  explains src/accuracy.py  (written at docs/design.md:4, src/accuracy.py:3)\n" in shown.output


# Links to a withdrawn requirement.


ONE_WITHDRAWN_AND_ONE_THAT_REFINES_IT = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
withdrawn: merged into the boundary rule

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]

The boundary passes.
"""


def test_a_tracked_link_to_a_withdrawn_requirement_is_a_warning_where_it_is_written(tmp_path: Path) -> None:
    """Each tracked link left to a withdrawn requirement is a warning at the place it is written.

    Tests [[REQ-LNK-020]].
    """
    # Setup: a repository with a withdrawn requirement that a second requirement still refines, on line 9 of the spec
    # page, and that a function still implements, on line 2 of its file.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_WITHDRAWN_AND_ONE_THAT_REFINES_IT,
            "src/accuracy.py": CODE,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: one warning for each link, at its file and line, saying to remove it. Warnings are not errors, so the
    # exit code is 0.
    assert (
        "docs/spec/accuracy.md:9: warning: REQ-ACC-002 refines the withdrawn requirement REQ-ACC-001; remove the link"
    ) in result.output
    assert (
        "src/accuracy.py:2: warning: src/accuracy.py::within_tolerance implements the withdrawn requirement "
        "REQ-ACC-001; remove the link"
    ) in result.output
    assert "0 errors, 2 warnings" in result.output
    assert result.exit_code == 0


ONE_WITHDRAWN = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
withdrawn: merged into the boundary rule

Apply the larger tolerance.
"""


def test_a_mention_of_a_withdrawn_requirement_is_not_warned_about(tmp_path: Path) -> None:
    """A page that only mentions a withdrawn requirement, which is a reference, gets no warning.

    Tests [[REQ-LNK-020]].
    """
    # Setup: a repository with a withdrawn requirement, and a notes page that names it in a sentence.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_WITHDRAWN, "docs/notes.md": NOTES})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: one reference, and no errors or warnings.
    assert "1 references; 0 errors, 0 warnings" in result.output
