"""Requirement tests for link syntax, for what a link can point at, and for links that lead nowhere.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants above the tests
that use them.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}

The boundary passes.
"""


# Link syntax.


TWO_LINKS_IN_ONE_SENTENCE = """\
# Notes

The rules are [[REQ-ACC-001]] and [[REQ-ACC-002]].
"""


def test_double_brackets_around_a_target_make_a_link(tmp_path: Path) -> None:
    """A target in double square brackets is a link to what it names, and one line can hold more than one link.

    Tests [[REQ-LNK-001]].
    """
    # Setup: a repository with two requirements, and a notes page with one sentence that names both of them in double
    # square brackets.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/notes.md": TWO_LINKS_IN_ONE_SENTENCE}
    )

    # Step: run `cairn show REQ-ACC-001`.
    first = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the notes page is listed as referring to it, at the line of the sentence.
    assert "Referenced from:\n  notes#notes  at docs/notes.md:3\n" in first.output

    # Step: run `cairn show REQ-ACC-002`.
    second = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: the notes page is listed as referring to the second requirement too.
    assert "Referenced from:\n  notes#notes  at docs/notes.md:3\n" in second.output


IN_A_DOCSTRING_AND_IN_A_COMMENT = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value


# Rounds a reading, as [[REQ-ACC-002]] says.
def rounded(value):
    return value
