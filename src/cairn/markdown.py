"""Reading Markdown files: pages, requirements, doc sections, field lines and links.

A Markdown file under the docs root is a page. In a file that belongs to a source, a heading with an ID is a
requirement and a heading without one only groups requirements. In any other page, every heading is a doc section.
Links are found everywhere except in code blocks and code spans.

Design: [[design/reading#markdown]]
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from cairn.config import Config, Source
from cairn.fingerprints import collapse_whitespace, fingerprint, markdown_content
from cairn.links import LINK_PATTERN, find_links
from cairn.model import (
    Columns,
    Field,
    Finding,
    LinkContext,
    Location,
    Node,
    NodeKind,
    ParsedFile,
    Severity,
    WrittenLink,
)

REQUIREMENT_FIELD_KEYS = {"refines", "revision", "tags", "test", "withdrawn"}
SECTION_FIELD_KEYS = {"explains", "tags"}

HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
EXPLICIT_ID_PATTERN = re.compile(r"\s*\{#([^\s{}]+)\}$")
FIELD_PATTERN = re.compile(r"^([a-z][a-z_-]*):\s*(.*)$")
FENCE_PATTERN = re.compile(r"^ {0,3}(`{3,}|~{3,})")
NOTE_PREFIX = "Note:"

CONTEXT_FOR_FIELD = {
    "refines": LinkContext.REFINES_FIELD,
    "explains": LinkContext.EXPLAINS_FIELD,
}


@dataclass
class _Heading:
    """A heading line, and what the reader decides it is."""

    index: int
    """The 0-based line index of the heading."""

    level: int
    title: str
    explicit_id: str | None
    node_id: str | None = None
    """The node the heading is, or None for a heading that only groups requirements."""

    field_count: int = 0
    """How many field lines follow the heading."""


def read_markdown(path: str, text: str, config: Config) -> ParsedFile:
    """Read one Markdown file.

    Args:
        path: The file's path relative to the repository root, with `/` separators.
        text: The file's content.
        config: The repository's configuration, which says whether the file is a page and which source it is in.

    Returns:
        The page, requirements and doc sections the file defines, the links written in it, and any problems found.
    """
    lines = text.splitlines()
    in_code_block = _mark_code_blocks(lines)
    headings = _find_headings(lines, in_code_block)
    result = ParsedFile(page_id=config.page_id_for(path))
    source = config.source_for(path)

    if result.page_id is not None:
        result.nodes.append(_page_node(path, result.page_id, lines, headings))

    _decide_heading_nodes(path, headings, source, result)
    for heading in headings:
        heading.field_count = _count_field_lines(lines, in_code_block, heading.index + 1)
    for heading_number, heading in enumerate(headings):
        if heading.node_id is not None:
            node = _heading_node(path, lines, headings, heading_number, source)
            result.nodes.append(node)
            result.findings.extend(_check_fields(node))

    result.links.extend(_find_written_links(path, lines, in_code_block, headings, result.page_id))
    return result


def _mark_code_blocks(lines: list[str]) -> list[bool]:
    """Return, for each line, whether it is inside a fenced code block (fence lines included).

    Those lines are not scanned for headings, fields or links ([[REQ-LNK-011]]).
    """
    in_code_block = []
    open_fence: str | None = None
    for line in lines:
        fence = _fence_on(line)
        if open_fence is None:
            if fence is not None:
                open_fence = fence
            in_code_block.append(open_fence is not None)
        else:
            in_code_block.append(True)
            if _closes(fence, open_fence, line):
                open_fence = None
    return in_code_block


def _fence_on(line: str) -> str | None:
    """Return the run of backticks or tildes that starts a line, or None."""
    match = FENCE_PATTERN.match(line)
    if match is None:
        return None
    return match.group(1)


def _closes(fence: str | None, open_fence: str, line: str) -> bool:
    """Return whether a line closes an open fence: the same character, at least as many, and nothing else."""
    if fence is None:
        return False
    same_character = fence[0] == open_fence[0]
    long_enough = len(fence) >= len(open_fence)
    nothing_after = line.strip() == fence
    return same_character and long_enough and nothing_after


def _find_headings(lines: list[str], in_code_block: list[bool]) -> list[_Heading]:
    """Return every heading, with its explicit `{#ID}` taken off the end of its title ([[REQ-FMT-001]])."""
    headings = []
    for index, line in enumerate(lines):
        if in_code_block[index]:
            continue
        match = HEADING_PATTERN.match(line)
        if match is None:
            continue
        title = match.group(2)
        explicit_id = None
        id_match = EXPLICIT_ID_PATTERN.search(title)
        if id_match:
            explicit_id = id_match.group(1)
            title = title[: id_match.start()].strip()
        headings.append(_Heading(index=index, level=len(match.group(1)), title=title, explicit_id=explicit_id))
    return headings


def _page_node(path: str, page_id: str, lines: list[str], headings: list[_Heading]) -> Node:
    title = page_id
    for heading in headings:
        if heading.level == 1:
            title = heading.title
            break
    whole_page = _join(lines)
    return Node(
        id=page_id,
        kind=NodeKind.PAGE,
        location=Location(path, 1),
        end_line=max(len(lines), 1),
        title=title,
        fingerprint=fingerprint(markdown_content(whole_page)),
        source_text=whole_page,
    )


def _decide_heading_nodes(path: str, headings: list[_Heading], source: Source | None, result: ParsedFile) -> None:
    """Set each heading's node ID and record the page's anchors.

    In a source file, a heading with an explicit ID is a requirement ([[REQ-FMT-001]]) and one without only groups
    requirements ([[REQ-FMT-005]]). In any other page, every heading is a doc section, anchored by its explicit ID or
    its slug ([[REQ-FMT-007]]).

    Also reports requirement IDs that do not match their source's pattern ([[REQ-SRC-004]]).
    """
    used_slugs: set[str] = set()
    for heading in headings:
        anchor = heading.explicit_id or _unique_slug(heading.title, used_slugs)

        if source is not None:
            if heading.explicit_id is None:
                continue
            if not source.matches(heading.explicit_id):
                message = (
                    f"heading ID {heading.explicit_id!r} is in source {source.id!r} "
                    f"but does not match its pattern {source.id_pattern.pattern!r}"
                )
                result.findings.append(Finding(Severity.ERROR, message, Location(path, heading.index + 1)))
                continue
            heading.node_id = heading.explicit_id
        elif result.page_id is not None:
            heading.node_id = f"{result.page_id}#{anchor}"

        if result.page_id is not None and heading.node_id is not None:
            result.anchors[anchor] = heading.node_id


def _heading_node(
    path: str, lines: list[str], headings: list[_Heading], heading_number: int, source: Source | None
) -> Node:
    """Return the requirement or doc section a heading is, with its content and fingerprint.

    A requirement's content ends at the next heading of any level, so a nested requirement is not part of it
    ([[REQ-FMT-006]]); its statement is that content without the notes ([[REQ-FMT-003]]), and only the statement is
    fingerprinted ([[REQ-FP-001]]). A doc section's body runs to the next heading of the same or a higher level
    ([[REQ-FMT-007]]) and is what its fingerprint covers ([[REQ-FP-002]]).
    """
    heading = headings[heading_number]
    assert heading.node_id is not None
    first_body_index = heading.index + 1 + heading.field_count
    fields = tuple(_read_field(path, lines, index) for index in range(heading.index + 1, first_body_index))

    if source is not None:
        body_end = _next_heading_index(headings, heading_number, any_level=True, line_count=len(lines))
        statement, notes = _split_notes(lines[first_body_index:body_end])
        return Node(
            id=heading.node_id,
            kind=NodeKind.REQUIREMENT,
            location=Location(path, heading.index + 1),
            end_line=body_end,
            title=heading.title,
            text=statement,
            notes=notes,
            fields=fields,
            source_id=source.id,
            fingerprint=fingerprint(collapse_whitespace(statement)),
            source_text=_join(lines[heading.index : body_end]),
            withdrawn=_withdrawn_reason(fields),
        )

    body_end = _next_heading_index(headings, heading_number, any_level=False, line_count=len(lines))
    body = _join(lines[first_body_index:body_end])
    return Node(
        id=heading.node_id,
        kind=NodeKind.SECTION,
        location=Location(path, heading.index + 1),
        end_line=body_end,
        title=heading.title,
        text=body,
        fields=fields,
        fingerprint=fingerprint(markdown_content(body)),
        source_text=_join(lines[heading.index : body_end]),
    )


def _next_heading_index(headings: list[_Heading], heading_number: int, any_level: bool, line_count: int) -> int:
    """Return the line index where a heading's content ends.

    That is the next heading of any level, or of the same or a higher level, or the end of the file.
    """
    level = headings[heading_number].level
    for later in headings[heading_number + 1 :]:
        if any_level or later.level <= level:
            return later.index
    return line_count


def _count_field_lines(lines: list[str], in_code_block: list[bool], start: int) -> int:
    """Return how many `key: value` lines directly follow a heading: its fields ([[REQ-FMT-002]])."""
    count = 0
    index = start
    while index < len(lines) and not in_code_block[index] and FIELD_PATTERN.match(lines[index]):
        count += 1
        index += 1
    return count


def _read_field(path: str, lines: list[str], index: int) -> Field:
    match = FIELD_PATTERN.match(lines[index])
    assert match is not None
    return Field(key=match.group(1), value=match.group(2).strip(), location=Location(path, index + 1))


def _withdrawn_reason(fields: tuple[Field, ...]) -> str:
    """Return the reason a requirement's `withdrawn:` field gives, or an empty string if it has none.

    Implements [[REQ-FMT-013]]. A `withdrawn:` field with no text still withdraws the requirement.
    """
    for node_field in fields:
        if node_field.key == "withdrawn":
            return node_field.value or "withdrawn"
    return ""


def _split_notes(body: list[str]) -> tuple[str, str]:
    """Split a requirement's body into its statement and its notes, which start at the first `Note:` paragraph.

    Implements [[REQ-FMT-004]].
    """
    for index, line in enumerate(body):
        starts_paragraph = index == 0 or body[index - 1].strip() == ""
        if starts_paragraph and line.startswith(NOTE_PREFIX):
            return _join(body[:index]), _join(body[index:])
    return _join(body), ""


def _check_fields(node: Node) -> list[Finding]:
    """Return a warning for each field that has no effect: an unknown key, or a link field with no link in it.

    The known keys differ between a requirement ([[REQ-FMT-002]]) and a doc section ([[REQ-FMT-008]]).
    """
    known_keys = REQUIREMENT_FIELD_KEYS if node.kind is NodeKind.REQUIREMENT else SECTION_FIELD_KEYS
    findings = []
    for node_field in node.fields:
        if node_field.key not in known_keys:
            known = ", ".join(sorted(known_keys))
            message = f"field {node_field.key!r} has no effect on a {node.kind.value}; known fields are: {known}"
            findings.append(Finding(Severity.WARNING, message, node_field.location))
        elif node_field.key in CONTEXT_FOR_FIELD and not LINK_PATTERN.search(node_field.value):
            message = f"field {node_field.key!r} has no [[link]] in it"
            findings.append(Finding(Severity.WARNING, message, node_field.location))
    return findings


def _find_written_links(
    path: str,
    lines: list[str],
    in_code_block: list[bool],
    headings: list[_Heading],
    page_id: str | None,
) -> list[WrittenLink]:
    written = []
    heading_number = -1
    for index, line in enumerate(lines):
        while heading_number + 1 < len(headings) and headings[heading_number + 1].index <= index:
            heading_number += 1
        if in_code_block[index]:
            continue

        origin = page_id
        context = LinkContext.PROSE
        if heading_number >= 0:
            heading = headings[heading_number]
            if heading.node_id is not None:
                origin = heading.node_id
            context = _context_of_line(lines, heading, index)

        for found in find_links(line):
            written.append(
                WrittenLink(
                    target=found.target,
                    explicit_relation=found.explicit_relation,
                    origin=origin,
                    location=Location(path, index + 1),
                    context=context,
                    columns=Columns(found.start, found.end),
                )
            )
    return written


def _context_of_line(lines: list[str], heading: _Heading, index: int) -> LinkContext:
    is_field_line = heading.index < index <= heading.index + heading.field_count
    if not is_field_line:
        return LinkContext.PROSE
    match = FIELD_PATTERN.match(lines[index])
    assert match is not None
    return CONTEXT_FOR_FIELD.get(match.group(1), LinkContext.OTHER_FIELD)


def _unique_slug(title: str, used: set[str]) -> str:
    """Return the anchor MkDocs generates for a heading, made unique on the page the way MkDocs does."""
    slug = slugify(title)
    candidate = slug
    number = 1
    while candidate in used:
        candidate = f"{slug}_{number}"
        number += 1
    used.add(candidate)
    return candidate


def slugify(title: str) -> str:
    """Return the anchor Python-Markdown's table of contents generates for a heading title.

    It is a doc section's anchor when its heading has no explicit ID ([[REQ-FMT-007]]).
    """
    # The table of contents slugs the rendered heading, so link syntax, backticks and emphasis go first.
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title)
    text = text.replace("`", "").replace("*", "")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^\w\s-]", "", text).strip().lower()
    return re.sub(r"[-\s]+", "-", text)


def _join(lines: list[str]) -> str:
    return "\n".join(line.rstrip() for line in lines).strip()
