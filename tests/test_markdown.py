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
    """Tests [[REQ-FMT-001]]."""
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    requirement = next(node for node in parsed.nodes if node.id == "REQ-LNK-001")
    assert requirement.kind is NodeKind.REQUIREMENT
    assert requirement.title == "Link syntax"
    assert requirement.source_id == "spec"


def test_field_lines_are_read_up_to_the_first_blank_line() -> None:
    """Tests [[REQ-FMT-002]]."""
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    requirement = next(node for node in parsed.nodes if node.id == "REQ-LNK-001")
    assert [(field.key, field.value) for field in requirement.fields] == [
        ("refines", "[[REQ-USE-001]]"),
        ("tags", "syntax"),
    ]


def test_the_statement_runs_from_the_fields_to_the_first_note() -> None:
    """Lists are part of the statement; the note is not. Tests [[REQ-FMT-003]] and [[REQ-FMT-004]]."""
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    requirement = next(node for node in parsed.nodes if node.id == "REQ-LNK-001")
    assert requirement.text == "A link is `[[target]]`.\n\n- It works everywhere."
    assert requirement.notes == "Note: See the decisions."


def test_a_heading_without_an_id_in_a_source_only_groups_requirements() -> None:
    """Tests [[REQ-FMT-005]]."""
    parsed = read_markdown("docs/spec/links.md", REQUIREMENTS_PAGE, spec_config())

    assert [node.id for node in parsed.nodes] == ["spec/links", "REQ-LNK-001", "REQ-LNK-002"]


def test_a_nested_requirement_is_not_part_of_its_parent() -> None:
    """Tests [[REQ-FMT-006]]."""
    page = "### Parent {#REQ-A-001}\n\nParent statement.\n\n#### Child {#REQ-A-002}\n\nChild statement.\n"

    parsed = read_markdown("docs/spec/a.md", page, spec_config())

    parent = next(node for node in parsed.nodes if node.id == "REQ-A-001")
    assert parent.text == "Parent statement."


def test_headings_outside_sources_are_doc_sections_with_mkdocs_anchors() -> None:
    """Explicit IDs are used as anchors; other headings get the slug MkDocs would generate. Tests [[REQ-FMT-007]]."""
    page = "# Decisions\n\n## 1. The problem {#problem}\n\nWhy.\n\n## Why `trace` was *rejected*\n\nBecause.\n"

    parsed = read_markdown("docs/decisions.md", page, spec_config())

    assert [node.id for node in parsed.nodes] == [
        "decisions",
        "decisions#decisions",
        "decisions#problem",
        "decisions#why-trace-was-rejected",
    ]
    assert all(node.kind in (NodeKind.PAGE, NodeKind.SECTION) for node in parsed.nodes)


def test_repeated_headings_get_numbered_slugs_like_mkdocs() -> None:
    """Tests [[REQ-FMT-007]]."""
    assert slugify("Ünïcode & Things!") == "unicode-things"
    parsed = read_markdown("docs/page.md", "## Notes\n\n## Notes\n", spec_config())

    assert "page#notes_1" in [node.id for node in parsed.nodes]


def test_doc_sections_take_explains_fields_and_warn_about_unknown_ones() -> None:
    """Tests [[REQ-FMT-008]]."""
    page = "## Tolerances {#tolerances}\nexplains: [[REQ-ACC-001]]\nowner: someone\n\nBody.\n"

    parsed = read_markdown("docs/design.md", page, spec_config())

    explains_link = parsed.links[0]
    assert explains_link.context is LinkContext.EXPLAINS_FIELD
    assert explains_link.origin == "design#tolerances"
    assert [str(finding) for finding in parsed.findings] == [
        "docs/design.md:3: warning: field 'owner' has no effect on a section; known fields are: explains, tags"
    ]


def test_a_requirement_id_that_does_not_match_its_source_is_an_error() -> None:
    """Tests [[REQ-SRC-004]]."""
    parsed = read_markdown("docs/spec/a.md", "### Odd {#SRS-1}\n\nText.\n", spec_config())

    assert "does not match its pattern" in str(parsed.findings[0])
    assert [node.id for node in parsed.nodes] == ["spec/a"]


def test_links_in_code_blocks_are_ignored() -> None:
    """Tests [[REQ-LNK-011]]."""
    page = "# Page\n\n```markdown\nSee [[REQ-A-001]].\n```\n\nSee [[REQ-A-002]].\n"

    parsed = read_markdown("docs/page.md", page, spec_config())

    assert [link.target for link in parsed.links] == ["REQ-A-002"]


def test_a_refines_or_explains_field_without_a_link_is_a_warning() -> None:
    """Tests [[REQ-FMT-002]] and [[REQ-FMT-008]]."""
    spec_page = "### Boundary {#REQ-ACC-002}\nrefines: REQ-ACC-001\n\nThe boundary passes.\n"
    design_page = "## Tolerances {#tolerances}\nexplains: the tolerance rule\n\nBody.\n"

    spec_findings = read_markdown("docs/spec/accuracy.md", spec_page, spec_config()).findings
    design_findings = read_markdown("docs/design.md", design_page, spec_config()).findings

    assert [str(finding) for finding in spec_findings + design_findings] == [
        "docs/spec/accuracy.md:2: warning: field 'refines' has no [[link]] in it",
        "docs/design.md:2: warning: field 'explains' has no [[link]] in it",
    ]


def test_a_link_before_the_first_heading_belongs_to_the_page() -> None:
    """Tests [[REQ-FMT-007]]."""
    page = "Intro: see [[REQ-ACC-001]].\n\n# Design\n\nBody.\n"

    (link,) = read_markdown("docs/design.md", page, spec_config()).links

    assert link.origin == "design"
    assert link.context is LinkContext.PROSE