'''


def test_the_same_syntax_makes_a_link_in_a_docstring_and_in_a_comment(tmp_path: Path) -> None:
    """The same double brackets make a link in a Python docstring and in a Python comment.

    Tests [[REQ-LNK-001]].
    """
    # Setup: a repository with two requirements, and a Python file where one function names the first requirement in
    # its docstring and another has a comment above it that names the second.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": IN_A_DOCSTRING_AND_IN_A_COMMENT},
    )

    # Step: run `cairn show REQ-ACC-001`.
    first = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the function with the docstring is linked to it, at the docstring's line.
    assert "  implemented by src/accuracy.py::within_tolerance  (written at src/accuracy.py:2)\n" in first.output

    # Step: run `cairn show REQ-ACC-002`.
    second = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: the function under the comment is linked to it, at the comment's line.
    assert "  implemented by src/accuracy.py::rounded  (written at src/accuracy.py:6)\n" in second.output


A_RELATION_RIGHT_AFTER_A_LINK_AND_ONE_AFTER_A_SPACE = """\
# Notes

Right after the link: [[REQ-ACC-001]]{explains}.

After a space: [[REQ-ACC-002]] {explains}.
"""


def test_a_relation_in_braces_belongs_to_a_link_only_directly_after_it(tmp_path: Path) -> None:
    """A relation in braces belongs to a link only when it follows the link directly; after a space it is plain text.

    Tests [[REQ-LNK-001]].
    """
    # Setup: a repository with two requirements, and a notes page that names the first with the relation `explains` in
    # braces right after the link, and the second with the same braces after a space.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/notes.md": A_RELATION_RIGHT_AFTER_A_LINK_AND_ONE_AFTER_A_SPACE,
        },
    )

    # Step: run `cairn show REQ-ACC-001`.
    directly_after = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the notes page explains it: the link took the relation in the braces.
    assert "  explained by notes#notes  (written at docs/notes.md:3)\n" in directly_after.output

    # Step: run `cairn show REQ-ACC-002`.
    after_a_space = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: the notes page only refers to it: the braces after the space gave the link no relation.
    assert "Referenced from:\n  notes#notes  at docs/notes.md:5\n" in after_a_space.output
    assert "Links:" not in after_a_space.output


LINK_SYNTAX_SHOWN_AS_AN_EXAMPLE = """\
# Guide

Write a link like `[[REQ-NOT-THERE]]`, or show one in a block:

```markdown
See [[REQ-ALSO-NOT-THERE]].
```
"""


def test_link_syntax_inside_markdown_code_is_not_a_link(tmp_path: Path) -> None:
    """Link syntax inside a Markdown code span or code block is an example, not a link, so its target is not checked.

    Tests [[REQ-LNK-011]].
    """
    # Setup: a repository with a guide page that shows link syntax twice, once between backticks and once in a fenced
    # code block. Neither names anything that exists.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/guide.md": LINK_SYNTAX_SHOWN_AS_AN_EXAMPLE},
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn counts no links at all on the page, and reports no errors.
    assert "0 tracked links, 0 references; 0 errors, 0 warnings" in result.output
    assert result.exit_code == 0


# What a link can point at.


DESIGN = """\
# Design

## Tolerances {#tolerances}

Two tolerances are computed. They are rounded as [[#rounding]] says.

## Rounding {#rounding}

Readings are rounded.
"""

ONE_FUNCTION = """\
def within_tolerance(value):
    return value
"""

ONE_LINK_TO_EACH_KIND_OF_TARGET = """\
# Notes

- the rule: [[REQ-ACC-001]]
- the module: [[src/accuracy.py]]
- the function: [[src/accuracy.py::within_tolerance]]
- the design page: [[design]]
- the design section: [[design#tolerances]]
"""


def test_a_link_can_name_a_requirement_a_module_a_symbol_a_page_or_a_section(tmp_path: Path) -> None:
    """A link can name a requirement by its ID, a module by its path, a symbol, a doc page, or a section of a page.

    Tests [[REQ-LNK-002]].
    """
    # Setup: a repository with a requirement, a Python module with one function, a design page with a section, and a
    # notes page with a list of five links, one to each of them, on lines 3 to 7.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/design.md": DESIGN,
            "docs/notes.md": ONE_LINK_TO_EACH_KIND_OF_TARGET,
            "src/accuracy.py": ONE_FUNCTION,
        },
    )

    # Step: run `cairn check`.
    checked = cairn(tmp_path, "check")

    # Expected: no link is reported as leading nowhere.
    assert "0 errors, 0 warnings" in checked.output

    # Step: run `cairn show REQ-ACC-001`.
    requirement = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: a requirement, which the notes page refers to on line 3.
    assert "REQ-ACC-001  (requirement in source spec)\n" in requirement.output
    assert "  notes#notes  at docs/notes.md:3\n" in requirement.output

    # Step: run `cairn show src/accuracy.py`.
    module = cairn(tmp_path, "show", "src/accuracy.py")

    # Expected: a module, which the notes page refers to on line 4.
    assert "src/accuracy.py  (module)\n" in module.output
    assert "  notes#notes  at docs/notes.md:4\n" in module.output

    # Step: run `cairn show src/accuracy.py::within_tolerance`.
    symbol = cairn(tmp_path, "show", "src/accuracy.py::within_tolerance")

    # Expected: a symbol, which the notes page refers to on line 5.
    assert "src/accuracy.py::within_tolerance  (symbol)\n" in symbol.output
    assert "  notes#notes  at docs/notes.md:5\n" in symbol.output

    # Step: run `cairn show design`.
    page = cairn(tmp_path, "show", "design")

    # Expected: a page, which the notes page refers to on line 6.
    assert "design  (page)\n" in page.output
    assert "  notes#notes  at docs/notes.md:6\n" in page.output

    # Step: run `cairn show design#tolerances`.
    section = cairn(tmp_path, "show", "design#tolerances")

    # Expected: a section, which the notes page refers to on line 7.
    assert "design#tolerances  (section)\n" in section.output
    assert "  notes#notes  at docs/notes.md:7\n" in section.output


def test_an_anchor_alone_names_a_section_of_the_page_the_link_is_on(tmp_path: Path) -> None:
    """A link that is an anchor alone, such as `#rounding`, names the section with that anchor on its own page.

    Tests [[REQ-LNK-002]].
    """
    # Setup: a repository with a design page whose first section links the anchor of its second section, `#rounding`,
    # without naming the page.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN})

    # Step: run `cairn show design#rounding`.
    result = cairn(tmp_path, "show", "design#rounding")

    # Expected: the first section of the same page is listed as referring to it.
    assert "Referenced from:\n  design#tolerances  at docs/design.md:5\n" in result.output


A_CLASS_A_METHOD_AND_A_FUNCTION_INSIDE_IT = """\
class Worksheet:
    def total(self):
        def rounded(value):
            return value

        return 1


def within_tolerance(value):
    return value
"""


def test_a_code_nodes_id_is_its_files_path_and_its_qualified_name(tmp_path: Path) -> None:
    """A code node's ID is its file's path, `::`, and its name with the class or function around it in front.

    Tests [[REQ-LNK-003]].
    """
    # Setup: a repository with a Python file that has a function, and a class with a method that has a function inside.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "src/accuracy.py": A_CLASS_A_METHOD_AND_A_FUNCTION_INSIDE_IT,
        },
    )

    # Step: run `cairn show src/accuracy.py::within_tolerance`.
    function = cairn(tmp_path, "show", "src/accuracy.py::within_tolerance")

    # Expected: the function, at the line it is defined on.
    assert "src/accuracy.py::within_tolerance  (symbol)\n  at src/accuracy.py:9\n" in function.output

    # Step: run `cairn show src/accuracy.py::Worksheet.total`.
    method = cairn(tmp_path, "show", "src/accuracy.py::Worksheet.total")

    # Expected: the method, named with its class in front.
    assert "src/accuracy.py::Worksheet.total  (symbol)\n  at src/accuracy.py:2\n" in method.output

    # Step: run `cairn show src/accuracy.py::Worksheet.total.rounded`.
    inner = cairn(tmp_path, "show", "src/accuracy.py::Worksheet.total.rounded")

    # Expected: the function inside the method, named with the class and the method in front.
    assert "src/accuracy.py::Worksheet.total.rounded  (symbol)\n  at src/accuracy.py:3\n" in inner.output


# Links that lead nowhere.


A_LINK_TO_A_REQUIREMENT_THAT_IS_NOT_THERE = """\
# Notes

See [[REQ-ACC-003]].
"""


def test_a_link_whose_target_does_not_exist_is_reported_with_its_file_and_line(tmp_path: Path) -> None:
    """`cairn check` reports a link whose target does not exist, with the file and line it is written on.

    Tests [[REQ-LNK-004]].
    """
    # Setup: a repository with two requirements, and a notes page that links a third, `REQ-ACC-003`, on its line 3.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/notes.md": A_LINK_TO_A_REQUIREMENT_THAT_IS_NOT_THERE,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error names the notes page, line 3 and the target; cairn counts one error and exits with code 1.
    assert "docs/notes.md:3: error: link target 'REQ-ACC-003' does not exist" in result.output
    assert "1 errors" in result.output
    assert result.exit_code == 1


LINKS_TO_NOTHING_IN_A_DOCSTRING_AND_IN_A_COMMENT = '''\
def within_tolerance(value):
    """Check one point against [[REQ-ACC-003]]."""
    return value


