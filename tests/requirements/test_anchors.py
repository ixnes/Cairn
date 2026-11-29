"""Requirement tests for anchors: what a link in code attaches to.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants above the tests
that use them.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository, set_git_identity, write_files

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.

### Boundary rule {#REQ-ACC-002}

The boundary passes.

### Worksheet rule {#REQ-ACC-003}

Readings are kept on a worksheet.

### Total rule {#REQ-ACC-004}

The readings of a worksheet are added.
"""

A_LINK_IN_EVERY_DOCSTRING = '''\
"""Accuracy checks, as [[REQ-ACC-001]] asks."""


def within_tolerance(value):
    """Check one point against [[REQ-ACC-002]]."""
    return value


class Worksheet:
    """One worksheet of readings, as in [[REQ-ACC-003]]."""

    def total(self):
        """Add the readings, as [[REQ-ACC-004]] says."""
        return 1
'''


def test_a_link_in_a_docstring_attaches_to_the_module_or_symbol_it_documents(tmp_path: Path) -> None:
    """A link in the docstring of a module, a function, a class or a method attaches to that module or symbol.

    Tests [[REQ-ANC-001]] and [[REQ-ANC-002]].
    """
    # Setup: a repository with four requirements, and a Python file that links one of them in each docstring: the
    # module's on line 1, a function's on line 5, a class's on line 10 and a method's on line 13.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": A_LINK_IN_EVERY_DOCSTRING}
    )

    # Step: run `cairn show REQ-ACC-001`, which the module's docstring links.
    in_the_module = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is implemented by the module, which is named by the file's path.
    assert "  implemented by src/accuracy.py  (written at src/accuracy.py:1)\n" in in_the_module.output

    # Step: run `cairn show REQ-ACC-002`, which the function's docstring links.
    in_the_function = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: it is implemented by the function.
    assert (
        "  implemented by src/accuracy.py::within_tolerance  (written at src/accuracy.py:5)\n"
    ) in in_the_function.output

    # Step: run `cairn show REQ-ACC-003`, which the class's docstring links.
    in_the_class = cairn(tmp_path, "show", "REQ-ACC-003")

    # Expected: it is implemented by the class.
    assert "  implemented by src/accuracy.py::Worksheet  (written at src/accuracy.py:10)\n" in in_the_class.output

    # Step: run `cairn show REQ-ACC-004`, which the method's docstring links.
    in_the_method = cairn(tmp_path, "show", "REQ-ACC-004")

    # Expected: it is implemented by the method.
    assert (
        "  implemented by src/accuracy.py::Worksheet.total  (written at src/accuracy.py:13)\n" in in_the_method.output
    )

    # Step: run `cairn show src/accuracy.py`, and then `cairn show src/accuracy.py::Worksheet.total`.
    module = cairn(tmp_path, "show", "src/accuracy.py")
    method = cairn(tmp_path, "show", "src/accuracy.py::Worksheet.total")

    # Expected: the file is shown as a module, and the method as a symbol.
    assert "src/accuracy.py  (module)\n" in module.output
    assert "src/accuracy.py::Worksheet.total  (symbol)\n" in method.output


A_COMMENT_BLOCK_ABOVE_A_DECORATED_FUNCTION = """\
import functools


# The larger tolerance wins, as [[REQ-ACC-001]] says.
# This is the second line of the same comment block.
@functools.cache
def within_tolerance(value):
    return value
"""


def test_a_link_in_the_comment_block_above_a_definition_attaches_to_it(tmp_path: Path) -> None:
    """A link in the comment block directly above a definition attaches to it, even with a decorator in between.

    Tests [[REQ-ANC-002]].
    """
    # Setup: a repository with a Python file where a two-line comment block, with a link on line 4, sits directly above
    # the decorator of a function.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "src/accuracy.py": A_COMMENT_BLOCK_ABOVE_A_DECORATED_FUNCTION,
        },
    )

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is implemented by the function under the comment block and the decorator.
    assert "  implemented by src/accuracy.py::within_tolerance  (written at src/accuracy.py:4)\n" in result.output


A_COMMENT_AT_THE_TOP_OF_THE_FILE = """\
# Accuracy checks for the worksheet, as [[REQ-ACC-001]] asks.

import math


def within_tolerance(value):
    return math.fabs(value) < 1
"""


def test_a_link_in_a_comment_before_the_first_statement_attaches_to_the_module(tmp_path: Path) -> None:
    """A link in a comment at the top of a file, before its first statement, attaches to the module.

    Tests [[REQ-ANC-002]].
    """
    # Setup: a repository with a Python file that starts with a comment holding a link, before its first statement.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": A_COMMENT_AT_THE_TOP_OF_THE_FILE},
    )

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is implemented by the module, not by the function further down.
    assert "  implemented by src/accuracy.py  (written at src/accuracy.py:1)\n" in result.output


A_COMMENT_INSIDE_A_FUNCTION_INSIDE_A_METHOD = """\
class Worksheet:
    def total(self):
        def rounded(value):
            # Round half up, as [[REQ-ACC-001]] says.
            return value

        return 1
"""


