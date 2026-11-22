"""Tests for the Python adapter: symbols, tests, and where links attach."""

from cairn.adapters.python import read_python
from cairn.model import LinkContext, NodeKind
from support import graph_of

CODE = '''\
"""The accuracy module.

Implements [[REQ-ACC-001]].
Design: [[design#tolerances]]
"""

import math


# [[REQ-ACC-002]]
@decorated
def within_tolerance(value):
    """Check one point. [[REQ-ACC-003]]"""
    limit = 2  # [[REQ-ACC-004]]
    return value < limit


class Worksheet:
    def total(self):
        def helper():
            pass
        return 1
'''


def origins_by_target(path: str, text: str) -> dict[str, str | None]:
    return {link.target: link.origin for link in read_python(path, text).links}


def test_symbols_are_named_by_path_and_qualified_name() -> None:
    """Tests [[REQ-ANC-001]] and [[REQ-LNK-003]]."""
    parsed = read_python("src/accuracy.py", CODE)

    assert [(node.id, node.kind) for node in parsed.nodes] == [
        ("src/accuracy.py", NodeKind.MODULE),
        ("src/accuracy.py::within_tolerance", NodeKind.SYMBOL),
        ("src/accuracy.py::Worksheet", NodeKind.SYMBOL),
        ("src/accuracy.py::Worksheet.total", NodeKind.SYMBOL),
        ("src/accuracy.py::Worksheet.total.helper", NodeKind.SYMBOL),
    ]


def test_links_attach_to_the_anchor_they_document() -> None:
    """Module docstring to the module, a comment block above a definition (decorators included) and a docstring to
    the definition, any other comment to the innermost enclosing symbol. Tests [[REQ-ANC-002]]."""
    origins = origins_by_target("src/accuracy.py", CODE)

    assert origins == {
        "REQ-ACC-001": "src/accuracy.py",
        "design#tolerances": "src/accuracy.py",
        "REQ-ACC-002": "src/accuracy.py::within_tolerance",
        "REQ-ACC-003": "src/accuracy.py::within_tolerance",
        "REQ-ACC-004": "src/accuracy.py::within_tolerance",
    }


def test_comments_before_the_first_statement_attach_to_the_module() -> None:
    """Tests [[REQ-ANC-002]]."""
    code = "# Header comment: [[REQ-ACC-001]]\n\nimport os\n"

    assert origins_by_target("src/tool.py", code) == {"REQ-ACC-001": "src/tool.py"}


def test_a_design_line_in_the_module_docstring_has_its_own_context() -> None:
    """A `Design:` line gives an `explains` link. Tests [[REQ-LNK-007]]."""
    contexts = {link.target: link.context for link in read_python("src/accuracy.py", CODE).links}

    assert contexts["design#tolerances"] is LinkContext.DESIGN_LINE
    assert contexts["REQ-ACC-001"] is LinkContext.CODE_ANCHOR


SETTER_CODE = '''\
class Gauge:
    @property
    def reading(self):
        """The current reading. [[REQ-ACC-001]]"""
        return self._reading

    def reset(self):
        pass

    # [[REQ-ACC-002]]
    @reading.setter
    def reading(self, value):
        """Set the reading. [[REQ-ACC-003]]"""
        self._reading = value  # [[REQ-ACC-004]]
'''


def test_a_name_defined_twice_is_one_node_that_keeps_every_definitions_links() -> None:
    """A property and its setter are one symbol: links in either definition's docstring or comments attach to it.
    Tests [[REQ-ANC-001]] and [[REQ-ANC-002]]."""
    parsed = read_python("src/gauge.py", SETTER_CODE)

    symbols = [node for node in parsed.nodes if node.kind is NodeKind.SYMBOL]
    assert [node.id for node in symbols] == [
        "src/gauge.py::Gauge",
        "src/gauge.py::Gauge.reading",
        "src/gauge.py::Gauge.reset",
    ]
    reading = symbols[1]
    assert (reading.location.line, reading.end_line) == (2, 14)
    assert "The current reading." in reading.text
    assert "Set the reading." in reading.text

    assert origins_by_target("src/gauge.py", SETTER_CODE) == {
        "REQ-ACC-001": "src/gauge.py::Gauge.reading",
        "REQ-ACC-002": "src/gauge.py::Gauge.reading",
        "REQ-ACC-003": "src/gauge.py::Gauge.reading",
        "REQ-ACC-004": "src/gauge.py::Gauge.reading",
    }


def test_a_method_between_two_definitions_of_a_name_keeps_its_own_lines() -> None:
    """Tests [[REQ-ANC-004]]."""
    graph = graph_of({"src/gauge.py": SETTER_CODE})

    line_inside_reset = SETTER_CODE.splitlines().index("        pass") + 1
    anchors = [node.id for node in graph.anchors_at("src/gauge.py", line_inside_reset)]

    assert anchors[0] == "src/gauge.py::Gauge.reset"


def test_pytest_functions_and_methods_are_tests() -> None:
    """Tests [[REQ-LNK-009]]."""
    code = (
        "def test_one():\n    pass\n\n"
        "class TestGroup:\n    def test_two(self):\n        pass\n\n"
        "def helper():\n    pass\n"
    )

    in_a_test_file = read_python("tests/test_things.py", code)
    outside_a_test_file = read_python("src/helpers.py", code)

    tests = [node.id for node in in_a_test_file.nodes if node.is_test]
    assert tests == ["tests/test_things.py::test_one", "tests/test_things.py::TestGroup.test_two"]
    assert not any(node.is_test for node in outside_a_test_file.nodes)


def test_a_line_is_governed_by_every_enclosing_anchor_innermost_first() -> None:
    """Tests [[REQ-ANC-004]]."""
    graph = graph_of({"src/accuracy.py": CODE})

    line_inside_helper = CODE.splitlines().index("            pass") + 1
    anchors = [node.id for node in graph.anchors_at("src/accuracy.py", line_inside_helper)]

    assert anchors == [
        "src/accuracy.py::Worksheet.total.helper",
        "src/accuracy.py::Worksheet.total",
        "src/accuracy.py::Worksheet",
        "src/accuracy.py",
    ]


COLUMNS_CODE = '''\
def check(value):
    """Check one point. [[REQ-ACC-001]]

    Also [[REQ-ACC-002]].
    """
    return value  # [[REQ-ACC-003]]
'''


def test_links_in_docstrings_and_comments_record_their_columns_in_the_file() -> None:
    """A link in a docstring or comment records the columns it covers on its line of the file, not of the docstring.

    Tests [[REQ-EDT-001]].
    """
    lines = COLUMNS_CODE.splitlines()

    links = read_python("src/check.py", COLUMNS_CODE).links

    for link in links:
        assert link.columns is not None
        line = lines[link.location.line - 1]
        assert line[link.columns.start : link.columns.end] == f"[[{link.target}]]"
    assert [link.target for link in links] == ["REQ-ACC-001", "REQ-ACC-002", "REQ-ACC-003"]
