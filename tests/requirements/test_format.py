"""Requirement tests for the format of requirements and doc sections.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The pages written into the scratch repositories are the constants above the tests
that use them.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository, set_git_identity, write_files

# What a requirement is.


SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""


def test_a_heading_with_an_id_in_a_source_file_is_a_requirement_titled_by_its_text(tmp_path: Path) -> None:
    """A heading in a source file that ends with `{#ID}` is a requirement with that ID, titled by the text before it.

    Tests [[REQ-FMT-001]].
    """
    # Setup: a repository whose spec page has the heading `### Tolerance rule {#REQ-ACC-001}` on its third line.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is shown as a requirement, at the heading's line, with the title `Tolerance rule`.
    assert "REQ-ACC-001  (requirement in source spec)\n" in result.output
    assert "  at docs/spec/accuracy.md:3\n" in result.output
    assert "  title: Tolerance rule\n" in result.output


HEADINGS_OF_TWO_LEVELS = """\
# Accuracy

## Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

##### Boundary rule {#REQ-ACC-002}

The boundary passes.
"""


def test_a_requirement_can_be_a_heading_of_any_level(tmp_path: Path) -> None:
    """A heading of any level can be a requirement: one with two `#` and one with five are both requirements.

    Tests [[REQ-FMT-001]].
    """
    # Setup: a repository whose spec page has one heading with an ID at level 2 and one at level 5.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": HEADINGS_OF_TWO_LEVELS})

    # Step: run `cairn show REQ-ACC-001`, the level 2 heading.
    level_two = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is shown as a requirement.
    assert "REQ-ACC-001  (requirement in source spec)\n" in level_two.output

    # Step: run `cairn show REQ-ACC-002`, the level 5 heading.
    level_five = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: it is shown as a requirement too.
    assert "REQ-ACC-002  (requirement in source spec)\n" in level_five.output


# Field lines.


WITH_FIELDS = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]
revision: 3
tags: accuracy, boundary

The boundary passes.
"""


def test_key_value_lines_directly_under_a_requirements_heading_are_its_fields(tmp_path: Path) -> None:
    """The `key: value` lines directly under a requirement's heading are its fields, shown apart from its statement.

    Tests [[REQ-FMT-002]].
    """
    # Setup: a repository with a requirement that has three `key: value` lines directly under its heading, then an
    # empty line, then its statement.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": WITH_FIELDS})

    # Step: run `cairn show REQ-ACC-002`.
    result = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: the three lines are listed under the title as fields, and the statement follows after an empty line.
    assert (
        "  title: Boundary rule\n"
        "  refines: [[REQ-ACC-001]]\n"
        "  revision: 3\n"
        "  tags: accuracy, boundary\n"
        "\n"
        "  The boundary passes.\n"
    ) in result.output


A_KEY_VALUE_LINE_AFTER_THE_BLANK_LINE = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
tags: accuracy

limit: 5 percent of the reading
"""


def test_fields_end_at_the_first_blank_line(tmp_path: Path) -> None:
    """Fields end at the first blank line: a `key: value` line after it belongs to the statement.

    Tests [[REQ-FMT-002]] and [[REQ-FMT-003]].
    """
    # Setup: a repository with a requirement that has one field, an empty line, and then a statement that is itself
    # written as `limit: 5 percent of the reading`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": A_KEY_VALUE_LINE_AFTER_THE_BLANK_LINE})

    # Step: run `cairn show REQ-ACC-001`.
    shown = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: `tags` is the only field, and the `limit` line is the statement.
    assert "  title: Tolerance rule\n  tags: accuracy\n\n  limit: 5 percent of the reading\n" in shown.output

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: no warning about a field called `limit`, since it is not a field.
    assert "0 errors, 0 warnings" in checked.output


THE_KEYS_CAIRN_KNOWS = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}
refines: [[REQ-ACC-001]]
revision: 3
tags: accuracy, boundary

The boundary passes.

### Old rule {#REQ-ACC-003}
withdrawn: merged into the boundary rule

Round every reading down.
"""


def test_the_keys_cairn_knows_on_a_requirement_give_no_warning(tmp_path: Path) -> None:
    """The keys `refines`, `revision`, `tags` and `withdrawn` are known on a requirement: none of them is warned about.

    Tests [[REQ-FMT-002]].
    """
    # Setup: a repository with a requirement that has `refines`, `revision` and `tags` fields, and another that has a
    # `withdrawn` field.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": THE_KEYS_CAIRN_KNOWS})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: no errors and no warnings.
    assert "0 errors, 0 warnings" in result.output
    assert result.exit_code == 0