def test_a_link_in_a_comment_inside_a_function_attaches_to_the_innermost_symbol(tmp_path: Path) -> None:
    """A link in a comment inside a function attaches to the innermost symbol around it, not to those around that.

    Tests [[REQ-ANC-002]].
    """
    # Setup: a repository with a Python file where a comment with a link is inside a function, which is inside a
    # method, which is inside a class.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/accuracy.md": SPEC,
            "src/accuracy.py": A_COMMENT_INSIDE_A_FUNCTION_INSIDE_A_METHOD,
        },
    )

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is implemented by the innermost function, and by nothing else.
    assert (
        "  implemented by src/accuracy.py::Worksheet.total.rounded  (written at src/accuracy.py:4)\n" in result.output
    )
    assert result.output.count("implemented by") == 1


A_COMMENT_AFTER_CODE_ON_A_LINE = """\
def within_tolerance(value):
    limit = 2  # The limit of [[REQ-ACC-001]].
    return value < limit
"""


def test_a_link_in_a_comment_after_code_attaches_to_the_symbol_the_line_is_in(tmp_path: Path) -> None:
    """A link in a comment that follows code on the same line attaches to the symbol that line is in.

    Tests [[REQ-ANC-002]].
    """
    # Setup: a repository with a Python file where a line inside a function ends with a comment that holds a link.
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/accuracy.py": A_COMMENT_AFTER_CODE_ON_A_LINE},
    )

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is implemented by the function the line is in.
    assert "  implemented by src/accuracy.py::within_tolerance  (written at src/accuracy.py:2)\n" in result.output


# Which anchors govern a line.


# The usual `cairn.toml`, with one rule added: a change to code that implements a requirement makes the link suspect.
# By default such a change only warns.
CODE_CHANGES_MAKE_LINKS_SUSPECT = """\
docs_root = "docs"

[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'

[[rule]]
relation = "implements"
watches = "downstream"
level = "suspect"
"""


def test_a_changed_line_makes_the_links_of_every_anchor_around_it_suspect(tmp_path: Path) -> None:
    """A changed line makes the links of every anchor around it suspect: its method's, its class's and its module's.

    Tests [[REQ-ANC-004]].
    """
    # Setup: a repository whose `cairn.toml` makes a link suspect when the code that implements a requirement changes.
    # Its Python file links a different requirement from the module's docstring, from a function, from a class and
    # from a method of that class. Git knows who the reviewer is.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CODE_CHANGES_MAKE_LINKS_SUSPECT,
            "docs/spec/accuracy.md": SPEC,
            "src/accuracy.py": A_LINK_IN_EVERY_DOCSTRING,
        },
    )
    set_git_identity(tmp_path)

    # Step: review the four links, with `cairn accept --cause` for each of the four requirements.
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-002")
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-003")
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-004")
    reviewed = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert reviewed.output == "Every tracked link is reviewed and nothing has changed since.\n"

    # Step: in the method `total`, change the line `return 1` to `return 2`. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": A_LINK_IN_EVERY_DOCSTRING.replace("return 1", "return 2")})
    result = cairn(tmp_path, "status")

    # Expected: three links are suspect: the method's, its class's and the module's. The inner anchor does not take
    # the line away from the outer ones.
    assert "3 links wait for someone, under 3 causes (3 suspect)." in result.output
    assert "    suspect          src/accuracy.py::Worksheet.total implements REQ-ACC-004\n" in result.output
    assert "    suspect          src/accuracy.py::Worksheet implements REQ-ACC-003\n" in result.output
    assert "    suspect          src/accuracy.py implements REQ-ACC-001\n" in result.output


def test_a_changed_line_leaves_the_links_of_anchors_that_do_not_enclose_it_quiet(tmp_path: Path) -> None:
    """An anchor governs only the lines inside it: a change in one function leaves a class beside that function quiet.

    Tests [[REQ-ANC-004]].
    """
    # Setup: the same repository: a rule that makes code changes suspect, and a Python file that links a different
    # requirement from the module's docstring, from a function, from a class and from a method of that class. Git
    # knows who the reviewer is.
    make_repository(
        tmp_path,
        {
            "cairn.toml": CODE_CHANGES_MAKE_LINKS_SUSPECT,
            "docs/spec/accuracy.md": SPEC,
            "src/accuracy.py": A_LINK_IN_EVERY_DOCSTRING,
        },
    )
    set_git_identity(tmp_path)

    # Step: review the four links, with `cairn accept --cause` for each of the four requirements.
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-001")
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-002")
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-003")
    cairn(tmp_path, "accept", "--cause", "REQ-ACC-004")
    reviewed = cairn(tmp_path, "status")

    # Expected: nothing waits.
    assert reviewed.output == "Every tracked link is reviewed and nothing has changed since.\n"

    # Step: in the function `within_tolerance`, which is outside the class, change the line `return value` to
    # `return abs(value)`. Then run `cairn status`.
    write_files(tmp_path, {"src/accuracy.py": A_LINK_IN_EVERY_DOCSTRING.replace("return value", "return abs(value)")})
    result = cairn(tmp_path, "status")

    # Expected: two links are suspect: the function's and the module's. The links of the class and of its method are
    # not listed.
    assert "2 links wait for someone, under 2 causes (2 suspect)." in result.output
    assert "    suspect          src/accuracy.py::within_tolerance implements REQ-ACC-002\n" in result.output
    assert "    suspect          src/accuracy.py implements REQ-ACC-001\n" in result.output
    assert "Worksheet" not in result.output
