"""Requirement tests for `cairn diff`, which lists what changed in intent since a git revision.

Each test commits a small repository, makes one change to it, and reads what `cairn diff` prints.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

from pathlib import Path

from support import CONFIG, cairn, commit_all, delete_file, make_repository, write_files

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}

The boundary passes.
"""

DESIGN = """\
# Design

## Tolerances {#tolerances}

Two tolerances are computed.
"""

# Two functions. The first links the first requirement; the second links nothing yet.
CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value


def rounded(value):
    """Round a reading."""
    return round(value)
'''

TESTS = '''\
def test_larger_tolerance_is_applied():
    """The larger of the two tolerances is applied.

    Tests [[REQ-ACC-001]].
    """
    assert True
'''

FILES = {
    "cairn.toml": CONFIG,
    "docs/spec/accuracy.md": SPEC,
    "docs/design.md": DESIGN,
    "src/accuracy.py": CODE,
    "tests/test_accuracy.py": TESTS,
}


# Requirements.


def test_diff_lists_a_requirement_whose_statement_changed_with_the_lines_that_changed(tmp_path: Path) -> None:
    """`cairn diff` lists a requirement whose statement changed since the revision, with the old line and the new one.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with two requirements, a design page, two functions and a test, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: in the first requirement's statement, change `larger` to `smaller`, without committing. Then run
    # `cairn diff HEAD`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: the requirement is listed as changed, with the old line marked `-` and the new one `+`; nothing else
    # is listed, and the exit code is 0.
    assert result.output == (
        "Changes in intent since HEAD:\n"
        "\n"
        "Requirements\n"
        "  changed  REQ-ACC-001  Tolerance rule\n"
        "             - Apply the larger tolerance.\n"
        "             + Apply the smaller tolerance.\n"
    )
    assert result.exit_code == 0


WITH_THE_SECOND_REQUIREMENT_REPLACED = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Rounding rule {#REQ-ACC-003}

Round every reading.
"""


def test_diff_lists_requirements_that_were_added_or_removed(tmp_path: Path) -> None:
    """`cairn diff` lists a requirement that is new since the revision as added, and one that is gone as removed.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with the requirements `REQ-ACC-001` and `REQ-ACC-002`, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: take `REQ-ACC-002` out of the spec page and write a new requirement, `REQ-ACC-003`, in its place. Then run
    # `cairn diff HEAD`.
    write_files(tmp_path, {"docs/spec/accuracy.md": WITH_THE_SECOND_REQUIREMENT_REPLACED})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: under the requirements, the old one is listed as removed and the new one as added, each with its title.
    assert (
        "Requirements\n  removed  REQ-ACC-002  Boundary rule\n  added    REQ-ACC-003  Rounding rule\n" in result.output
    )


def test_diff_compares_the_working_tree_with_the_revision_it_is_given(tmp_path: Path) -> None:
    """`cairn diff` compares with the revision it is given: a change committed since that revision is listed.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with a requirement, committed. Then, in the requirement's statement, `larger` is changed to
    # `smaller`, and that is committed too, so the working tree is the same as the last commit.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    commit_all(tmp_path, "second")

    # Step: run `cairn diff HEAD`, which names the last commit.
    since_the_last_commit = cairn(tmp_path, "diff", "HEAD")

    # Expected: cairn says nothing changed in intent.
    assert since_the_last_commit.output == "No changes in intent since HEAD.\n"

    # Step: run `cairn diff HEAD~1`, which names the commit before it.
    since_the_first_commit = cairn(tmp_path, "diff", "HEAD~1")

    # Expected: the requirement is listed as changed since `HEAD~1`.
    assert since_the_first_commit.output == (
        "Changes in intent since HEAD~1:\n"
        "\n"
        "Requirements\n"
        "  changed  REQ-ACC-001  Tolerance rule\n"
        "             - Apply the larger tolerance.\n"
        "             + Apply the smaller tolerance.\n"
    )


# Pages and doc sections.

A_NEW_PAGE = """\
# Notes

Why the tolerances are what they are.
"""


def test_diff_lists_a_page_that_was_added(tmp_path: Path) -> None:
    """`cairn diff` lists a doc page that is new since the revision as added, with the section its heading makes.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with a spec page and a design page, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: add a new page, `docs/notes.md`, with the heading `Notes` and one line of text. Then run `cairn diff HEAD`.
    write_files(tmp_path, {"docs/notes.md": A_NEW_PAGE})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: the page is listed as added under the pages, and its one section under the doc sections.
    assert result.output == (
        "Changes in intent since HEAD:\n"
        "\n"
        "Pages\n"
        "  added    notes  Notes\n"
        "\n"
        "Doc sections\n"
        "  added    notes#notes  Notes\n"
    )


def test_diff_lists_a_page_that_was_removed_with_its_sections(tmp_path: Path) -> None:
    """`cairn diff` lists a doc page whose file is gone since the revision as removed, and its sections with it.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with a design page, `docs/design.md`, that has one section, `Tolerances`, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: delete the file `docs/design.md`. Then run `cairn diff HEAD`.
    delete_file(tmp_path, "docs/design.md")
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: the page is listed as removed under the pages, and both its sections under the doc sections: the one
    # its own heading makes, and `Tolerances`.
    assert result.output == (
        "Changes in intent since HEAD:\n"
        "\n"
        "Pages\n"
        "  removed  design  Design\n"
        "\n"
        "Doc sections\n"
        "  removed  design#design  Design\n"
        "  removed  design#tolerances  Tolerances\n"
    )


def test_diff_lists_a_doc_section_whose_text_changed_with_the_lines_that_changed(tmp_path: Path) -> None:
    """`cairn diff` lists a doc section whose text changed since the revision, with the old line and the new one.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with a design page that has one section, `Tolerances`, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: in the section's text, change `computed` to `worked out`. Then run `cairn diff HEAD`.
    write_files(tmp_path, {"docs/design.md": DESIGN.replace("computed", "worked out")})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: under the doc sections, the section is listed as changed, with its old line and its new one. The
    # section that the page's own heading makes holds this one, and is listed above it with the same lines.
    assert "Doc sections\n" in result.output
    assert (
        "  changed  design#tolerances  Tolerances\n"
        "             - Two tolerances are computed.\n"
        "             + Two tolerances are worked out.\n"
    ) in result.output


# Tests and other code.


def test_diff_lists_a_test_whose_claim_changed(tmp_path: Path) -> None:
    """`cairn diff` lists a test whose docstring changed, since that is where its claim is written.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with a test whose docstring starts with the claim `The larger of the two tolerances is
    # applied.`, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: in the test's docstring, change `The larger` to `The smaller`. Then run `cairn diff HEAD`.
    write_files(tmp_path, {"tests/test_accuracy.py": TESTS.replace("The larger", "The smaller")})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: the test is listed as changed, with the old line of its docstring and the new one.
    assert result.output == (
        "Changes in intent since HEAD:\n"
        "\n"
        "Tests\n"
        "  changed  tests/test_accuracy.py::test_larger_tolerance_is_applied  test_larger_tolerance_is_applied\n"
        "             - The larger of the two tolerances is applied.\n"
        "             + The smaller of the two tolerances is applied.\n"
    )


ANOTHER_TEST_IN_ITS_PLACE = '''\
def test_the_boundary_passes():
    """A reading on the boundary passes.

    Tests [[REQ-ACC-002]].
    """
    assert True
