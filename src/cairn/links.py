"""Finding `[[links]]` in a line of text.

Markdown, docstrings and comments all use the same link syntax, so every reader finds links with this module.

Design: [[design/reading#link-syntax]]
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# `[[target]]`, optionally followed directly by `{relation}`.
LINK_PATTERN = re.compile(r"\[\[([^\[\]\n]+?)\]\](?:\{([^{}\n]*)\})?")

# An inline code span: a run of backticks, the code, and the same run of backticks.
CODE_SPAN_PATTERN = re.compile(r"(`+)(.+?)\1")


@dataclass(frozen=True)
class FoundLink:
    """A link found in a line.

    Attributes:
        target: The text between the brackets, without surrounding spaces.
        explicit_relation: The text inside `{...}` after the link, or None if there is none.
        start: The column of the first `[`, counting from 0.
        end: The column just after the link, and after its `{relation}` if it has one.
    """

    target: str
    explicit_relation: str | None
    start: int = 0
    end: int = 0


def find_links(line: str) -> list[FoundLink]:
    """Return the links in one line of text, ignoring any inside inline code spans.

    A link is `[[target]]`, optionally followed directly by `{relation}` ([[REQ-LNK-001]]).
    """
    text = blank_code_spans(line)
    found = []
    for match in LINK_PATTERN.finditer(text):
        target = match.group(1).strip()
        explicit_relation = match.group(2)
        if explicit_relation is not None:
            explicit_relation = explicit_relation.strip()
        found.append(
            FoundLink(target=target, explicit_relation=explicit_relation, start=match.start(), end=match.end())
        )
    return found


def blank_code_spans(line: str) -> str:
    """Return the line with every inline code span replaced by spaces of the same length.

    A link written inside a code span is then not found ([[REQ-LNK-011]]).
    """
    return CODE_SPAN_PATTERN.sub(lambda match: " " * len(match.group(0)), line)