A_KEY_CAIRN_DOES_NOT_KNOW = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
owner: the accuracy team

Apply the larger tolerance.
"""


def test_an_unknown_key_on_a_requirement_is_kept_shown_and_warned_about(tmp_path: Path) -> None:
    """A field with an unknown key is kept and shown with its requirement, and `cairn check` warns it has no effect.

    Tests [[REQ-FMT-002]].
    """
    # Setup: a repository with a requirement that has the field `owner: the accuracy team`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": A_KEY_CAIRN_DOES_NOT_KNOW})

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: a warning at the field's line says `owner` has no effect on a requirement; it is not an error, so the
    # exit code is 0.
    assert "docs/spec/accuracy.md:4: warning: field 'owner' has no effect on a requirement" in checked.output
    assert checked.exit_code == 0

    # Step: run `cairn show REQ-ACC-001`.
    shown = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the field is listed with the requirement all the same.
    assert "  owner: the accuracy team\n" in shown.output


# Withdrawing a requirement.


ONE_WITHDRAWN = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}
withdrawn: merged into the boundary rule

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}

The boundary passes.
"""


def test_a_withdrawn_field_withdraws_a_requirement_and_keeps_what_it_said(tmp_path: Path) -> None:
    """A `withdrawn:` field withdraws a requirement, which is still shown with its ID, title, reason and statement.

    Tests [[REQ-FMT-013]].
    """
    # Setup: a repository with a requirement that has the field `withdrawn: merged into the boundary rule`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_WITHDRAWN})

    # Step: run `cairn status`.
    status = cairn(tmp_path, "status")

    # Expected: the requirement is listed as withdrawn.
    assert "    withdrawn        REQ-ACC-001 withdrawn\n" in status.output

    # Step: run `cairn show REQ-ACC-001`.
    shown = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is still shown under its ID, with its title, the reason it was withdrawn, and its statement.
    assert (
        "REQ-ACC-001  (requirement in source spec)\n"
        "  at docs/spec/accuracy.md:3\n"
        "  title: Tolerance rule\n"
        "  withdrawn: merged into the boundary rule\n"
        "\n"
        "  Apply the larger tolerance.\n"
    ) in shown.output


A_PAGE_THAT_MENTIONS_IT = """\
# First change

[[REQ-ACC-001]] was withdrawn, and [[REQ-ACC-002]] took over.
"""


def test_a_link_to_a_withdrawn_requirement_still_resolves(tmp_path: Path) -> None:
    """A page that mentions a withdrawn requirement still links to it: the link resolves, with no error or warning.

    Tests [[REQ-FMT-013]].
    """
    # Setup: a repository with a withdrawn requirement, and a change page whose text links to it.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_WITHDRAWN,
            "docs/changes/first.md": A_PAGE_THAT_MENTIONS_IT,
        },
    )

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: no errors and no warnings.
    assert "0 errors, 0 warnings" in checked.output

    # Step: run `cairn show REQ-ACC-001`.
    shown = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the change page is listed as referring to the requirement.
    assert "Referenced from:\n  changes/first#first-change  at docs/changes/first.md:3\n" in shown.output


THE_SAME_ID_ON_A_NEW_REQUIREMENT = """\
# More

### Rounding rule {#REQ-ACC-001}

Round every reading up.
"""


def test_the_id_of_a_withdrawn_requirement_cannot_be_given_to_a_new_one(tmp_path: Path) -> None:
    """A withdrawn requirement keeps its heading, so giving its ID to a new one is an error like any ID used twice.

    Tests [[REQ-FMT-013]].
    """
    # Setup: a repository with the withdrawn requirement `REQ-ACC-001`, and a second spec page that gives the same ID to
    # a new requirement.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": ONE_WITHDRAWN,
            "docs/spec/more.md": THE_SAME_ID_ON_A_NEW_REQUIREMENT,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at the new heading says the ID is already used, and where; the exit code is 1.
    assert "docs/spec/more.md:3: error: ID 'REQ-ACC-001' is already used at docs/spec/accuracy.md:3" in result.output
    assert result.exit_code == 1


# The statement.


A_LIST_A_TABLE_AND_A_CODE_BLOCK = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger of two tolerances:

- the absolute tolerance;
- the relative tolerance.

| Range | Tolerance |
|---|---|
| low | 0.5 |

```text
limit = max(absolute, relative)
```

