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
    """[[REQ-ACC-002]]"""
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
    """Every link is read from the requirement's side. Tests [[REQ-LNK-005]]."""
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


def test_the_refining_requirement_and_the_test_are_the_active_ends() -> None:
    """Tests [[REQ-LNK-005]]."""
    assert "  refines REQ-ACC-001  (written at docs/spec/accuracy.md:11)" in show("REQ-ACC-002").splitlines()

    test_description = show("tests/test_accuracy.py::test_boundary_passes").splitlines()
    assert test_description[0] == "tests/test_accuracy.py::test_boundary_passes  (test)"
    assert "  tests REQ-ACC-002  (written at tests/test_accuracy.py:2)" in test_description


def test_a_doc_section_explains_whichever_end_wrote_the_link() -> None:
    """A section explains what its `explains:` line names, and also the module whose `Design:` line names it.
    Tests [[REQ-LNK-005]]."""
    section = show("design#tolerances").splitlines()
    module = show("src/accuracy.py").splitlines()

    assert "  explains REQ-ACC-001  (written at docs/design.md:4)" in section
    assert "  explains src/accuracy.py  (written at src/accuracy.py:3)" in section
    assert "  explained by design#tolerances  (written at src/accuracy.py:3)" in module
