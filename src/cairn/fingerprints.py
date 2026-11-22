"""Fingerprints: hashes of a node's content that change only when its meaning may have changed.

Each reader normalizes its own kind of content (the Markdown reader collapses whitespace and Markdown emphasis; the
Python adapter drops comments and joins the syntax tree's tokens) and hashes the result here, so all fingerprints are
computed the same way.

Design: [[design/tracking#fingerprints]]
"""

from __future__ import annotations

import hashlib
import re

# Emphasis markers at the edge of a word: `*word*`, `**word**`, `_word_`. Underscores inside words are kept.
EMPHASIS_PATTERN = re.compile(r"(?<!\w)[*_]+|[*_]+(?!\w)")

# How many hex digits of the hash are kept. Twelve digits (48 bits) make a collision between two versions of the same
# node practically impossible, and keep fingerprints short enough to read in the lock file.
FINGERPRINT_LENGTH = 12


def fingerprint(normalized: str) -> str:
    """Return the fingerprint of already normalized content.

    It is the hash that [[REQ-FP-001]], [[REQ-FP-002]] and [[REQ-FP-003]] each ask for.
    """
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:FINGERPRINT_LENGTH]


def collapse_whitespace(text: str) -> str:
    """Return the text with every run of whitespace replaced by one space, and none at the ends."""
    return " ".join(text.split())


def markdown_content(text: str) -> str:
    """Return Markdown text normalized for a fingerprint: emphasis markers removed and whitespace collapsed.

    Implements the normalizing of [[REQ-FP-002]].
    """
    return collapse_whitespace(EMPHASIS_PATTERN.sub("", text))