The result is rounded.
"""


def test_lists_tables_and_code_blocks_are_part_of_the_statement(tmp_path: Path) -> None:
    """A list, a table and a code block under a requirement are part of its statement, down to the paragraph after them.

    Tests [[REQ-FMT-003]].
    """
    # Setup: a repository with a requirement whose statement is a sentence, a list, a table, a code block and a last
    # sentence.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": A_LIST_A_TABLE_AND_A_CODE_BLOCK})

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the whole statement is shown: the list, the table, the code block and the last sentence.
    assert "  - the absolute tolerance;\n  - the relative tolerance.\n" in result.output
    assert "  | Range | Tolerance |\n  |---|---|\n  | low | 0.5 |\n" in result.output
    assert "  ```text\n  limit = max(absolute, relative)\n  ```\n" in result.output
    assert "  The result is rounded.\n" in result.output


A_HEADING_INSIDE_A_CODE_BLOCK = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Write a rule like this one:

```markdown
### Another rule {#REQ-ACC-002}
```

Then give it a statement.
"""


def test_a_heading_inside_a_code_block_does_not_end_the_statement(tmp_path: Path) -> None:
    """A line in a code block that looks like a requirement's heading is not one: the statement runs on past it.

    Tests [[REQ-FMT-003]].
    """
    # Setup: a repository with a requirement whose statement has a code block, in which a line is written like the
    # heading of a requirement `REQ-ACC-002`, and a sentence after the code block.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": A_HEADING_INSIDE_A_CODE_BLOCK})

    # Step: run `cairn show REQ-ACC-001`.
    shown = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the statement holds the line from the code block and the sentence after it.
    assert "  ### Another rule {#REQ-ACC-002}\n" in shown.output
    assert "  Then give it a statement.\n" in shown.output

    # Step: run `cairn show REQ-ACC-002`.
    not_there = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: cairn knows no such requirement, and exits with code 1.
    assert "cairn: no node with ID 'REQ-ACC-002'" in not_there.error
    assert not_there.exit_code == 1


A_HEADING_WITHOUT_AN_ID_AFTER_IT = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

## Flow

The rules below are about flow.

### Flow rule {#REQ-ACC-002}

Check the flow.
"""


def test_the_statement_stops_at_the_next_heading(tmp_path: Path) -> None:
    """A requirement's statement stops at the next heading, whatever its level and whether or not it has an ID.

    Tests [[REQ-FMT-003]].
    """
    # Setup: a repository with a requirement that is followed by a higher heading without an ID, a sentence under it,
    # and another requirement.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": A_HEADING_WITHOUT_AN_ID_AFTER_IT})

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: its own sentence is shown, and nothing from under the headings that follow.
    assert "  Apply the larger tolerance.\n" in result.output
    assert "The rules below are about flow." not in result.output
    assert "Check the flow." not in result.output


# Notes.


WITH_NOTES = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger of two tolerances:

- the absolute tolerance;
- the relative tolerance.

Note: The tolerances are from the worksheet.

They were agreed in March.
"""


def test_notes_are_shown_with_the_requirement(tmp_path: Path) -> None:
    """A requirement's notes, from its `Note:` paragraph to the next heading, are shown with the requirement.

    Tests [[REQ-FMT-004]].
    """
    # Setup: a repository with a requirement that has a statement, then a paragraph that starts with `Note:`, then one
    # more paragraph.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": WITH_NOTES})

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: both paragraphs of the notes are shown, after the statement.
    assert "  Note: The tolerances are from the worksheet.\n\n  They were agreed in March.\n" in result.output


CODE = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''


def test_notes_are_not_part_of_the_statement(tmp_path: Path) -> None:
    """Notes are not part of the statement: an edited note leaves a reviewed link quiet, an edited statement does not.

    Tests [[REQ-FMT-004]] and [[REQ-FMT-003]].
    """
    # Setup: a repository with a requirement that has a statement and notes, and a function that implements it. Git
    # knows who the reviewer is.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": WITH_NOTES, "src/accuracy.py": CODE})
    set_git_identity(tmp_path)

    # Step: run `cairn accept --cause REQ-ACC-001`, which reviews the link between the two.
    accepted = cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")

    # Expected: one link is accepted.
    assert "Accepted 1 link." in accepted.output

    # Step: in the last paragraph of the notes, change `March` to `April`. Then run `cairn status`.
    write_files(tmp_path, {"docs/spec/accuracy.md": WITH_NOTES.replace("March", "April")})
    after_the_note = cairn(tmp_path, "status")

    # Expected: nothing waits, because the notes are not part of what was reviewed.
    assert after_the_note.output == "Every tracked link is reviewed and nothing has changed since.\n"

    # Step: in the statement's list, change `the relative tolerance.` to `the tolerance in percent.`. Then run
    # `cairn status`.
    write_files(
        tmp_path, {"docs/spec/accuracy.md": WITH_NOTES.replace("the relative tolerance.", "the tolerance in percent.")}
    )
    after_the_statement = cairn(tmp_path, "status")

    # Expected: the link is suspect, because the statement changed.
    assert (
        "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-001\n" in after_the_statement.output
    )


