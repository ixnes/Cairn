"""Requirement tests for `cairn show`, which describes one node and its links.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository

# Two requirements: the first has a field and a note, and the second refines it.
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

# A function that links the first requirement in its docstring.
CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

# A notes page, and a readme outside the docs root, that each mention the first requirement.
NOTES = """\
# Notes

See [[REQ-ACC-001]].
"""

README = """\
# Readme

Start with [[REQ-ACC-001]].
"""


def test_show_describes_a_requirement_by_its_kind_place_title_fields_and_text(tmp_path: Path) -> None:
    """`cairn show` describes a requirement by its kind, its file and line, its title, its fields and its text.

    Tests [[REQ-QRY-022]].
    """
    # Setup: a repository whose spec page has, on line 3, a requirement titled `Tolerance rule`, with a `tags` field, a
    # statement and a note.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: its ID with what kind of node it is, then its file and line, its title, its field, its statement and
    # its note, in that order; the exit code is 0.
    assert result.output.startswith(
        "REQ-ACC-001  (requirement in source spec)\n"
        "  at docs/spec/accuracy.md:3\n"
        "  title: Tolerance rule\n"
        "  tags: accuracy\n"
        "\n"
        "  Apply the larger tolerance.\n"
        "\n"
        "  Note: The tolerances are from the worksheet.\n"
    )
    assert result.exit_code == 0


def test_show_describes_code_the_same_way_with_its_docstring_as_its_text(tmp_path: Path) -> None:
    """`cairn show` describes a function the same way: its kind, its file and line, its name, and its docstring as text.

    Tests [[REQ-QRY-022]].
    """
    # Setup: a repository with a Python file whose first line defines the function `within_tolerance`, which has a
    # one-line docstring.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})

    # Step: run `cairn show src/accuracy.py::within_tolerance`.
    result = cairn(tmp_path, "show", "src/accuracy.py::within_tolerance")

    # Expected: its ID with its kind, then its file and line, its name as its title, and its docstring as its text.
    assert result.output.startswith(
        "src/accuracy.py::within_tolerance  (symbol)\n"
        "  at src/accuracy.py:1\n"
        "  title: within_tolerance\n"
        "\n"
        "  Check one point against [[REQ-ACC-001]].\n"
    )


def test_show_words_each_link_from_the_side_of_the_node_it_describes(tmp_path: Path) -> None:
    """`cairn show` words each link from the side of the node shown, and says where the link is written.

    Tests [[REQ-QRY-022]].
    """
    # Setup: a repository with a requirement that a function implements and a second requirement refines.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": CODE})

    # Step: run `cairn show REQ-ACC-001`, the requirement both links point at.
    target = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is implemented by the function and refined by the second requirement, each with the file and line
    # the link is written on.
    assert (
        "Links:\n"
        "  implemented by src/accuracy.py::within_tolerance  (written at src/accuracy.py:2)\n"
        "  refined by REQ-ACC-002  (written at docs/spec/accuracy.md:11)\n"
    ) in target.output

    # Step: run `cairn show src/accuracy.py::within_tolerance`, the function.
    function = cairn(tmp_path, "show", "src/accuracy.py::within_tolerance")

    # Expected: the same link, read from the function's side: it implements the requirement.
    assert "Links:\n  implements REQ-ACC-001  (written at src/accuracy.py:2)\n" in function.output

    # Step: run `cairn show REQ-ACC-002`, the second requirement.
    refining = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: the same link, read from its side: it refines the first requirement.
    assert "Links:\n  refines REQ-ACC-001  (written at docs/spec/accuracy.md:11)\n" in refining.output


def test_show_lists_each_place_that_refers_to_the_node(tmp_path: Path) -> None:
    """`cairn show` lists each place that refers to the node without a tracked link, with its file and line.

    Tests [[REQ-QRY-022]].
    """
    # Setup: a repository with a requirement that a notes page mentions in a sentence, and that `README.md`, which is
    # outside the docs root, mentions too.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/notes.md": NOTES, "README.md": README},
    )

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: both are listed as referring to it, each with its file and line: the readme as a file that is not a
    # node, and the notes page by its section.
    assert (
        "Referenced from:\n  (a file that is not a node)  at README.md:3\n  notes#notes  at docs/notes.md:3\n"
    ) in result.output


def test_show_with_an_id_that_does_not_exist_suggests_the_closest_ones(tmp_path: Path) -> None:
    """`cairn show` given an ID that does not exist says so, suggests the closest existing IDs, and exits with code 1.

    Tests [[REQ-QRY-022]].
    """
    # Setup: a repository with the requirements `REQ-ACC-001` and `REQ-ACC-002`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn show REQ-ACC-01`, an ID with a digit missing.
    result = cairn(tmp_path, "show", "REQ-ACC-01")

    # Expected: cairn says on standard error that there is no such node and suggests the two that exist, the closest
    # first. It prints nothing else, and exits with code 1.
    assert "cairn: no node with ID 'REQ-ACC-01'; did you mean 'REQ-ACC-001', 'REQ-ACC-002'?" in result.error
    assert result.output == ""
    assert result.exit_code == 1
