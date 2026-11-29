"""Tests for the Python adapter: symbols, tests, claims, and where links attach."""

from cairn.adapters.python import read_python
from cairn.model import LinkContext, Node, NodeKind, Severity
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
    """The file is a module node named by its path, and each class, function and method a symbol named
    `path::Qualified.name`, nested functions included.

    Design: [[design/python#symbols]]
    """
    parsed = read_python("src/accuracy.py", CODE)

    assert [(node.id, node.kind) for node in parsed.nodes] == [
        ("src/accuracy.py", NodeKind.MODULE),
        ("src/accuracy.py::within_tolerance", NodeKind.SYMBOL),
        ("src/accuracy.py::Worksheet", NodeKind.SYMBOL),
        ("src/accuracy.py::Worksheet.total", NodeKind.SYMBOL),
        ("src/accuracy.py::Worksheet.total.helper", NodeKind.SYMBOL),
    ]


def test_a_link_in_the_module_docstring_attaches_to_the_module() -> None:
    """A link in the module docstring attaches to the module.

    Design: [[design/python#attachment]]
    """
    assert origins_by_target("src/accuracy.py", CODE)["REQ-ACC-001"] == "src/accuracy.py"


def test_a_comment_block_above_a_decorated_definition_attaches_to_it() -> None:
    """A link in a comment block directly above a definition attaches to it, with its decorators counted as part of it.

    Design: [[design/python#attachment]]
    """
    assert origins_by_target("src/accuracy.py", CODE)["REQ-ACC-002"] == "src/accuracy.py::within_tolerance"


def test_a_link_in_a_docstring_attaches_to_its_definition() -> None:
    """A link in a function's docstring attaches to that function.

    Design: [[design/python#attachment]]
    """
    assert origins_by_target("src/accuracy.py", CODE)["REQ-ACC-003"] == "src/accuracy.py::within_tolerance"


def test_a_comment_inside_a_function_attaches_to_the_innermost_symbol() -> None:
    """A comment after code inside a function attaches to the innermost symbol around it.

    Design: [[design/python#attachment]]
    """
    assert origins_by_target("src/accuracy.py", CODE)["REQ-ACC-004"] == "src/accuracy.py::within_tolerance"


def test_comments_before_the_first_statement_attach_to_the_module() -> None:
    """A header comment, before the module's first statement and above no definition, attaches to the module.

    Design: [[design/python#attachment]]
    """
    code = "# Header comment: [[REQ-ACC-001]]\n\nimport os\n"

    assert origins_by_target("src/tool.py", code) == {"REQ-ACC-001": "src/tool.py"}


def test_a_design_line_in_the_module_docstring_has_its_own_context() -> None:
    """A link on a `Design:` line of the module docstring gets the design-line context, so it becomes `explains`.

    Design: [[design/python#design-lines]]
    """
    contexts = {link.target: link.context for link in read_python("src/accuracy.py", CODE).links}

    assert contexts["design#tolerances"] is LinkContext.DESIGN_LINE
    assert contexts["REQ-ACC-001"] is LinkContext.CODE_ANCHOR


DESIGN_LINES = '''\
def test_boundary():
    """The boundary passes.

    Design: [[design#tolerances]]
    """


def helper():
    """Help the test.

    Design: [[design#tolerances]]
    """
'''


def test_a_design_line_in_a_tests_docstring_has_the_design_context() -> None:
    """A link on a `Design:` line of a test's docstring gets the design-line context, as in a module's docstring.

    Design: [[design/python#design-lines]]
    """
    links = read_python("tests/test_accuracy.py", DESIGN_LINES).links

    (link,) = [link for link in links if link.origin == "tests/test_accuracy.py::test_boundary"]
    assert link.context is LinkContext.DESIGN_LINE


def test_a_design_line_in_any_other_docstring_is_ordinary_text() -> None:
    """In the docstring of a function that is not a test, a `Design:` line is ordinary text, so its link is a code link.

    Design: [[design/python#design-lines]]
    """
    links = read_python("tests/test_accuracy.py", DESIGN_LINES).links

    (link,) = [link for link in links if link.origin == "tests/test_accuracy.py::helper"]
    assert link.context is LinkContext.CODE_ANCHOR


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


def test_a_name_defined_twice_is_one_symbol_over_both_definitions() -> None:
    """A property and its setter are one symbol, covering both definitions and keeping both docstrings.

    Design: [[design/python#same-name]]
    """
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


