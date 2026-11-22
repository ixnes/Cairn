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
    """Requirements, code nodes, pages, sections and same-page sections all resolve. Tests [[REQ-LNK-002]]."""
    graph = graph_of(build())

    assert messages(graph) == []
    referenced = {reference.target for reference in graph.references}
    assert referenced == {"spec/accuracy", "design#tolerances"}


def test_relations_are_inferred_from_where_links_are_written() -> None:
    """Tests [[REQ-LNK-005]] and [[REQ-LNK-007]]."""
    assert relations(build()) == {
        ("REQ-ACC-002", "REQ-ACC-001", Relation.REFINES),
        ("design#tolerances", "REQ-ACC-001", Relation.EXPLAINS),
        ("src/accuracy.py", "design#tolerances", Relation.EXPLAINS),
        ("src/accuracy.py::within_tolerance", "REQ-ACC-001", Relation.IMPLEMENTS),
        ("tests/test_accuracy.py::test_boundary_passes", "REQ-ACC-002", Relation.TESTS),
    }


def test_a_code_link_to_something_other_than_a_requirement_is_a_reference() -> None:
    """Tests [[REQ-LNK-006]] and [[REQ-LNK-007]]."""
    files = build()
    files["src/accuracy.py"] = '"""See [[design]] for the background."""\n'

    graph = graph_of(files)

    assert [(reference.origin, reference.target) for reference in graph.references_to("design")] == [
        ("src/accuracy.py", "design")
    ]


def test_a_broken_link_is_reported_with_suggestions() -> None:
    """Tests [[REQ-LNK-004]]."""
    files = build()
    files["docs/design.md"] = DESIGN + "\nSee [[REQ-ACC-01]] and [[desing#tolerances]].\n"

    requirement_message, page_message = messages(graph_of(files))

    assert requirement_message.startswith("docs/design.md:8: error: link target 'REQ-ACC-01' does not exist")
    assert "did you mean 'REQ-ACC-001'" in requirement_message
    assert page_message.startswith("docs/design.md:8: error: link target 'desing#tolerances' does not exist")
    assert "did you mean 'design#tolerances'" in page_message


def test_an_explicit_relation_overrides_inference_and_is_checked() -> None:
    """Tests [[REQ-LNK-008]]."""
    files = build()
    files["docs/design.md"] = (
        DESIGN + "\n[[src/accuracy.py]]{explains} [[REQ-ACC-002]]{tests} [[REQ-ACC-002]]{verifies}\n"
    )

    graph = graph_of(files)

    assert ("design#tolerances", "src/accuracy.py", Relation.EXPLAINS) in {
        (link.origin, link.target, link.relation) for link in graph.links
    }
    assert messages(graph) == [
        "docs/design.md:8: error: 'tests' cannot link a section to a requirement 'REQ-ACC-002'",
        "docs/design.md:8: error: unknown relation 'verifies'; use one of: implements, tests, refines, explains",
    ]


def test_the_same_link_written_at_both_ends_is_one_link() -> None:
    """Tests [[REQ-LNK-010]]."""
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
    """Tests [[REQ-SRC-004]]."""
    files = build()
    files["docs/spec/more.md"] = "### Again {#REQ-ACC-001}\n\nDuplicate.\n"

    assert "error: ID 'REQ-ACC-001' is already used at docs/spec/accuracy.md:3" in messages(graph_of(files))[0]


def test_a_field_or_design_link_whose_relation_cannot_hold_is_an_error() -> None:
    """`refines:` must link two requirements; `explains:` and `Design:` must link a doc to code or a requirement.
    Tests [[REQ-LNK-007]]."""
    files = build()
    files["docs/spec/accuracy.md"] = SPEC.replace("refines: [[REQ-ACC-001]]", "refines: [[design]]")
    files["docs/design.md"] = DESIGN.replace("explains: [[REQ-ACC-001]]", "explains: [[spec/accuracy]]")
    files["src/accuracy.py"] = CODE.replace("Design: [[design#tolerances]]", "Design: [[REQ-ACC-001]]")

    graph = graph_of(files)

    assert sorted(messages(graph)) == [
        "docs/design.md:4: error: explains: link cannot link a section to a page 'spec/accuracy'",
        "docs/spec/accuracy.md:8: error: refines: link cannot link a requirement to a page 'design'",
        "src/accuracy.py:3: error: Design: link cannot link a module to a requirement 'REQ-ACC-001'",
    ]
    assert graph.links_of("design") == []


def test_an_explicit_implements_is_checked_against_both_ends() -> None:
    """Code may implement a requirement; a test may not. Tests [[REQ-LNK-008]]."""
    files = build()
    files["src/accuracy.py"] = CODE.replace("against [[REQ-ACC-001]]", "against [[REQ-ACC-001]]{implements}")
    files["tests/test_accuracy.py"] = TEST.replace("[[REQ-ACC-002]]", "[[REQ-ACC-002]]{implements}")

    graph = graph_of(files)

    assert ("src/accuracy.py::within_tolerance", "REQ-ACC-001", Relation.IMPLEMENTS) in relations(files)
    assert messages(graph) == [
        "tests/test_accuracy.py:2: error: 'implements' cannot link a test to a requirement 'REQ-ACC-002'",
    ]


def test_an_explicit_relation_from_a_file_that_is_not_a_node_is_an_error() -> None:
    """Links in `README.md` are checked, but it is not a node, so it cannot be one end of a tracked link.
    Tests [[REQ-LNK-008]]."""
    files = build()
    files["README.md"] = "Cairn does [[REQ-ACC-001]]{implements}.\n"

    assert messages(graph_of(files)) == [
        "README.md:1: error: 'implements' cannot link a file that is not a node to a requirement 'REQ-ACC-001'",
    ]


def test_a_broken_code_link_gets_suggestions_from_code_nodes() -> None:
    """Tests [[REQ-LNK-004]]."""
    files = build()
    files["docs/design.md"] = DESIGN + "\nSee [[src/acuracy.py::within_tolerance]].\n"

    (message,) = messages(graph_of(files))

    assert "link target 'src/acuracy.py::within_tolerance' does not exist" in message
    assert "did you mean 'src/accuracy.py::within_tolerance'" in message


def test_a_same_page_anchor_in_a_file_that_is_not_a_page_is_broken() -> None:
    """`README.md` has no anchors cairn knows, so `[[#anything]]` in it cannot resolve. Tests [[REQ-LNK-004]]."""
    files = build()
    files["README.md"] = "See [[#tolerances]].\n"

    assert messages(graph_of(files)) == ["README.md:1: error: link target '#tolerances' does not exist"]


def test_a_problem_with_a_link_records_the_columns_of_that_link() -> None:
    """A broken link's finding records the columns the link covers, so an editor can mark the link alone.

    Tests [[REQ-EDT-001]].
    """
    files = build()
    line = "See [[REQ-ACC-002]] and [[REQ-ACC-01]] here."
    files["docs/design.md"] = DESIGN + "\n" + line + "\n"

    (finding,) = graph_of(files).findings

    assert finding.columns is not None
    assert line[finding.columns.start : finding.columns.end] == "[[REQ-ACC-01]]"


def test_a_problem_that_is_not_about_one_link_records_no_columns() -> None:
    """A finding about a whole heading, such as an ID used twice, has no columns, so it covers its line.

    Tests [[REQ-EDT-001]].
    """
    files = build()
    files["docs/spec/more.md"] = "### Again {#REQ-ACC-001}\n\nDuplicate.\n"

    (finding,) = graph_of(files).findings

    assert finding.columns is None
