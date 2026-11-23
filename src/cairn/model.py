"""The data types that pass between cairn's modules.

Every reader produces these types, and the link graph is built from them. They are plain frozen dataclasses so that a
reader can tell what a value holds without running the code.

Design: [[architecture#concepts]]
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class NodeKind(StrEnum):
    """What kind of thing a node is: the kinds a link target can be ([[REQ-LNK-002]])."""

    REQUIREMENT = "requirement"
    """A requirement: a heading with an ID in a source file."""

    PAGE = "page"
    """A Markdown page under the docs root."""

    SECTION = "section"
    """A heading in a docs page that is not a requirement."""

    MODULE = "module"
    """A whole code file."""

    SYMBOL = "symbol"
    """A class, function or method."""


class Relation(StrEnum):
    """The relation of a tracked link ([[REQ-LNK-005]]). A link without one is a reference."""

    IMPLEMENTS = "implements"
    TESTS = "tests"
    REFINES = "refines"
    EXPLAINS = "explains"


class LinkContext(StrEnum):
    """Where a link was written, which decides the relation it is given when none is written explicitly."""

    PROSE = "prose"
    """Ordinary Markdown text."""

    REFINES_FIELD = "refines field"
    """A `refines:` field line under a heading."""

    EXPLAINS_FIELD = "explains field"
    """An `explains:` field line under a heading."""

    OTHER_FIELD = "other field"
    """Any other field line."""

    CODE_ANCHOR = "code anchor"
    """A docstring or comment attached to a code anchor."""

    DESIGN_LINE = "design line"
    """A `Design:` line in a module docstring."""


class Severity(StrEnum):
    """How serious a finding is. Errors make `cairn check` fail; warnings do not."""

    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Location:
    """A place in the repository: a file path relative to the repository root, with `/` separators, and a line.

    Line numbers start at 1.
    """

    path: str
    line: int

    def __str__(self) -> str:
        """Return the location as `path:line`."""
        return f"{self.path}:{self.line}"


@dataclass(frozen=True)
class Field:
    """A `key: value` field line under a heading."""

    key: str
    value: str
    location: Location


@dataclass(frozen=True)
class Node:
    """Anything a link can point at.

    Attributes:
        id: The node's ID, as a link would write it.
        kind: What kind of node it is.
        location: Where the node starts.
        end_line: The last line that belongs to the node.
        title: The heading text of a requirement, page or section, or the name of a code node.
        text: The statement of a requirement, the body of a section, or the docstring of a code node.
        notes: The notes of a requirement.
        fields: The field lines under a heading.
        is_test: Whether a code node is a test.
        claim: A test's claim, as its language adapter finds it, or None when it has none ([[REQ-QRY-016]]).
        internal_reason: Why a test is marked internal: an empty string for a mark with no reason, None when it is
            not marked ([[REQ-LNK-014]]).
        source_id: The source a requirement belongs to.
        fingerprint: A hash of the node's content with formatting ignored, so it changes only when the meaning may
            have ([[REQ-FP-001]], [[REQ-FP-002]], [[REQ-FP-003]]).
        withdrawn: For a withdrawn requirement, the reason its `withdrawn:` field gives; empty otherwise.
        source_text: The node's lines as written, kept as its snapshot when a link to it is reviewed
            ([[REQ-LCK-003]]).
    """

    id: str
    kind: NodeKind
    location: Location
    end_line: int
    title: str = ""
    text: str = ""
    notes: str = ""
    fields: tuple[Field, ...] = ()
    is_test: bool = False
    claim: str | None = None
    internal_reason: str | None = None
    source_id: str | None = None
    fingerprint: str = ""
    source_text: str = ""
    withdrawn: str = ""

    @property
    def is_withdrawn(self) -> bool:
        """Whether this is a requirement that has been withdrawn ([[REQ-FMT-013]])."""
        return self.withdrawn != ""


@dataclass(frozen=True)
class WrittenLink:
    """A link as it was written, before its target is resolved.

    Attributes:
        target: The text between the brackets.
        explicit_relation: The relation written after the link as `{relation}`, if any.
        origin: The ID of the node the link is written in, or None when the file it is in is not a node.
        location: Where the link is written.
        context: Where the link is written, for inferring its relation.
        columns: The columns the link covers on its line, so a problem with it can be shown on the link alone.
    """

    target: str
    explicit_relation: str | None
    origin: str | None
    location: Location
    context: LinkContext
    columns: Columns | None = None


@dataclass(frozen=True)
class Columns:
    """The columns a link covers on its line, counting from 0: from its first `[` to just after its last character.

    Attributes:
        start: The column of the first `[`.
        end: The column just after the link, and after its `{relation}` if it has one.
    """

    start: int
    end: int


@dataclass(frozen=True)
class Finding:
    """Something `cairn check` reports.

    Attributes:
        severity: Whether it is an error or a warning.
        message: What is wrong, in a sentence.
        location: The file and line, or None for a problem that is not in a file.
        columns: For a problem with one link, the columns that link covers; None when the problem is the whole line.
    """

    severity: Severity
    message: str
    location: Location | None = None
    columns: Columns | None = None

    def __str__(self) -> str:
        """Return the finding as `path:line: severity: message`."""
        where = f"{self.location}: " if self.location else ""
        return f"{where}{self.severity.value}: {self.message}"


@dataclass
class ParsedFile:
    """What a reader found in one file.

    Attributes:
        nodes: The nodes the file defines.
        links: The links written in the file.
        findings: Problems found while reading it.
        page_id: The ID of the page, for a Markdown file under the docs root.
        anchors: For a page, each heading anchor and the ID of the node it belongs to.
    """

    nodes: list[Node] = field(default_factory=list)
    links: list[WrittenLink] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    page_id: str | None = None
    anchors: dict[str, str] = field(default_factory=dict)