def test_links_in_every_definition_of_a_name_attach_to_its_one_symbol() -> None:
    """Links in the docstrings and comments of either definition of a property attach to the one symbol.

    Design: [[design/python#same-name]]
    """
    assert origins_by_target("src/gauge.py", SETTER_CODE) == {
        "REQ-ACC-001": "src/gauge.py::Gauge.reading",
        "REQ-ACC-002": "src/gauge.py::Gauge.reading",
        "REQ-ACC-003": "src/gauge.py::Gauge.reading",
        "REQ-ACC-004": "src/gauge.py::Gauge.reading",
    }


def test_a_method_between_two_definitions_of_a_name_keeps_its_own_lines() -> None:
    """A method written between a property and its setter is the innermost anchor of its own lines.

    Design: [[design/python#same-name]]
    """
    graph = graph_of({"src/gauge.py": SETTER_CODE})

    line_inside_reset = SETTER_CODE.splitlines().index("        pass") + 1
    anchors = [node.id for node in graph.anchors_at("src/gauge.py", line_inside_reset)]

    assert anchors[0] == "src/gauge.py::Gauge.reset"


TESTS_CODE = (
    "def test_one():\n    pass\n\nclass TestGroup:\n    def test_two(self):\n        pass\n\ndef helper():\n    pass\n"
)


def test_pytest_functions_and_methods_in_a_test_file_are_tests() -> None:
    """In a `test_*.py` file, functions and methods whose names start with `test` are tests, and nothing else is.

    Design: [[design/python#tests]]
    """
    parsed = read_python("tests/test_things.py", TESTS_CODE)

    tests = [node.id for node in parsed.nodes if node.is_test]
    assert tests == ["tests/test_things.py::test_one", "tests/test_things.py::TestGroup.test_two"]


def test_functions_outside_a_test_file_are_not_tests() -> None:
    """A function named `test_...` in a file that is not a test file is not a test.

    Design: [[design/python#tests]]
    """
    parsed = read_python("src/helpers.py", TESTS_CODE)

    assert not any(node.is_test for node in parsed.nodes)


def test_a_line_is_governed_by_every_enclosing_anchor_innermost_first() -> None:
    """The anchors of a line in a nested function are that function, each enclosing symbol, then the module.

    Design: [[design/graph#anchors-at]]
    """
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

    Internal: that a diagnostic covers the link alone is tested through the language server in
    `tests/requirements/test_lsp.py`; this checks the columns the adapter records for links in docstrings and comments.
    """
    lines = COLUMNS_CODE.splitlines()

    links = read_python("src/check.py", COLUMNS_CODE).links

    for link in links:
        assert link.columns is not None
        line = lines[link.location.line - 1]
        assert line[link.columns.start : link.columns.end] == f"[[{link.target}]]"
    assert [link.target for link in links] == ["REQ-ACC-001", "REQ-ACC-002", "REQ-ACC-003"]


CLAIMS_CODE = '''\
def test_wrapped():
    """A claim wrapped
    over two lines.

    Tests [[REQ-ACC-001]].
    """


def test_bare():
    pass


def test_internal():
    """A helper rounds half up.

    Internal: pins down a helper no requirement mentions.
    """


def test_internal_without_reason():
    """A helper rounds half up.

    Internal:
    """
'''


def node_of_test(test_name: str) -> Node:
    parsed = read_python("tests/test_claims.py", CLAIMS_CODE)
    return next(node for node in parsed.nodes if node.id == f"tests/test_claims.py::{test_name}")


def test_a_tests_claim_is_its_docstrings_first_paragraph_on_one_line() -> None:
    """A test's claim is the first paragraph of its docstring, with its line breaks joined by spaces.

    Design: [[design/python#claims]]
    """
    assert node_of_test("test_wrapped").claim == "A claim wrapped over two lines."


def test_a_test_without_a_docstring_has_no_claim() -> None:
    """A test with no docstring has no claim.

    Design: [[design/python#claims]]
    """
    assert node_of_test("test_bare").claim is None


def test_an_internal_paragraph_marks_a_test_internal_with_its_reason() -> None:
    """A docstring paragraph that starts with `Internal:` marks the test internal, and the rest of it is the reason.

    Design: [[design/python#internal]]
    """
    assert node_of_test("test_internal").internal_reason == "pins down a helper no requirement mentions."
    assert node_of_test("test_wrapped").internal_reason is None


def test_an_internal_mark_without_a_reason_is_an_error() -> None:
    """`Internal:` with nothing after it is an error at the test.

    Design: [[design/python#internal]]
    """
    findings = read_python("tests/test_claims.py", CLAIMS_CODE).findings

    assert [(finding.severity, finding.location.line if finding.location else None) for finding in findings] == [
        (Severity.ERROR, 20)
    ]
    assert "test_internal_without_reason" in findings[0].message