'''


def test_diff_lists_tests_that_were_added_or_removed(tmp_path: Path) -> None:
    """`cairn diff` lists a test that is new since the revision as added, and one that is gone as removed.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with one test, `test_larger_tolerance_is_applied`, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: take the test out of its file and write another test, `test_the_boundary_passes`, in its place. Then run
    # `cairn diff HEAD`.
    write_files(tmp_path, {"tests/test_accuracy.py": ANOTHER_TEST_IN_ITS_PLACE})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: under the tests, the old test is listed as removed and the new one as added.
    assert (
        "Tests\n"
        "  removed  tests/test_accuracy.py::test_larger_tolerance_is_applied  test_larger_tolerance_is_applied\n"
        "  added    tests/test_accuracy.py::test_the_boundary_passes  test_the_boundary_passes\n"
    ) in result.output


def test_diff_does_not_list_a_change_to_the_body_of_a_test(tmp_path: Path) -> None:
    """A test's text, for `cairn diff`, is its docstring: a change to the test's body alone is not listed.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with a test whose body is `assert True`, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: in the test's body, change `assert True` to `assert 1 == 1`, leaving its docstring as it is. Then run
    # `cairn diff HEAD`.
    write_files(tmp_path, {"tests/test_accuracy.py": TESTS.replace("assert True", "assert 1 == 1")})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: cairn says nothing changed in intent.
    assert result.output == "No changes in intent since HEAD.\n"


def test_diff_does_not_list_a_change_to_code_that_is_not_a_test(tmp_path: Path) -> None:
    """Code that is not a test is not compared: a change to a function's body and docstring is not listed.

    Tests [[REQ-QRY-020]].
    """
    # Setup: a repository with a function that has a docstring and one line of code, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: in the second function, change the docstring to `Round a reading to one decimal.` and the code to
    # `return round(value, 1)`. Then run `cairn diff HEAD`.
    with_other_code = CODE.replace("Round a reading.", "Round a reading to one decimal.").replace(
        "return round(value)", "return round(value, 1)"
    )
    write_files(tmp_path, {"src/accuracy.py": with_other_code})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: cairn says nothing changed in intent.
    assert result.output == "No changes in intent since HEAD.\n"


def test_diff_says_so_when_nothing_changed_in_intent(tmp_path: Path) -> None:
    """With nothing changed since the revision, `cairn diff` says so in one line.

    Tests [[REQ-QRY-020]] and [[REQ-QRY-021]].
    """
    # Setup: a repository with requirements, a design page, code and a test, all committed, and nothing changed since.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: run `cairn diff HEAD`.
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: one line that says there are no changes in intent; the exit code is 0.
    assert result.output == "No changes in intent since HEAD.\n"
    assert result.exit_code == 0


# Links.


def test_diff_lists_tracked_links_that_were_added_or_removed(tmp_path: Path) -> None:
    """`cairn diff` lists a tracked link that is new since the revision as added, and one that is gone as removed.

    Tests [[REQ-QRY-021]].
    """
    # Setup: a repository with two requirements and two functions, the first of which links the first requirement,
    # all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: take the link out of the first function's docstring, and in the second function's write a link to the
    # second requirement. Then run `cairn diff HEAD`.
    with_other_links = CODE.replace(" against [[REQ-ACC-001]]", "").replace(
        "Round a reading.", "Round a reading, as [[REQ-ACC-002]] says."
    )
    write_files(tmp_path, {"src/accuracy.py": with_other_links})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: under the tracked links, the new link is listed as added and the old one as removed, each with its
    # relation.
    assert result.output == (
        "Changes in intent since HEAD:\n"
        "\n"
        "Tracked links\n"
        "  added    src/accuracy.py::rounded implements REQ-ACC-002\n"
        "  removed  src/accuracy.py::within_tolerance implements REQ-ACC-001\n"
    )


def test_diff_does_not_list_a_link_that_is_only_written_in_another_place(tmp_path: Path) -> None:
    """A link is compared by its ends and its relation: writing it in another place of the same function is no change.

    Tests [[REQ-QRY-021]].
    """
    # Setup: a repository with a function that links a requirement in its docstring, all committed.
    make_repository(tmp_path, FILES)
    commit_all(tmp_path, "first")

    # Step: take the link out of the function's docstring and write it in a comment inside the same function. Then
    # run `cairn diff HEAD`.
    with_the_link_in_a_comment = CODE.replace(
        '    """Check one point against [[REQ-ACC-001]]."""\n',
        '    """Check one point."""\n    # As [[REQ-ACC-001]] asks.\n',
    )
    write_files(tmp_path, {"src/accuracy.py": with_the_link_in_a_comment})
    result = cairn(tmp_path, "diff", "HEAD")

    # Expected: cairn says nothing changed in intent.
    assert result.output == "No changes in intent since HEAD.\n"