# Rounds a reading, as [[REQ-ACC-004]] says.
def rounded(value):
    return value
'''


def test_a_link_that_leads_nowhere_is_reported_in_code_too(tmp_path: Path) -> None:
    """A link in a docstring or a comment whose target does not exist is reported like one in Markdown.

    Tests [[REQ-LNK-004]].
    """
    # Setup: a repository with a Python file that links a requirement that does not exist in a docstring, on line 2,
    # and another in a comment, on line 6.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "src/accuracy.py": LINKS_TO_NOTHING_IN_A_DOCSTRING_AND_IN_A_COMMENT,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: one error for each, at the Python file and the line of the link; the exit code is 1.
    assert "src/accuracy.py:2: error: link target 'REQ-ACC-003' does not exist" in result.output
    assert "src/accuracy.py:6: error: link target 'REQ-ACC-004' does not exist" in result.output
    assert result.exit_code == 1


A_README_WITH_A_LINK_TO_NOTHING = """\
# Readme

Start with [[REQ-ACC-003]].
"""


def test_a_link_in_a_markdown_file_outside_the_docs_root_is_checked_too(tmp_path: Path) -> None:
    """A link in a Markdown file outside the docs root, such as `README.md`, is checked like any other.

    Tests [[REQ-LNK-004]].
    """
    # Setup: a repository whose `README.md`, at its top and so outside `docs`, links a requirement that does not exist.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "README.md": A_README_WITH_A_LINK_TO_NOTHING}
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: an error at `README.md`, line 3; the exit code is 1.
    assert "README.md:3: error: link target 'REQ-ACC-003' does not exist" in result.output
    assert result.exit_code == 1


FOUR_MISSPELLED_LINKS = """\
# Notes

- the rule: [[REQ-ACC-011]]
- the function: [[src/accuracy.py::within_tolerence]]
- the design page: [[desing]]
- the design section: [[design#tolerance]]
"""


def test_a_broken_link_is_reported_with_the_closest_existing_targets(tmp_path: Path) -> None:
    """A link that leads nowhere is reported with the existing targets closest to it, of the kind it was written as.

    Tests [[REQ-LNK-004]].
    """
    # Setup: a repository with the requirements `REQ-ACC-001` and `REQ-ACC-002`, a function and a design page with
    # sections, and a notes page with four links that are each misspelled: `REQ-ACC-011` for the first requirement,
    # then the function, the page and one of its sections.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "docs/design.md": DESIGN,
            "docs/notes.md": FOUR_MISSPELLED_LINKS,
            "src/accuracy.py": ONE_FUNCTION,
        },
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: each error ends with a suggestion, the closest first: the requirement IDs for the requirement, the
    # function for the function, the page for the page, and the section for the section.
    assert "link target 'REQ-ACC-011' does not exist; did you mean 'REQ-ACC-001', 'REQ-ACC-002'?" in result.output
    assert (
        "link target 'src/accuracy.py::within_tolerence' does not exist; "
        "did you mean 'src/accuracy.py::within_tolerance'"
    ) in result.output
    assert "link target 'desing' does not exist; did you mean 'design'?" in result.output
    assert "link target 'design#tolerance' does not exist; did you mean 'design#tolerances'" in result.output
