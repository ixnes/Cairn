"""Tests for finding links in a line of text."""

from cairn.links import find_links


def test_a_link_is_its_target_in_double_brackets() -> None:
    """Every `[[target]]` in a line is a link, and the text between the brackets is its target.

    Design: [[design/reading#link-syntax]]
    """
    found = find_links("See [[REQ-SUS-001]] and [[approach#tests]].")

    assert [link.target for link in found] == ["REQ-SUS-001", "approach#tests"]


def test_a_relation_in_braces_right_after_a_link_is_its_explicit_relation() -> None:
    """`{relation}` directly after a link is read as its explicit relation; a link without one has none.

    Design: [[design/reading#link-syntax]]
    """
    found = find_links("See [[REQ-SUS-001]] and [[approach#tests]]{explains}.")

    assert [link.explicit_relation for link in found] == [None, "explains"]


def test_links_in_code_spans_are_ignored() -> None:
    """Link syntax inside backticks is an example, not a link.

    Design: [[design/reading#link-syntax]]
    """
    found = find_links("Write `[[target]]` to link, like [[REQ-LNK-001]].")

    assert [link.target for link in found] == ["REQ-LNK-001"]
