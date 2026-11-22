"""The rules table: what happens when an end of a tracked link changes, and which end of a link is upstream.

A rule names a relation, the end it watches and a level. Cairn ships the defaults of [[REQ-RUL-003]] in
`DEFAULT_RULES`; a `[[rule]]` table in `cairn.toml` replaces the default for the same relation and end.

The link to [[REQ-RUL-003]] stays on the module because the defaults are a constant, and a constant is not an anchor.

Design: [[design/tracking#rules]]
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from cairn.model import NodeKind, Relation


class End(StrEnum):
    """An end of a tracked link. The upstream end is the intent side ([[REQ-RUL-002]])."""

    UPSTREAM = "upstream"
    DOWNSTREAM = "downstream"


class Level(StrEnum):
    """What a change at a watched end does to the link, from strongest to weakest."""

    SUSPECT = "suspect"
    WARN = "warn"
    NONE = "none"


@dataclass(frozen=True)
class Rule:
    """One row of the rules table ([[REQ-RUL-001]]).

    Attributes:
        relation: The relation the rule is for.
        watches: The ends it watches.
        level: What a change at a watched end does.
    """

    relation: Relation
    watches: tuple[End, ...]
    level: Level


BOTH = (End.UPSTREAM, End.DOWNSTREAM)

DEFAULT_RULES = (
    Rule(Relation.IMPLEMENTS, (End.UPSTREAM,), Level.SUSPECT),
    Rule(Relation.IMPLEMENTS, (End.DOWNSTREAM,), Level.WARN),
    Rule(Relation.TESTS, BOTH, Level.SUSPECT),
    Rule(Relation.REFINES, (End.UPSTREAM,), Level.SUSPECT),
    Rule(Relation.EXPLAINS, (End.UPSTREAM,), Level.SUSPECT),
)

# Which end of an `explains` link is upstream depends on what the doc explains: a doc is the intent behind code, but a
# requirement is the intent a doc explains (see `upstream_is_origin`).
CODE_KINDS = (NodeKind.MODULE, NodeKind.SYMBOL)


class RuleError(ValueError):
    """A `[[rule]]` in `cairn.toml` cannot be used."""


def level_for(rules: tuple[Rule, ...], relation: Relation, end: End) -> Level:
    """Return what a change at one end of a link with this relation does.

    That is the strongest level of the rules that watch that end, or `none` if no rule does.
    """
    levels = [rule.level for rule in rules if rule.relation is relation and end in rule.watches]
    for level in (Level.SUSPECT, Level.WARN):
        if level in levels:
            return level
    return Level.NONE


def with_overrides(entries: list[dict[str, Any]]) -> tuple[Rule, ...]:
    """Return the default rules with `[[rule]]` entries from `cairn.toml` applied.

    An entry replaces the default rows for the same relation that watch any of the same ends; for `watches = "both"`,
    that is every row for the relation.

    Implements the overrides of [[REQ-RUL-001]].

    Raises:
        RuleError: An entry is missing a key, or names an unknown relation, end or level.
    """
    rules = list(DEFAULT_RULES)
    for entry in entries:
        override = _read_rule(entry)
        rules = [rule for rule in rules if not _replaced_by(rule, override)]
        rules.append(override)
    return tuple(rules)


def upstream_is_origin(relation: Relation, origin_kind: NodeKind, target_kind: NodeKind, origin_is_doc: bool) -> bool:
    """Return whether a link's origin (the end it was first written in) is its upstream end.

    Implements the table of [[REQ-RUL-002]].

    Args:
        relation: The link's relation.
        origin_kind: The kind of node at the link's origin.
        target_kind: The kind of node at the link's target.
        origin_is_doc: Whether the origin is a page or doc section.
    """
    if relation is Relation.REFINES:
        # The refining requirement writes the link; the refined one is upstream.
        return False
    if relation in (Relation.IMPLEMENTS, Relation.TESTS):
        return origin_kind is NodeKind.REQUIREMENT
    # explains: the doc is upstream of code, and a requirement is upstream of the doc that explains it.
    if origin_is_doc:
        return target_kind in CODE_KINDS
    return origin_kind is NodeKind.REQUIREMENT


def _read_rule(entry: dict[str, Any]) -> Rule:
    for key in ("relation", "watches", "level"):
        if key not in entry:
            raise RuleError(f"a [[rule]] has no {key!r}")
    try:
        relation = Relation(entry["relation"])
        level = Level(entry["level"])
    except ValueError as error:
        raise RuleError(f"a [[rule]] has an unknown relation or level: {error}") from error
    watches: tuple[End, ...]
    if entry["watches"] == "both":
        watches = BOTH
    else:
        try:
            watches = (End(entry["watches"]),)
        except ValueError as error:
            raise RuleError("a [[rule]]'s watches must be 'upstream', 'downstream' or 'both'") from error
    return Rule(relation, watches, level)


def _replaced_by(rule: Rule, override: Rule) -> bool:
    return rule.relation is override.relation and any(end in override.watches for end in rule.watches)
