"""Tests for the link graph: resolving targets, deciding relations, and the problems found while doing so."""

from cairn.model import Relation
from support import graph_of, messages

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]

The boundary passes.
"""

DESIGN = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-001]]

Two tolerances are computed. See [[spec/accuracy]] and [[#tolerances]].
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


def build() -> dict[str, str]:
    return {
        "docs/spec/accuracy.md": SPEC,
        "docs/design.md": DESIGN,
        "src/accuracy.py": CODE,
        "tests/test_accuracy.py": TEST,
    }


def relations(files: dict[str, str]) -> set[tuple[str, str, Relation]]:
    graph = graph_of(files)
    return {(link.origin, link.target, link.relation) for link in graph.links}


def test_targets_of_every_kind_resolve() -> None:
    """Links to requirements, code nodes, pages, sections and same-page sections all resolve, with no findings.

    Tests [[REQ-LNK-002]].
    """
    graph = graph_of(build())

    assert messages(graph) == []
    referenced = {reference.target for reference in graph.references}
    assert referenced == {"spec/accuracy", "design#tolerances"}


def test_code_linking_a_requirement_implements_it() -> None:
    """A link in code that is not a test, pointing at a requirement, is `implements`.

    Tests [[REQ-LNK-005]] and [[REQ-LNK-016]].
    """
    assert ("src/accuracy.py::within_tolerance", "REQ-ACC-001", Relation.IMPLEMENTS) in relations(build())


def test_a_test_linking_a_requirement_tests_it() -> None:
    """A link in a test, pointing at a requirement, is `tests`.

    Tests [[REQ-LNK-005]] and [[REQ-LNK-017]].
    """
    assert ("tests/test_accuracy.py::test_boundary_passes", "REQ-ACC-002", Relation.TESTS) in relations(build())


def test_a_link_on_a_refines_line_refines() -> None:
    """A link on a `refines:` line is `refines`.

    Tests [[REQ-LNK-005]] and [[REQ-LNK-018]].
    """
    assert ("REQ-ACC-002", "REQ-ACC-001", Relation.REFINES) in relations(build())


def test_a_link_on_an_explains_line_explains() -> None:
    """A link on an `explains:` line is `explains`.

    Tests [[REQ-LNK-005]] and [[REQ-LNK-018]].
    """
    assert ("design#tolerances", "REQ-ACC-001", Relation.EXPLAINS) in relations(build())


def test_a_link_on_a_design_line_explains() -> None:
    """A link on a `Design:` line in a module docstring is `explains`.

    Tests [[REQ-LNK-005]] and [[REQ-LNK-019]].
    """
    assert ("src/accuracy.py", "design#tolerances", Relation.EXPLAINS) in relations(build())


def test_a_code_link_to_something_other_than_a_requirement_is_a_reference() -> None:
    """A link in code pointing at a doc page is a reference, not a tracked link.

    Tests [[REQ-LNK-006]] and [[REQ-LNK-007]].
    """
    files = build()
    files["src/accuracy.py"] = '"""See [[design]] for the background."""\n'

    graph = graph_of(files)

    assert [(reference.origin, reference.target) for reference in graph.references_to("design")] == [
        ("src/accuracy.py", "design")
    ]


def test_a_broken_link_is_reported_with_suggestions() -> None:
    """A link whose target does not exist is an error at its line, suggesting the closest existing ID of its shape.

    Tests [[REQ-LNK-004]].
    """
    files = build()
    files["docs/design.md"] = DESIGN + "\nSee [[REQ-ACC-01]] and [[desing#tolerances]].\n"

    requirement_message, page_message = messages(graph_of(files))

    assert requirement_message.startswith("docs/design.md:8: error: link target 'REQ-ACC-01' does not exist")
    assert "did you mean 'REQ-ACC-001'" in requirement_message
    assert page_message.startswith("docs/design.md:8: error: link target 'desing#tolerances' does not exist")
    assert "did you mean 'design#tolerances'" in page_message


def test_an_explicit_relation_overrides_inference() -> None:
    """`{explains}` after a link in prose makes it a tracked `explains` link, where it would otherwise be a reference.

    Tests [[REQ-LNK-008]].
    """
    files = build()
    files["docs/design.md"] = DESIGN + "\n[[src/accuracy.py]]{explains}\n"

    assert ("design#tolerances", "src/accuracy.py", Relation.EXPLAINS) in relations(files)


def test_an_explicit_relation_that_cannot_hold_is_an_error() -> None:
    """An explicit relation that cannot hold between the two kinds of node, such as a section that `tests`, is an error.

    Tests [[REQ-LNK-008]].
    """
    files = build()
    files["docs/design.md"] = DESIGN + "\n[[REQ-ACC-002]]{tests}\n"

    assert messages(graph_of(files)) == [
        "docs/design.md:8: error: 'tests' cannot link a section to a requirement 'REQ-ACC-002'",
    ]


def test_an_unknown_explicit_relation_is_an_error() -> None:
    """An explicit relation that is not a relation cairn knows is an error that lists the known ones.

    Tests [[REQ-LNK-008]].
    """
    files = build()
    files["docs/design.md"] = DESIGN + "\n[[REQ-ACC-002]]{verifies}\n"

    assert messages(graph_of(files)) == [
        "docs/design.md:8: error: unknown relation 'verifies'; use one of: implements, tests, refines, explains",
    ]


def test_the_same_link_written_at_both_ends_is_one_link() -> None:
    """An `explains:` line and a `Design:` line joining the same two nodes make one link with two locations.

    Tests [[REQ-LNK-010]].
    """
    files = build()
    files["docs/design.md"] = DESIGN.replace(
        "explains: [[REQ-ACC-001]]", "explains: [[REQ-ACC-001]], [[src/accuracy.py]]"
    )

    graph = graph_of(files)

    explains_code = [link for link in graph.links if "src/accuracy.py" in (link.origin, link.target)]
    explains_code = [link for link in explains_code if link.relation is Relation.EXPLAINS]
    assert len(explains_code) == 1
    assert len(explains_code[0].locations) == 2


def test_an_id_used_twice_is_an_error() -> None:
    """A requirement ID used by a second heading is an error that names where it was first used.

    Tests [[REQ-SRC-004]].
    """
    files = build()
    files["docs/spec/more.md"] = "### Again {#REQ-ACC-001}\n\nDuplicate.\n"

    assert "error: ID 'REQ-ACC-001' is already used at docs/spec/accuracy.md:3" in messages(graph_of(files))[0]


def test_a_field_link_whose_relation_cannot_hold_is_an_error() -> None:
    """A `refines:` or `explains:` link between kinds of node its relation cannot join is an error, and no link is made.

    Tests [[REQ-LNK-018]].
    """
    files = build()
    files["docs/spec/accuracy.md"] = SPEC.replace("refines: [[REQ-ACC-001]]", "refines: [[design]]")
    files["docs/design.md"] = DESIGN.replace("explains: [[REQ-ACC-001]]", "explains: [[spec/accuracy]]")

    graph = graph_of(files)

    assert sorted(messages(graph)) == [
        "docs/design.md:4: error: explains: link cannot link a section to a page 'spec/accuracy'",
        "docs/spec/accuracy.md:8: error: refines: link cannot link a requirement to a page 'design'",
    ]
    assert graph.links_of("design") == []


def test_a_design_link_whose_relation_cannot_hold_is_an_error() -> None:
    """A `Design:` link to something a doc cannot be, such as a requirement, is an error, and no link is made.

    Tests [[REQ-LNK-019]].
    """
    files = build()
    files["src/accuracy.py"] = CODE.replace("Design: [[design#tolerances]]", "Design: [[REQ-ACC-001]]")

    graph = graph_of(files)

    assert messages(graph) == [
        "src/accuracy.py:3: error: Design: link cannot link a module to a requirement 'REQ-ACC-001'",
    ]
    assert ("src/accuracy.py", "REQ-ACC-001", Relation.EXPLAINS) not in relations(files)


def test_code_may_state_that_it_implements_a_requirement() -> None:
    """`{implements}` on a link from code that is not a test to a requirement is accepted.

    Tests [[REQ-LNK-008]].
    """
    files = build()
    files["src/accuracy.py"] = CODE.replace("against [[REQ-ACC-001]]", "against [[REQ-ACC-001]]{implements}")

    assert ("src/accuracy.py::within_tolerance", "REQ-ACC-001", Relation.IMPLEMENTS) in relations(files)
    assert messages(graph_of(files)) == []


def test_a_test_cannot_implement_a_requirement() -> None:
    """`{implements}` on a link from a test to a requirement is an error.

    Tests [[REQ-LNK-008]].
    """
    files = build()
    files["tests/test_accuracy.py"] = TEST.replace("[[REQ-ACC-002]]", "[[REQ-ACC-002]]{implements}")

    assert "tests/test_accuracy.py:2: error: 'implements' cannot link a test to a requirement 'REQ-ACC-002'" in (
        messages(graph_of(files))
    )


def test_an_explicit_relation_from_a_file_that_is_not_a_node_is_an_error() -> None:
    """An explicit relation on a link in `README.md`, which is not a node, is an error.

    Tests [[REQ-LNK-008]].
    """
    files = build()
    files["README.md"] = "Cairn does [[REQ-ACC-001]]{implements}.\n"

    assert messages(graph_of(files)) == [
        "README.md:1: error: 'implements' cannot link a file that is not a node to a requirement 'REQ-ACC-001'",
    ]


def test_a_broken_code_link_gets_suggestions_from_code_nodes() -> None:
    """A broken link to a code node suggests the closest existing code nodes.

    Tests [[REQ-LNK-004]].
    """
    files = build()
    files["docs/design.md"] = DESIGN + "\nSee [[src/acuracy.py::within_tolerance]].\n"

    (message,) = messages(graph_of(files))

    assert "link target 'src/acuracy.py::within_tolerance' does not exist" in message
    assert "did you mean 'src/accuracy.py::within_tolerance'" in message


def test_a_same_page_anchor_in_a_file_that_is_not_a_page_is_broken() -> None:
    """`[[#anchor]]` in a file that is not a page, such as `README.md`, cannot resolve and is reported.

    Tests [[REQ-LNK-004]].
    """
    files = build()
    files["README.md"] = "See [[#tolerances]].\n"

    assert messages(graph_of(files)) == ["README.md:1: error: link target '#tolerances' does not exist"]


def test_a_problem_with_a_link_records_the_columns_of_that_link() -> None:
    """A broken link's finding records the columns the link covers, so an editor can mark the link alone.

    Tests [[REQ-EDT-011]].
    """
    files = build()
    line = "See [[REQ-ACC-002]] and [[REQ-ACC-01]] here."
    files["docs/design.md"] = DESIGN + "\n" + line + "\n"

    (finding,) = graph_of(files).findings

    assert finding.columns is not None
    assert line[finding.columns.start : finding.columns.end] == "[[REQ-ACC-01]]"


def test_a_problem_that_is_not_about_one_link_records_no_columns() -> None:
    """A finding about a whole heading, such as an ID used twice, has no columns, so it covers its line.

    Tests [[REQ-EDT-011]].
    """
    files = build()
    files["docs/spec/more.md"] = "### Again {#REQ-ACC-001}\n\nDuplicate.\n"

    (finding,) = graph_of(files).findings

    assert finding.columns is None


def test_a_test_that_links_no_requirement_is_an_error() -> None:
    """A test that neither links a requirement nor is marked internal is an error at the test.

    Tests [[REQ-LNK-014]].
    """
    files = build()
    files["tests/test_more.py"] = 'def test_unlinked():\n    """It works."""\n'

    assert messages(graph_of(files)) == [
        "tests/test_more.py:1: error: test 'tests/test_more.py::test_unlinked' links no requirement; "
        "link the requirement it tests, or mark it Internal: with why",
    ]


def test_an_internal_test_needs_no_requirement() -> None:
    """A test marked internal with a reason, and linking no requirement, is not an error.

    Tests [[REQ-LNK-014]].
    """
    files = build()
    files["tests/test_more.py"] = 'def test_helper():\n    """It works.\n\n    Internal: a helper.\n    """\n'

    assert messages(graph_of(files)) == []


def test_a_tracked_link_to_a_withdrawn_requirement_is_a_warning_where_it_is_written() -> None:
    """Every tracked link left to a withdrawn requirement is a warning at the place it is written.

    Tests [[REQ-LNK-020]].
    """
    files = build()
    files["docs/spec/accuracy.md"] = SPEC.replace(
        "### Tolerance rule {#REQ-ACC-001}\n",
        "### Tolerance rule {#REQ-ACC-001}\nwithdrawn: merged into the boundary rule\n",
    )

    ending = "the withdrawn requirement REQ-ACC-001; remove the link"
    assert messages(graph_of(files)) == [
        f"docs/spec/accuracy.md:9: warning: REQ-ACC-002 refines {ending}",
        f"docs/design.md:4: warning: design#tolerances explains {ending}",
        f"src/accuracy.py:8: warning: src/accuracy.py::within_tolerance implements {ending}",
    ]
