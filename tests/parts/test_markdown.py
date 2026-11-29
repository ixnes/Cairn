"""Tests for reading Markdown: requirements, doc sections, fields and links."""

from cairn.markdown import read_markdown, slugify
from cairn.model import LinkContext, NodeKind
from support import spec_config

REQUIREMENTS_PAGE = """\
# Links

## Syntax

### Link syntax {#REQ-LNK-001}
refines: [[REQ-USE-001]]
tags: syntax

A link is `[[target]]`.

- It works everywhere.

Note: See the decisions.

### Nested child {#REQ-LNK-002}

Child statement.
"""


def test_a_heading_with_an_id_in_a_source_is_a_requirement() -> None:
    """A heading with `{#ID}` in a source file is a requirement of that source, titled by the heading text.

    Design: [[design/reading#markdown]]
    """
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    requirement = next(node for node in parsed.nodes if node.id == "REQ-LNK-001")
    assert requirement.kind is NodeKind.REQUIREMENT
    assert requirement.title == "Link syntax"
    assert requirement.source_id == "spec"


def test_field_lines_are_read_up_to_the_first_blank_line() -> None:
    """The `key: value` lines directly under a heading, up to the first blank line, are its fields.

    Design: [[design/reading#fields]]
    """
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    requirement = next(node for node in parsed.nodes if node.id == "REQ-LNK-001")
    assert [(field.key, field.value) for field in requirement.fields] == [
        ("refines", "[[REQ-USE-001]]"),
        ("tags", "syntax"),
    ]


def test_the_statement_runs_from_the_fields_to_the_first_note() -> None:
    """A requirement's statement is everything after its fields up to its first note, lists included.

    Design: [[design/reading#fields]]
    """
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    requirement = next(node for node in parsed.nodes if node.id == "REQ-LNK-001")
    assert requirement.text == "A link is `[[target]]`.\n\n- It works everywhere."


def test_a_note_paragraph_starts_the_notes() -> None:
    """A paragraph starting with `Note:` begins the requirement's notes, kept apart from its statement.

    Design: [[design/reading#fields]]
    """
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    requirement = next(node for node in parsed.nodes if node.id == "REQ-LNK-001")
    assert requirement.notes == "Note: See the decisions."


def test_a_heading_without_an_id_in_a_source_only_groups_requirements() -> None:
    """In a source file, a heading without an ID is not a node; only the page and its requirements are.

    Design: [[design/reading#markdown]]
    """
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    assert [node.id for node in parsed.nodes] == ["spec/links", "REQ-LNK-001", "REQ-LNK-002"]


def test_a_nested_requirement_is_not_part_of_its_parent() -> None:
    """A requirement's statement stops at a nested requirement's heading.

    Design: [[design/reading#markdown]]
    """
    page = "### Parent {#REQ-A-001}\n\nParent statement.\n\n#### Child {#REQ-A-002}\n\nChild statement.\n"

    parsed = read_markdown("docs/spec/a.md", page, spec_config())

    parent = next(node for node in parsed.nodes if node.id == "REQ-A-001")
    assert parent.text == "Parent statement."


def test_headings_outside_sources_are_doc_sections_with_mkdocs_anchors() -> None:
    """Outside a source, every heading is a doc section, anchored by its explicit ID or else by the slug MkDocs would
    generate.

    Design: [[design/reading#slugs]]
    """
    page = "# Decisions\n\n## 1. The problem {#problem}\n\nWhy.\n\n## Why `trace` was *rejected*\n\nBecause.\n"

    parsed = read_markdown("docs/decisions.md", page, spec_config())

    assert [node.id for node in parsed.nodes] == [
        "decisions",
        "decisions#decisions",
        "decisions#problem",
        "decisions#why-trace-was-rejected",
    ]
    assert all(node.kind in (NodeKind.PAGE, NodeKind.SECTION) for node in parsed.nodes)


def test_slugs_drop_accents_and_punctuation_like_mkdocs() -> None:
    """A slug drops accents and punctuation, lowercases, and joins words with `-`, as MkDocs does.

    Design: [[design/reading#slugs]]
    """
    assert slugify("Ünïcode & Things!") == "unicode-things"


def test_repeated_headings_get_numbered_slugs_like_mkdocs() -> None:
    """A heading whose slug is already used on the page gets `_1` appended, as MkDocs does.

    Design: [[design/reading#slugs]]
    """
    parsed = read_markdown("docs/page.md", "## Notes\n\n## Notes\n", spec_config())

    assert "page#notes_1" in [node.id for node in parsed.nodes]


