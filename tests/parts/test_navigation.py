"""Tests for what the editor asks of the link graph: links at a position, targets, hover, references, completion."""

from cairn import navigation
from support import graph_of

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

Two tolerances are computed. See [[#tolerances]] and [[REQ-ACC-009]].
"""

CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''


def build() -> dict[str, str]:
    return {"docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN, "src/accuracy.py": CODE}


def test_the_link_under_the_cursor_is_found_by_its_columns() -> None:
    """A column inside a link's brackets, or its relation, is on the link; a column outside it is not.

    Internal: go to definition and hover are tested through the language server in `tests/requirements/test_lsp.py`;
    this checks the function behind it directly, with cases those tests do not reach.
    """
    line = "See [[REQ-ACC-001]]{implements} here."

    found = navigation.link_at(line, line.index("ACC"))
    assert found is not None
    assert found.target == "REQ-ACC-001"
    assert navigation.link_at(line, line.index("implements")) == found
    assert navigation.link_at(line, line.index("here")) is None


def test_a_same_page_anchor_goes_to_the_section_on_the_page_it_is_written_on() -> None:
    """`[[#anchor]]` under the cursor goes to that anchor's section on the same page.

    Internal: go to definition is tested through the language server in `tests/requirements/test_lsp.py`; this checks
    the function behind it directly, with cases those tests do not reach.
    """
    graph = graph_of(build())
    line = DESIGN.splitlines()[5]

    target = navigation.target_at(graph, "docs/design.md", line, line.index("#tolerances"))

    assert target is not None
    assert (target.id, target.location.line) == ("design#tolerances", 3)


def test_a_broken_link_has_no_target() -> None:
    """A link whose target does not exist goes nowhere, so the editor offers no definition or hover for it.

    Internal: go to definition and hover are tested through the language server in `tests/requirements/test_lsp.py`;
    this checks the function behind it directly, with cases those tests do not reach.
    """
    graph = graph_of(build())
    line = DESIGN.splitlines()[5]

    assert navigation.target_at(graph, "docs/design.md", line, line.index("ACC-009")) is None


def test_hover_shows_the_target_and_its_links_from_its_own_side() -> None:
    """Hover shows the target's ID, kind, title and text, and its links read from the target's side.

    Internal: hover is tested through the language server in `tests/requirements/test_lsp.py`; this checks the function
    behind it directly, with cases those tests do not reach.
    """
    graph = graph_of(build())

    text = navigation.hover_text(graph, graph.nodes["REQ-ACC-001"])

    assert text.splitlines() == [
        "**REQ-ACC-001** · requirement in source spec",
        "",
        "Tolerance rule",
        "",
        "Apply the larger tolerance.",
        "",
        "- explained by `design#tolerances`",
        "- implemented by `src/accuracy.py::within_tolerance`",
        "- refined by `REQ-ACC-002`",
    ]


def test_references_are_every_place_outside_the_node_that_links_to_it() -> None:
    """Find references lists where links to a node are written, tracked or not, but not links written inside it.

    Internal: find references is tested through the language server in `tests/requirements/test_lsp.py`; this checks the
    function behind it directly, with cases those tests do not reach.
    """
    graph = graph_of(build())

    tolerance_rule = navigation.references_to(graph, "REQ-ACC-001")
    boundary_rule = navigation.references_to(graph, "REQ-ACC-002")

    assert [str(location) for location in tolerance_rule] == [
        "docs/design.md:4",
        "docs/spec/accuracy.md:8",
        "src/accuracy.py:2",
    ]
    assert boundary_rule == []


def test_the_node_at_a_line_is_the_innermost_one() -> None:
    """On a line inside a section, the section is found, not the page around it.

    Internal: find references is tested through the language server in `tests/requirements/test_lsp.py`; this checks the
    function behind it directly, with cases those tests do not reach.
    """
    graph = graph_of(build())

    node = navigation.node_at(graph, "docs/design.md", line=5)

    assert node is not None
    assert node.id == "design#tolerances"


def test_completion_offers_ids_that_start_with_what_is_typed() -> None:
    """After `[[`, completion offers every ID that starts with the typed text, ignoring case, with its title.

    Internal: completion is tested through the language server in `tests/requirements/test_lsp.py`; this checks the
    function behind it directly, with cases those tests do not reach.
    """
    graph = graph_of(build())
    line = "See [[req-acc"

    offered = navigation.completions(graph, line, len(line))

    assert [(item.node_id, item.title, item.start) for item in offered] == [
        ("REQ-ACC-001", "Tolerance rule", 6),
        ("REQ-ACC-002", "Boundary rule", 6),
    ]


def test_completion_offers_nothing_outside_an_open_link() -> None:
    """Completion offers nothing when the cursor is not after an unclosed `[[`.

    Internal: completion is tested through the language server in `tests/requirements/test_lsp.py`; this checks the
    function behind it directly, with cases those tests do not reach.
    """
    graph = graph_of(build())
    line = "See [[REQ-ACC-001]] and more"

    assert navigation.completions(graph, line, len(line)) == []
    assert navigation.completions(graph, "No link here", 5) == []