# Headings without IDs, and nested requirements.


A_HEADING_THAT_GROUPS = """\
# Accuracy

## Checking

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""

NOTES_THAT_LINK_THE_GROUP = """\
# Notes

See [[spec/accuracy#checking]].
"""


def test_a_heading_without_an_id_in_a_source_file_only_groups_requirements(tmp_path: Path) -> None:
    """A heading without an ID in a source file is not a node: it cannot be linked, and the requirements under it can.

    Tests [[REQ-FMT-005]].
    """
    # Setup: a repository whose spec page has the heading `## Checking`, without an ID, above a requirement, and a notes
    # page that links to where that heading's anchor would be, `spec/accuracy#checking`.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": A_HEADING_THAT_GROUPS,
            "docs/notes.md": NOTES_THAT_LINK_THE_GROUP,
        },
    )

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: the link is reported as leading nowhere, and the exit code is 1.
    assert "docs/notes.md:3: error: link target 'spec/accuracy#checking' does not exist" in checked.output
    assert checked.exit_code == 1

    # Step: run `cairn show REQ-ACC-001`.
    shown = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the requirement under the heading is shown as usual.
    assert "REQ-ACC-001  (requirement in source spec)\n" in shown.output


ONE_REQUIREMENT_UNDER_ANOTHER = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

#### Tolerance at the boundary {#REQ-ACC-002}

At the boundary, the reading passes.
"""


def test_a_nested_requirement_is_a_requirement_of_its_own_outside_its_parents_statement(tmp_path: Path) -> None:
    """A requirement nested under another is a requirement of its own, and the parent's statement stops where it starts.

    Tests [[REQ-FMT-006]].
    """
    # Setup: a repository with a requirement at level 3 and, under it, another at level 4.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_REQUIREMENT_UNDER_ANOTHER})

    # Step: run `cairn show REQ-ACC-001`, the parent.
    parent = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: its own statement is shown, without the nested requirement's.
    assert "  Apply the larger tolerance.\n" in parent.output
    assert "At the boundary, the reading passes." not in parent.output

    # Step: run `cairn show REQ-ACC-002`, the nested one.
    nested = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: it is shown as a requirement, with its own title and statement.
    assert "REQ-ACC-002  (requirement in source spec)\n" in nested.output
    assert "  title: Tolerance at the boundary\n\n  At the boundary, the reading passes.\n" in nested.output


def test_nesting_one_requirement_under_another_does_not_link_them(tmp_path: Path) -> None:
    """Nesting a requirement under another makes no link between the two.

    Tests [[REQ-FMT-006]].
    """
    # Setup: a repository with a requirement at level 3 and, under it, another at level 4, and no link written anywhere.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": ONE_REQUIREMENT_UNDER_ANOTHER})

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: cairn counts no tracked links.
    assert "0 tracked links" in checked.output

    # Step: run `cairn show REQ-ACC-001`, the parent.
    parent = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is shown with no links.
    assert "Links:" not in parent.output


# Doc sections.


DESIGN = """\
# Design

## Tolerances {#tolerances}

Two tolerances are computed.

### How they are compared

The larger one wins.

## Checking the Größe, twice

Sizes are checked on entry.

## Checking the Größe, twice

And again on exit.
"""


def test_a_heading_outside_a_source_is_a_doc_section_anchored_by_its_explicit_id(tmp_path: Path) -> None:
    """A heading in a page that is in no source is a doc section, and one with an explicit ID is anchored by that ID.

    Tests [[REQ-FMT-007]].
    """
    # Setup: a repository with a design page, in no source, that has the heading `## Tolerances {#tolerances}`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN})

    # Step: run `cairn show design#tolerances`.
    result = cairn(tmp_path, "show", "design#tolerances")

    # Expected: it is shown as a section of the design page, with the heading's text as its title.
    assert "design#tolerances  (section)\n  at docs/design.md:3\n  title: Tolerances\n" in result.output


def test_a_heading_without_an_explicit_id_is_anchored_by_its_slug(tmp_path: Path) -> None:
    """A heading without an ID is anchored by its slug: lower case, no accents or punctuation, words joined by hyphens.

    Tests [[REQ-FMT-007]].
    """
    # Setup: a repository with a design page that has the heading `## Checking the Größe, twice`, without an ID. MkDocs
    # gives that heading the anchor `checking-the-groe-twice`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN})

    # Step: run `cairn show design#checking-the-groe-twice`.
    result = cairn(tmp_path, "show", "design#checking-the-groe-twice")

    # Expected: the section is found under that anchor, with the heading's text as its title.
    assert "design#checking-the-groe-twice  (section)\n" in result.output
    assert "  title: Checking the Größe, twice\n\n  Sizes are checked on entry.\n" in result.output


def test_a_heading_that_repeats_another_on_its_page_gets_a_numbered_slug(tmp_path: Path) -> None:
    """A second heading with the same text on a page is anchored by the same slug with `_1` added.

    Tests [[REQ-FMT-007]].
    """
    # Setup: a repository with a design page that has the heading `## Checking the Größe, twice` two times. MkDocs gives
    # the second the anchor `checking-the-groe-twice_1`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN})

    # Step: run `cairn show design#checking-the-groe-twice_1`.
    result = cairn(tmp_path, "show", "design#checking-the-groe-twice_1")

    # Expected: the second of the two sections is shown.
    assert "design#checking-the-groe-twice_1  (section)\n" in result.output
    assert "  And again on exit.\n" in result.output


def test_a_doc_sections_body_holds_its_subsections_and_stops_at_the_next_heading_of_its_level(tmp_path: Path) -> None:
    """A doc section's body runs to the next heading of its own or a higher level, so it holds its subsections.

    Tests [[REQ-FMT-007]].
    """
    # Setup: a repository with a design page where a level 2 section has a level 3 section under it, and is followed
    # by another level 2 section.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN})

    # Step: run `cairn show design#tolerances`, the first level 2 section.
    result = cairn(tmp_path, "show", "design#tolerances")

    # Expected: its body holds its own text and the level 3 section, heading and all, and nothing of the next level 2
    # section.
    assert (
        "  Two tolerances are computed.\n\n  ### How they are compared\n\n  The larger one wins.\n"
    ) in result.output
    assert "Sizes are checked on entry." not in result.output


A_SECTION_WITH_FIELDS = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-001]], [[src/accuracy.py]]
tags: accuracy