DOC_FIELDS_PAGE = "## Tolerances {#tolerances}\nexplains: [[REQ-ACC-001]]\nowner: someone\n\nBody.\n"


def test_a_link_on_an_explains_field_is_written_in_that_field() -> None:
    """A link on a section's `explains:` line belongs to the section, with the `explains:` field as its context.

    Design: [[design/reading#fields]]
    """
    parsed = read_markdown("docs/design.md", DOC_FIELDS_PAGE, spec_config())

    explains_link = parsed.links[0]
    assert explains_link.context is LinkContext.EXPLAINS_FIELD
    assert explains_link.origin == "design#tolerances"


def test_an_unknown_field_on_a_section_is_a_warning() -> None:
    """A field a section does not know is a warning that lists the known ones.

    Internal: tested through the command line in `tests/requirements/test_format.py`; this checks the finding the
    reader makes, and that it lists the known keys.
    """
    parsed = read_markdown("docs/design.md", DOC_FIELDS_PAGE, spec_config())

    assert [str(finding) for finding in parsed.findings] == [
        "docs/design.md:3: warning: field 'owner' has no effect on a section; known fields are: explains, tags"
    ]


def test_a_requirement_id_that_does_not_match_its_source_is_an_error() -> None:
    """A heading ID in a source file that does not match the source's pattern is an error and not a requirement.

    Internal: tested through the command line in `tests/requirements/test_sources.py`; this checks the finding the
    reader makes.
    """
    parsed = read_markdown("docs/spec/a.md", "### Odd {#SRS-1}\n\nText.\n", spec_config())

    assert "does not match its pattern" in str(parsed.findings[0])
    assert [node.id for node in parsed.nodes] == ["spec/a"]


def test_links_in_code_blocks_are_ignored() -> None:
    """Link syntax inside a fenced code block is not a link.

    Design: [[design/reading#markdown]]
    """
    page = "# Page\n\n```markdown\nSee [[REQ-A-001]].\n```\n\nSee [[REQ-A-002]].\n"

    parsed = read_markdown("docs/page.md", page, spec_config())

    assert [link.target for link in parsed.links] == ["REQ-A-002"]


def test_a_refines_or_explains_field_without_a_link_is_a_warning() -> None:
    """A `refines:` or `explains:` field with no link in it is a warning.

    Internal: pins down a warning that [[design/reading#fields]] describes and no requirement asks for.
    """
    spec_page = "### Boundary {#REQ-ACC-002}\nrefines: REQ-ACC-001\n\nThe boundary passes.\n"
    design_page = "## Tolerances {#tolerances}\nexplains: the tolerance rule\n\nBody.\n"

    spec_findings = read_markdown("docs/spec/accuracy.md", spec_page, spec_config()).findings
    design_findings = read_markdown("docs/design.md", design_page, spec_config()).findings

    assert [str(finding) for finding in spec_findings + design_findings] == [
        "docs/spec/accuracy.md:2: warning: field 'refines' has no [[link]] in it",
        "docs/design.md:2: warning: field 'explains' has no [[link]] in it",
    ]


def test_a_link_before_the_first_heading_belongs_to_the_page() -> None:
    """A link written before a page's first heading is written in the page itself, as prose.

    Design: [[design/reading#markdown]]
    """

    page = "Intro: see [[REQ-ACC-001]].\n\n# Design\n\nBody.\n"

    (link,) = read_markdown("docs/design.md", page, spec_config()).links

    assert link.origin == "design"
    assert link.context is LinkContext.PROSE


def test_a_withdrawn_field_withdraws_the_requirement_and_keeps_its_statement() -> None:
    """A `withdrawn:` field marks a requirement withdrawn with its reason, and its statement stays as it was.

    Design: [[design/reading#fields]]
    """
    page = "# Links\n\n### Link syntax {#REQ-LNK-001}\nwithdrawn: replaced by a principle\n\nA link is `[[target]]`.\n"
    parsed = read_markdown("docs/spec/links.md", page, spec_config())

    (requirement,) = [node for node in parsed.nodes if node.id == "REQ-LNK-001"]
    assert requirement.is_withdrawn
    assert requirement.withdrawn == "replaced by a principle"
    assert requirement.text == "A link is `[[target]]`."
    assert parsed.findings == []
