"""Tests for the rules table and for which end of a link is upstream."""

import pytest

from cairn.model import Relation
from cairn.rules import DEFAULT_RULES, End, Level, RuleError, level_for, with_overrides
from cairn.tracking import tracked
from support import graph_of


def test_the_default_rules_make_intent_changes_suspect_and_code_changes_warnings() -> None:
    """By default a change upstream makes a link suspect, code that implements only warns, and tests are watched at
    both ends.

    Design: [[design/tracking#rules]]
    """
    levels = {(relation, end): level_for(DEFAULT_RULES, relation, end) for relation in Relation for end in End}

    assert levels == {
        (Relation.IMPLEMENTS, End.UPSTREAM): Level.SUSPECT,
        (Relation.IMPLEMENTS, End.DOWNSTREAM): Level.WARN,
        (Relation.TESTS, End.UPSTREAM): Level.SUSPECT,
        (Relation.TESTS, End.DOWNSTREAM): Level.SUSPECT,
        (Relation.REFINES, End.UPSTREAM): Level.SUSPECT,
        (Relation.REFINES, End.DOWNSTREAM): Level.NONE,
        (Relation.EXPLAINS, End.UPSTREAM): Level.SUSPECT,
        (Relation.EXPLAINS, End.DOWNSTREAM): Level.NONE,
    }


def test_a_rule_in_the_config_replaces_the_default_for_its_relation_and_end() -> None:
    """A `[[rule]]` replaces the default rule for the same relation and end, and leaves the others alone.

    Design: [[design/tracking#rules]]
    """
    rules = with_overrides([{"relation": "implements", "watches": "downstream", "level": "none"}])

    assert level_for(rules, Relation.IMPLEMENTS, End.DOWNSTREAM) is Level.NONE
    assert level_for(rules, Relation.IMPLEMENTS, End.UPSTREAM) is Level.SUSPECT


def test_a_rule_with_an_unknown_level_is_refused() -> None:
    """A `[[rule]]` that names something cairn does not know is refused, naming what is wrong.

    Internal: no requirement says what happens to a rule that names something cairn does not know; pins down that it is
    refused, naming what is wrong.
    """
    with pytest.raises(RuleError, match="unknown relation or level"):
        with_overrides([{"relation": "implements", "watches": "upstream", "level": "panic"}])


def test_the_upstream_end_is_the_intent_side_of_every_relation() -> None:
    """Upstream is the requirement for code and tests, the refined requirement, the doc for code it explains, and the
    requirement for a doc that explains it.

    Design: [[design/tracking#rules]]
    """
    files = {
        "docs/spec/acc.md": "### A {#REQ-ACC-001}\n\nA.\n\n### B {#REQ-ACC-002}\nrefines: [[REQ-ACC-001]]\n\nB.\n",
        "docs/design.md": "## Why {#why}\nexplains: [[REQ-ACC-001]], [[src/acc.py]]\n\nBecause.\n",
        "src/acc.py": '"""[[REQ-ACC-001]]"""\n',
        "tests/test_acc.py": 'def test_b():\n    """[[REQ-ACC-002]]"""\n',
    }
    graph = graph_of(files)

    named = {(link.downstream, link.upstream) for link in (tracked(graph, each) for each in graph.links)}

    assert named == {
        ("src/acc.py", "REQ-ACC-001"),
        ("tests/test_acc.py::test_b", "REQ-ACC-002"),
        ("REQ-ACC-002", "REQ-ACC-001"),
        ("src/acc.py", "design#why"),
        ("design#why", "REQ-ACC-001"),
    }