Two tolerances are computed.
"""

MODULE = '''\
"""Accuracy checks."""
'''


def test_the_explains_line_under_a_doc_section_lists_what_the_section_explains(tmp_path: Path) -> None:
    """A doc section's `explains:` and `tags:` lines are its fields, and it explains each requirement and file listed.

    Tests [[REQ-FMT-008]].
    """
    # Setup: a repository with a requirement, a Python module, and a design section whose `explains:` line links both
    # and which also has a `tags:` line.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/design.md": A_SECTION_WITH_FIELDS,
            "src/accuracy.py": MODULE,
        },
    )

    # Step: run `cairn show design#tolerances`.
    shown = cairn(tmp_path, "show", "design#tolerances")

    # Expected: the two lines are listed as fields, apart from the section's body, and the section is shown as
    # explaining the requirement and the module.
    assert (
        "  title: Tolerances\n"
        "  explains: [[REQ-ACC-001]], [[src/accuracy.py]]\n"
        "  tags: accuracy\n"
        "\n"
        "  Two tolerances are computed.\n"
    ) in shown.output
    assert "  explains REQ-ACC-001  (written at docs/design.md:4)\n" in shown.output
    assert "  explains src/accuracy.py  (written at docs/design.md:4)\n" in shown.output

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: no errors and no warnings: both keys are known on a doc section.
    assert "0 errors, 0 warnings" in checked.output


A_SECTION_WITH_AN_UNKNOWN_KEY = """\
# Design

## Tolerances {#tolerances}
owner: the accuracy team

Two tolerances are computed.
"""


def test_an_unknown_key_on_a_doc_section_is_kept_shown_and_warned_about(tmp_path: Path) -> None:
    """A field with an unknown key on a doc section is kept and shown, and `cairn check` warns that it has no effect.

    Tests [[REQ-FMT-008]].
    """
    # Setup: a repository with a design section that has the field `owner: the accuracy team`.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": A_SECTION_WITH_AN_UNKNOWN_KEY},
    )

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: a warning at the field's line says `owner` has no effect on a section; the exit code is 0.
    assert "docs/design.md:4: warning: field 'owner' has no effect on a section" in checked.output
    assert checked.exit_code == 0

    # Step: run `cairn show design#tolerances`.
    shown = cairn(tmp_path, "show", "design#tolerances")

    # Expected: the field is listed with the section all the same.
    assert "  owner: the accuracy team\n" in shown.output
