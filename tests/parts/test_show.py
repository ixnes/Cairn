"""Tests for `cairn show`: describing a node, and reading each link from that node's side."""

from cairn.show import describe
from support import graph_of

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
tags: math

Apply the larger tolerance.

Note: Wording from the customer's spec.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]

The boundary passes.
"""

DESIGN = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-001]]

Two tolerances are computed.
"""

CODE = '''\
"""Accuracy checks.

Design: [[design#tolerances]]
"""


def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

TEST = '''\
def test_boundary_passes():
    """A value on the boundary passes.

    Tests [[REQ-ACC-002]].
    """


# Tests [[REQ-ACC-002]].
def test_without_a_docstring():
    pass
'''

README = "Cairn checks [[REQ-ACC-001]].\n"


def show(node_id: str) -> str:
    files = {
        "docs/spec/accuracy.md": SPEC,
        "docs/design.md": DESIGN,
        "src/accuracy.py": CODE,
        "tests/test_accuracy.py": TEST,
        "README.md": README,
    }
    return describe(graph_of(files), node_id)


def test_a_requirement_shows_its_fields_statement_notes_links_and_references() -> None:
    """A requirement is shown with its kind, place, title, fields, statement, notes, its links read from its own side,
    and the references to it.

    Internal: tested through the command line in `tests/requirements/test_show_command.py`; this checks the whole text
    `describe` returns for one requirement.
    """
    assert show("REQ-ACC-001").splitlines() == [
        "REQ-ACC-001  (requirement in source spec)",
        "  at docs/spec/accuracy.md:3",
        "  title: Tolerance rule",
        "  tags: math",
        "",
        "  Apply the larger tolerance.",
        "",
        "  Note: Wording from the customer's spec.",
        "",
        "Links:",
        "  explained by design#tolerances  (written at docs/design.md:4)",
        "  implemented by src/accuracy.py::within_tolerance  (written at src/accuracy.py:8)",
        "  refined by REQ-ACC-002  (written at docs/spec/accuracy.md:11)",
        "",
        "Referenced from:",
        "  (a file that is not a node)  at README.md:1",
    ]


def test_the_refining_requirement_is_the_active_end_of_refines() -> None:
    """Shown from the requirement that refines, a `refines` link reads "refines", not "refined by".

    Design: [[design/graph#commands]]
    """
    assert "  refines REQ-ACC-001  (written at docs/spec/accuracy.md:11)" in show("REQ-ACC-002").splitlines()


def test_the_test_is_the_active_end_of_tests() -> None:
    """A test is shown as a test, and its link to a requirement reads "tests".

    Design: [[design/graph#commands]]
    """
    test_description = show("tests/test_accuracy.py::test_boundary_passes").splitlines()

    assert test_description[0] == "tests/test_accuracy.py::test_boundary_passes  (test)"
    assert "  tests REQ-ACC-002  (written at tests/test_accuracy.py:4)" in test_description


def test_a_doc_section_explains_whichever_end_wrote_the_link() -> None:
    """A section explains what its `explains:` line names, and also the module whose `Design:` line names it.

    Design: [[design/graph#commands]]
    """
    section = show("design#tolerances").splitlines()
    module = show("src/accuracy.py").splitlines()

    assert "  explains REQ-ACC-001  (written at docs/design.md:4)" in section
    assert "  explains src/accuracy.py  (written at src/accuracy.py:3)" in section
    assert "  explained by design#tolerances  (written at src/accuracy.py:3)" in module


def test_each_linked_test_is_shown_with_its_claim() -> None:
    """Under each test linked to a requirement, the test's claim is shown.

    Internal: tested through the command line in `tests/requirements/test_kinds_of_test.py`; this checks the text
    `describe` returns.
    """
    lines = show("REQ-ACC-002").splitlines()

    tested_by = lines.index(
        "  tested by tests/test_accuracy.py::test_boundary_passes  (written at tests/test_accuracy.py:4)"
    )
    assert lines[tested_by + 1] == "      claim: A value on the boundary passes."


def test_a_linked_test_without_a_claim_is_shown_as_having_none() -> None:
    """A linked test with no docstring is shown with "(no claim)" under it.

    Internal: tested through the command line in `tests/requirements/test_kinds_of_test.py`; this checks the text
    `describe` returns.
    """
    lines = show("REQ-ACC-002").splitlines()

    tested_by = lines.index(
        "  tested by tests/test_accuracy.py::test_without_a_docstring  (written at tests/test_accuracy.py:8)"
    )
    assert lines[tested_by + 1] == "      (no claim)"
