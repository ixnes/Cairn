"""Tests for fingerprints: they change when meaning may have changed, and not for formatting."""

from cairn.adapters.python import read_python
from cairn.markdown import read_markdown
from support import spec_config

CODE = '''\
def within(value):
    """Check one point."""
    return value  # the simple case
'''

SPEC = """\
### Tolerance rule {#REQ-ACC-001}
tags: math

Apply the larger tolerance.

Note: From the customer.
"""

DESIGN = """\
## Tolerances {#tolerances}

Two *tolerances* are computed.
"""


def fingerprint_of_code(text: str, node_id: str = "src/acc.py::within") -> str:
    nodes = {node.id: node for node in read_python("src/acc.py", text).nodes}
    return nodes[node_id].fingerprint


def fingerprint_of_markdown(path: str, text: str, node_id: str) -> str:
    nodes = {node.id: node for node in read_markdown(path, text, spec_config()).nodes}
    return nodes[node_id].fingerprint


def test_changing_whitespace_or_comments_keeps_a_code_fingerprint() -> None:
    """Changing only whitespace or comments, links in comments included, leaves a code node's fingerprint unchanged.

    Design: [[design/tracking#fingerprints]]
    """
    reformatted = 'def within( value ):\n\n    """Check one point."""\n    return   value  # [[REQ-ACC-001]]\n'

    assert fingerprint_of_code(reformatted) == fingerprint_of_code(CODE)


def test_changing_a_docstring_or_the_code_changes_the_fingerprint() -> None:
    """A code node's fingerprint covers its code and its docstring.

    Design: [[design/tracking#fingerprints]]
    """
    new_docstring = CODE.replace("Check one point.", "Check every point.")
    new_code = CODE.replace("return value", "return 0")

    assert fingerprint_of_code(new_docstring) != fingerprint_of_code(CODE)
    assert fingerprint_of_code(new_code) != fingerprint_of_code(CODE)


def test_a_requirements_fingerprint_covers_its_statement_only() -> None:
    """Changing a requirement's title, fields or notes keeps its fingerprint; changing its statement does not.

    Design: [[design/tracking#fingerprints]]
    """
    path = "docs/spec/acc.md"
    original = fingerprint_of_markdown(path, SPEC, "REQ-ACC-001")
    around_the_statement = (
        SPEC.replace("Tolerance rule", "Tolerances").replace("math", "numbers").replace("customer", "client")
    )
    new_statement = SPEC.replace("larger", "smaller")

    assert fingerprint_of_markdown(path, around_the_statement, "REQ-ACC-001") == original
    assert fingerprint_of_markdown(path, new_statement, "REQ-ACC-001") != original


def test_a_doc_sections_fingerprint_ignores_emphasis_and_whitespace() -> None:
    """A doc section's fingerprint does not change when only its emphasis or line breaks do.

    Design: [[design/tracking#fingerprints]]
    """
    path = "docs/design.md"
    plain = DESIGN.replace("*tolerances*", "tolerances").replace("Two ", "Two\n")

    assert fingerprint_of_markdown(path, plain, "design#tolerances") == fingerprint_of_markdown(
        path, DESIGN, "design#tolerances"
    )
