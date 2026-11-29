"""Requirement tests for the language server, `cairn lsp`, driven the way an editor drives it.

Each test opens a scratch repository in an editor (`open_editor`, which starts a real `cairn lsp` there and greets it
as VS Code does), does what a person would do in the editor, and reads what the editor is told.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). Lines are counted from 1, as an editor shows them, and a cursor is named by the text
it is on. The files written into the scratch repositories are the constants below.
"""

from pathlib import Path

from lsp_client import Destination, Hover, Offer, OpenEditor, Place, Problem
from support import CONFIG, make_repository

# A spec page. The requirement's heading is on line 3.
SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""

# A design page. Line 4 explains the requirement. Line 6 links it, and links the function that implements it.
DESIGN = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-001]]

See [[REQ-ACC-001]], which [[src/accuracy.py::within_tolerance]] implements.
"""

# A module. Its one function is defined on line 4, and links the requirement on line 5.
CODE = '''\
"""Accuracy checks."""


def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

# A test file. Its one test links the requirement on line 4.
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


# Go to definition.


def test_go_to_definition_opens_the_line_the_target_is_defined_on(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Go to definition on a link opens the file and line where its target is defined.

    Tests [[REQ-EDT-008]] and [[REQ-EDT-002]].
    """
    # Setup: a repository with a requirement, whose heading is on line 3 of `docs/spec/accuracy.md`, and a design page
    # that links it on line 6. The repository is open in an editor, and so is the design page.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)
    editor.open("docs/design.md")

    # Step: go to definition on the link `[[REQ-ACC-001]]` in line 6.
    destination = editor.go_to_definition("docs/design.md", line=6, on="[[REQ-ACC-001]]")

    # Expected: the editor is sent to line 3 of `docs/spec/accuracy.md`.
    assert (destination.path, destination.line) == ("docs/spec/accuracy.md", 3)


