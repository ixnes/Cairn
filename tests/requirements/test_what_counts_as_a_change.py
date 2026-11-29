"""Requirement tests for fingerprints: which edits to a requirement, a doc section or code count as a change.

A fingerprint is not something a user sees. What they see is whether a link they reviewed is quiet or is flagged after
an edit, so each test reviews a link, makes one edit and reads `cairn status`.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository, set_git_identity, write_files

NOTHING_WAITS = "Every tracked link is reviewed and nothing has changed since.\n"

# A requirement with a field, a statement written over two lines, and a note.
SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
tags: accuracy

Apply the larger of the absolute
and the relative tolerance.

Note: The tolerances are from the worksheet.
"""

# A function that links the requirement in its docstring, and has a comment and one line of code.
CODE = '''\
def within_tolerance(value, limit):
    """Check one point against [[REQ-ACC-001]]."""
    # Compare the size of the value with the limit.
    return abs(value) < limit
'''

# A design section that explains a module, so the section is the intent side of that link.
DESIGN = """\
# Design

## Rounding {#rounding}
explains: [[src/rounding.py]]

Readings are rounded to the nearest unit,
and a half is rounded up.
"""

ROUNDING = '''\
"""Rounding of readings."""
'''


# A requirement.


def test_rewrapping_a_requirements_statement_is_not_a_change(tmp_path: Path) -> None:
    """Rewrapping a requirement's statement, which changes only its whitespace, leaves a reviewed link quiet.

    Tests [[REQ-FP-001]].
    """
    # Setup: a repository with a requirement whose statement is written over two lines, and a function that implements
    # it. Git knows who the reviewer is, and the link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: rewrap the statement over three lines, changing no word of it. Then run `cairn status`.
    rewrapped = SPEC.replace(
        "Apply the larger of the absolute\nand the relative tolerance.",
        "Apply the larger of\nthe absolute and the\nrelative tolerance.",
    )
    write_files(tmp_path, {"docs/spec/accuracy.md": rewrapped})
    result = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert result.output == NOTHING_WAITS


def test_a_requirements_title_fields_and_notes_are_not_part_of_what_was_reviewed(tmp_path: Path) -> None:
    """Changing a requirement's title, one of its fields or one of its notes leaves a reviewed link quiet.

    Tests [[REQ-FP-001]].
    """
    # Setup: a repository with a requirement that has a title, a `tags` field, a statement and a note, and a function
    # that implements it. Git knows who the reviewer is, and the link has been reviewed with
    # `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: change the title from `Tolerance rule` to `The tolerance rule`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("### Tolerance rule", "### The tolerance rule")})
    after_the_title = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_the_title.output == NOTHING_WAITS

    # Step: change the field from `tags: accuracy` to `tags: accuracy, limits`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("tags: accuracy", "tags: accuracy, limits")})
    after_the_field = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_the_field.output == NOTHING_WAITS

    # Step: in the note, change `the worksheet` to `the new worksheet`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("the worksheet", "the new worksheet")})
    after_the_note = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_the_note.output == NOTHING_WAITS


