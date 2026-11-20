"""Tests for finding links in a line of text."""

from cairn.links import find_links


def test_link_target_and_explicit_relation_are_read() -> None:
    """A link is its target, optionally followed by a relation in braces. Tests [[REQ-LNK-001]]."""
    found = find_links("See [[REQ-SUS-001]] and [[decisions#rules]]{explains}.")

    assert [link.target for link in found] == ["REQ-SUS-001", "decisions#rules"]
    assert [link.explicit_relation for link in found] == [None, "explains"]


def test_links_in_code_spans_are_ignored() -> None:
    """Link syntax inside backticks is an example, not a link. Tests [[REQ-LNK-011]]."""
    found = find_links("Write `[[target]]` to link, like [[REQ-LNK-001]].")

    assert [link.target for link in found] == ["REQ-LNK-001"]