def test_go_to_definition_on_a_link_to_code_opens_the_line_the_code_is_defined_on(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """Go to definition on a link to a function opens the line the function is defined on.

    Tests [[REQ-EDT-008]].
    """
    # Setup: a repository with a function defined on line 4 of `src/accuracy.py`, and a design page that links it on
    # line 6. The repository is open in an editor, and so is the design page.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)
    editor.open("docs/design.md")

    # Step: go to definition on the link `[[src/accuracy.py::within_tolerance]]` in line 6.
    destination = editor.go_to_definition("docs/design.md", line=6, on="[[src/accuracy.py::within_tolerance]]")

    # Expected: the editor is sent to line 4 of `src/accuracy.py`.
    assert (destination.path, destination.line) == ("src/accuracy.py", 4)


def test_go_to_definition_names_the_whole_link_so_the_editor_underlines_all_of_it(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """Go to definition anywhere on a link names the whole link, brackets included, as where it starts from.

    Without this, an editor underlines only the word under the mouse: `REQ`, `ACC` or `001`.

    Tests [[REQ-EDT-008]].
    """
    # Setup: a repository with a requirement and a design page that links it on line 6. The repository is open in an
    # editor, and so is the design page.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)
    editor.open("docs/design.md")

    # Step: go to definition with the cursor on `REQ-ACC-001`, where the ID starts inside the link in line 6.
    from_the_start = editor.go_to_definition("docs/design.md", line=6, on="REQ-ACC-001")

    # Expected: the editor is told to underline the whole link, with its brackets.
    assert from_the_start.underlined == "[[REQ-ACC-001]]"

    # Step: go to definition with the cursor on `001`, where the same ID ends.
    from_the_end = editor.go_to_definition("docs/design.md", line=6, on="001")

    # Expected: the same.
    assert from_the_end.underlined == "[[REQ-ACC-001]]"


def test_go_to_definition_answers_with_a_location_when_the_editor_cannot_take_a_range(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """An editor that does not support location links still gets the target's file and line.

    Tests [[REQ-EDT-008]].
    """
    # Setup: the same repository, open in an editor that says it supports nothing optional, so it cannot be told which
    # text a jump starts from. The design page is open.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path, capabilities={})
    editor.open("docs/design.md")

    # Step: go to definition on the link `[[REQ-ACC-001]]` in line 6.
    destination = editor.go_to_definition("docs/design.md", line=6, on="[[REQ-ACC-001]]")

    # Expected: the editor is sent to line 3 of `docs/spec/accuracy.md`, and is told of no text to underline.
    assert destination == Destination("docs/spec/accuracy.md", line=3, underlined=None)


# Hover.


def test_hover_on_a_link_shows_its_target(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Hover on a link shows the target's ID, kind, title and text and the target's links, and covers the whole link.

    Tests [[REQ-EDT-009]].
    """
    # Setup: a repository with a requirement that a design section explains, a function implements and a test tests.
    # It is open in an editor, and so is the design page, which links the requirement on line 6.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)
    editor.open("docs/design.md")

    # Step: hover over the link `[[REQ-ACC-001]]` in line 6, with the mouse on `ACC-001`.
    hover = editor.hover("docs/design.md", line=6, on="ACC-001")

    # Expected: the hover shows the requirement's ID and kind, then its title, then its statement, then its three
    # links, each worded from the requirement's side. It belongs to the whole link, brackets included.
    assert hover == Hover(
        text=(
            "**REQ-ACC-001** · requirement in source spec\n"
            "\n"
            "Tolerance rule\n"
            "\n"
            "Apply the larger tolerance.\n"
            "\n"
            "- explained by `design#tolerances`\n"
            "- implemented by `src/accuracy.py::within_tolerance`\n"
            "- tested by `tests/test_accuracy.py::test_the_larger_tolerance_is_applied`"
        ),
        covers="[[REQ-ACC-001]]",
    )


# Find references.


def test_find_references_on_a_heading_lists_the_links_to_it(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Find references on a requirement's heading lists every place that links to the requirement.

    Tests [[REQ-EDT-010]].
    """
    # Setup: a repository with a requirement that is linked from lines 4 and 6 of the design page, line 5 of the code
    # and line 4 of the test file. It is open in an editor, and so is the spec page.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)
    editor.open("docs/spec/accuracy.md")

    # Step: find references with the cursor on the requirement's heading, `Tolerance rule` in line 3.
    places = editor.find_references("docs/spec/accuracy.md", line=3, on="Tolerance rule")

    # Expected: the four places that link to the requirement.
    assert places == [
        Place("docs/design.md", 4),
        Place("docs/design.md", 6),
        Place("src/accuracy.py", 5),
        Place("tests/test_accuracy.py", 4),
    ]


def test_find_references_on_a_link_lists_the_links_to_its_target(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Find references on a link lists every place that links to the link's target, the link itself among them.

    Tests [[REQ-EDT-010]].
    """
    # Setup: the same repository, open in an editor, with the design page open. The page links the requirement on
    # lines 4 and 6.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)
    editor.open("docs/design.md")

    # Step: find references with the cursor on the link `[[REQ-ACC-001]]` in line 6.
    places = editor.find_references("docs/design.md", line=6, on="[[REQ-ACC-001]]")

    # Expected: the four places that link to the requirement, line 6 of the design page among them.
    assert places == [
        Place("docs/design.md", 4),
        Place("docs/design.md", 6),
        Place("src/accuracy.py", 5),
        Place("tests/test_accuracy.py", 4),
    ]


# Completion.


def test_completion_after_double_brackets_offers_matching_ids(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Completion after `[[` offers the IDs that start with what has been typed, each with its title.

    Tests [[REQ-EDT-007]].
    """
    # Setup: a repository with one requirement, `REQ-ACC-001`, titled `Tolerance rule`. It is open in an editor, and
    # so is the design page, which has six lines.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)
    editor.open("docs/design.md")

    # Step: on a new line 7 of the design page, type `Also [[REQ-AC`, without saving. Ask for completion with the
    # cursor right after it.
    editor.edit("docs/design.md", DESIGN + "Also [[REQ-AC")
    offers = editor.complete("docs/design.md", line=7, after="[[REQ-AC")

    # Expected: one offer, the requirement's ID, with its title beside it.
    assert offers == [Offer("REQ-ACC-001", "Tolerance rule")]


def test_completion_offers_pages_sections_and_code_as_well_as_requirements(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """Completion offers doc pages, doc sections and code nodes as it offers requirements, each with its title.

    Tests [[REQ-EDT-007]].
    """
    # Setup: a repository with a design page that has one section, and a module that has one function. It is open in
    # an editor, and so is the design page, which has six lines.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)
    editor.open("docs/design.md")

    # Step: on a new line 7 of the design page, type `Also [[des`, without saving. Ask for completion with the cursor
    # right after it.
    editor.edit("docs/design.md", DESIGN + "Also [[des")
    pages_and_sections = editor.complete("docs/design.md", line=7, after="[[des")

    # Expected: the design page, then its two sections: the one its own heading makes, and `Tolerances`.
    assert pages_and_sections == [
        Offer("design", "Design"),
        Offer("design#design", "Design"),
        Offer("design#tolerances", "Tolerances"),
    ]

    # Step: change what was typed on line 7 to `Also [[src/`, and ask for completion again.
    editor.edit("docs/design.md", DESIGN + "Also [[src/")
    code = editor.complete("docs/design.md", line=7, after="[[src/")

    # Expected: the module, then its function.
    assert code == [
        Offer("src/accuracy.py", "accuracy.py"),
        Offer("src/accuracy.py::within_tolerance", "within_tolerance"),
    ]


# Diagnostics.

# A page whose line 3 links the requirement, and then a requirement that does not exist.
A_PAGE_WITH_A_BROKEN_LINK = """\
# Notes

See [[REQ-ACC-001]] and [[REQ-ACC-009]].
"""


def test_a_broken_link_in_an_open_file_is_a_diagnostic_on_the_link_itself(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """A broken link in an open file is reported as an error that covers the link, not the rest of its line.

    Tests [[REQ-EDT-011]].
    """
    # Setup: a repository with a notes page whose line 3 holds a link that works and a link to `REQ-ACC-009`, which
    # does not exist. The repository is open in an editor.
    make_repository(tmp_path, {**FILES, "docs/notes.md": A_PAGE_WITH_A_BROKEN_LINK})
    editor = open_editor(tmp_path)

    # Step: open `docs/notes.md`, and look at the problems the editor lists for it.
    editor.open("docs/notes.md")
    problems = editor.problems("docs/notes.md")

    # Expected: one error on line 3, under the broken link and nothing else. It says the target does not exist, and
    # names the closest ID.
    assert problems == [
        Problem(
            line=3,
            underlined="[[REQ-ACC-009]]",
            severity="error",
            message="link target 'REQ-ACC-009' does not exist; did you mean 'REQ-ACC-001'?",
        )
    ]


def test_diagnostics_follow_unsaved_edits(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Fixing a broken link in an open file clears its diagnostic before the file is saved.

    Tests [[REQ-EDT-011]].
    """
    # Setup: a repository with a notes page whose line 3 links `REQ-ACC-009`, which does not exist. The repository is
    # open in an editor, and so is the notes page.
    make_repository(tmp_path, {**FILES, "docs/notes.md": A_PAGE_WITH_A_BROKEN_LINK})
    editor = open_editor(tmp_path)
    editor.open("docs/notes.md")

    # Step: look at the problems the editor lists for the page.
    (problem,) = editor.problems("docs/notes.md")

    # Expected: one problem, under the broken link.
    assert problem.underlined == "[[REQ-ACC-009]]"

    # Step: in the editor, change `REQ-ACC-009` to `REQ-ACC-001` in line 3, without saving. Look at the problems
    # again.
    editor.edit("docs/notes.md", A_PAGE_WITH_A_BROKEN_LINK.replace("REQ-ACC-009", "REQ-ACC-001"))
    problems_after_the_edit = editor.problems("docs/notes.md")

    # Expected: the editor lists no problem for the page.
    assert problems_after_the_edit == []