def test_changing_a_word_of_a_requirements_statement_is_a_change(tmp_path: Path) -> None:
    """Changing a word of a requirement's statement makes a reviewed link to it suspect.

    Tests [[REQ-FP-001]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is, and the
    # link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: in the statement, change `larger` to `smaller`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    result = cairn(tmp_path, "status")

    # Expected: the link is suspect.
    assert "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in result.output


# A doc section.


def test_rewrapping_a_doc_section_or_adding_emphasis_or_a_field_is_not_a_change(tmp_path: Path) -> None:
    """Rewrapping a doc section's body, putting a word in emphasis or adding a field leaves a reviewed link quiet.

    Tests [[REQ-FP-002]].
    """
    # Setup: a repository with a design section that explains a module. Git knows who the reviewer is, and the link
    # has been reviewed with `cairn accept --cause design#rounding`.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN, "src/rounding.py": ROUNDING},
    )
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "design#rounding")

    # Step: rewrap the body so the line breaks after `rounded` and put `half` in emphasis, changing no word. Then run
    # `cairn status`.
    rewrapped = DESIGN.replace(
        "Readings are rounded to the nearest unit,\nand a half is rounded up.",
        "Readings are rounded\nto the nearest unit, and a *half* is rounded up.",
    )
    write_files(tmp_path, {"docs/design.md": rewrapped})
    after_the_rewrap = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_the_rewrap.output == NOTHING_WAITS

    # Step: add the field `tags: rounding` under the section's `explains:` line. Then run `cairn status`.
    with_a_field = DESIGN.replace("explains: [[src/rounding.py]]", "explains: [[src/rounding.py]]\ntags: rounding")
    write_files(tmp_path, {"docs/design.md": with_a_field})
    after_the_field = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_the_field.output == NOTHING_WAITS


def test_changing_a_word_of_a_doc_section_is_a_change(tmp_path: Path) -> None:
    """Changing a word of a doc section's body makes a reviewed link to the code it explains suspect.

    Tests [[REQ-FP-002]].
    """
    # Setup: a repository with a design section that explains a module. Git knows who the reviewer is, and the link
    # has been reviewed with `cairn accept --cause design#rounding`.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN, "src/rounding.py": ROUNDING},
    )
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "design#rounding")

    # Step: in the section's body, change `rounded up` to `rounded down`. Then run `cairn status`.
    write_files(tmp_path, {"docs/design.md": DESIGN.replace("rounded up", "rounded down")})
    result = cairn(tmp_path, "status")

    # Expected: the link is suspect.
    assert "    suspect          src/rounding.py explains design#rounding\n" in result.output


# Code.


def test_a_change_to_code_or_to_its_docstring_is_a_change(tmp_path: Path) -> None:
    """Changing a line of a function's code, or its docstring, is a change: a reviewed link from it is flagged.

    Tests [[REQ-FP-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is, and the
    # link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: in the function, change `<` to `<=`. Then run `cairn status`.
    with_other_code = CODE.replace("abs(value) < limit", "abs(value) <= limit")
    write_files(tmp_path, {"src/accuracy.py": with_other_code})
    after_the_code = cairn(tmp_path, "status")

    # Expected: the link is warned, which is what a change to implementing code does by default.
    assert "    warned           src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in after_the_code.output

    # Step: review the link again, with `cairn accept REQ-ACC-001 src/accuracy.py::within_tolerance`. Then run
    # `cairn status`.
    cairn(tmp_path, "accept", "REQ-ACC-001", "src/accuracy.py::within_tolerance")
    reviewed_again = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert reviewed_again.output == NOTHING_WAITS

    # Step: in the docstring, change `one point` to `one reading`. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": with_other_code.replace("one point", "one reading")})
    after_the_docstring = cairn(tmp_path, "status")

    # Expected: the link is warned again: the docstring is part of what was reviewed.
    assert (
        "    warned           src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in after_the_docstring.output
    )


def test_changing_only_whitespace_and_line_breaks_in_code_is_not_a_change(tmp_path: Path) -> None:
    """Changing only the whitespace and line breaks of code leaves a reviewed link from it quiet.

    Tests [[REQ-FP-004]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is, and the
    # link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: put each parameter of the function on a line of its own, and add spaces inside the brackets and around
    # the `<`, without adding or removing any other character. Then run `cairn status`.
    reformatted = CODE.replace(
        "def within_tolerance(value, limit):", "def within_tolerance(\n    value,\n    limit\n):"
    ).replace("abs(value) < limit", "abs( value )  <  limit")
    write_files(tmp_path, {"src/accuracy.py": reformatted})
    result = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert result.output == NOTHING_WAITS


def test_adding_editing_or_removing_a_comment_is_not_a_change(tmp_path: Path) -> None:
    """Adding a comment to code, editing one or removing one leaves a reviewed link from that code quiet.

    Tests [[REQ-FP-004]].
    """
    # Setup: a repository with a requirement and a function that implements it and has one comment. Git knows who the
    # reviewer is, and the link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: in the comment, change `the size of the value` to `the value`. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": CODE.replace("the size of the value", "the value")})
    after_editing = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_editing.output == NOTHING_WAITS

    # Step: add a second comment line, `# The limit is never negative.`, under the first. Then run `cairn status`.
    with_another = CODE.replace("with the limit.\n", "with the limit.\n    # The limit is never negative.\n")
    write_files(tmp_path, {"src/accuracy.py": with_another})
    after_adding = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_adding.output == NOTHING_WAITS

    # Step: remove the comment from the function. Then run `cairn status`.
    write_files(
        tmp_path, {"src/accuracy.py": CODE.replace("    # Compare the size of the value with the limit.\n", "")}
    )
    after_removing = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert after_removing.output == NOTHING_WAITS


A_LINK_IN_A_COMMENT = """\
# Checks one point, as [[REQ-ACC-001]] asks.
def within_tolerance(value, limit):
    return abs(value) < limit
"""


def test_editing_a_comment_that_holds_a_link_is_not_a_change(tmp_path: Path) -> None:
    """Editing the words of a comment that holds a link, and keeping the link, leaves that reviewed link quiet.

    Tests [[REQ-FP-004]].
    """
    # Setup: a repository with a requirement, and a function whose link to it is in the comment above the function.
    # Git knows who the reviewer is, and the link has been reviewed with `cairn accept --cause REQ-ACC-001`.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": A_LINK_IN_A_COMMENT}
    )
    set_git_identity(tmp_path)
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Step: in the comment, change `Checks one point` to `Checks a single reading`, leaving the link as it is. Then run
    # `cairn status`.
    write_files(
        tmp_path, {"src/accuracy.py": A_LINK_IN_A_COMMENT.replace("Checks one point", "Checks a single reading")}
    )
    result = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert result.output == NOTHING_WAITS
