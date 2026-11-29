"""The Python language adapter: modules, classes, functions and methods, and the links in their docstrings and comments.

The file is parsed with tree-sitter. Each file is a module node; each class, function and method is a symbol node,
named by its file path and qualified name (`src/cairn/graph.py::Graph.resolve`). A link in a docstring or a comment
attaches to one of those code anchors.

Design: [[design/python]]
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath

import tree_sitter_python
from tree_sitter import Language, Parser
from tree_sitter import Node as SyntaxNode

from cairn.fingerprints import collapse_whitespace, fingerprint
from cairn.links import find_links
from cairn.model import Columns, Finding, LinkContext, Location, Node, NodeKind, ParsedFile, Severity, WrittenLink

EXTENSIONS = (".py",)

PYTHON = Language(tree_sitter_python.language())
DEFINITION_TYPES = ("function_definition", "class_definition")
DESIGN_PREFIX = "Design:"
INTERNAL_PREFIX = "Internal:"


@dataclass
class _Symbol:
    """A class, function or method, with the lines it covers.

    A name defined more than once in the same scope, such as a property and its setter, is one symbol made of several
    definitions. It covers the lines from the start of its first definition to the end of its last, which are the lines
    it governs ([[REQ-ANC-004]]).

    Line numbers start at 1. A definition starts at its first decorator.
    """

    node_id: str
    qualified_name: str
    is_function: bool
    definition_starts: list[int]
    last_line: int
    docstrings: list[SyntaxNode]
    definitions: list[SyntaxNode]
    """Each definition's syntax node, decorators included, in the order they appear."""

    @property
    def first_line(self) -> int:
        return self.definition_starts[0]


def read_python(path: str, text: str) -> ParsedFile:
    """Read one Python file.

    The file becomes a module anchor and each class, function and method a symbol anchor ([[REQ-ANC-001]]). A link in
    a docstring attaches to the module or symbol whose docstring it is ([[REQ-ANC-002]]). A test marked internal
    without a reason is reported as an error ([[REQ-LNK-015]]).

    Args:
        path: The file's path relative to the repository root, with `/` separators.
        text: The file's content.

    Returns:
        The module and symbol nodes the file defines and the links written in its docstrings and comments.
    """
    tree = Parser(PYTHON).parse(text.encode("utf-8"))
    root = tree.root_node
    lines = text.splitlines()
    result = ParsedFile()

    module_docstring = _docstring_of_block(root)
    result.nodes.append(
        Node(
            id=path,
            kind=NodeKind.MODULE,
            location=Location(path, 1),
            end_line=max(len(lines), 1),
            title=PurePosixPath(path).name,
            text=_docstring_text(module_docstring),
            fingerprint=fingerprint(_code_content(root)),
            source_text=text,
        )
    )

    symbols = _find_symbols(path, root)
    test_file = _is_test_file(path)
    test_ids = set()
    for symbol in symbols:
        node = _symbol_node(path, symbol, test_file, lines)
        result.nodes.append(node)
        if node.is_test:
            test_ids.add(node.id)
        if node.internal_reason == "":
            message = f"test {node.id!r} is marked {INTERNAL_PREFIX!r} without a reason"
            result.findings.append(Finding(Severity.ERROR, message, node.location))

    if module_docstring is not None:
        result.links.extend(_links_in_docstring(path, module_docstring, origin=path, design_lines=True))
    for symbol in symbols:
        is_test = symbol.node_id in test_ids
        for docstring in symbol.docstrings:
            result.links.extend(_links_in_docstring(path, docstring, origin=symbol.node_id, design_lines=is_test))

    first_statement_line = _first_statement_line(root)
    for comment in _comments(root):
        origin = _anchor_for_comment(comment, lines, symbols, first_statement_line, module_id=path)
        result.links.extend(_links_in_comment(path, comment, origin))

    return result


def _find_symbols(path: str, root: SyntaxNode) -> list[_Symbol]:
    """Return every class, function and method, outermost first.

    Definitions with the same qualified name, such as a property and its setter, become one symbol. These are the
    symbol anchors of [[REQ-ANC-001]].
    """
    symbols: dict[str, _Symbol] = {}
    _collect_symbols(path, root, prefix="", symbols=symbols)
    return list(symbols.values())


def _collect_symbols(path: str, node: SyntaxNode, prefix: str, symbols: dict[str, _Symbol]) -> None:
    """Add every definition under a syntax node to `symbols`, each named by the file's path and its qualified name.

    Implements [[REQ-LNK-003]].
    """
    for child in node.named_children:
        definition = child
        if child.type == "decorated_definition":
            inner = child.child_by_field_name("definition")
            if inner is None:
                continue
            definition = inner

        if definition.type not in DEFINITION_TYPES:
            _collect_symbols(path, child, prefix, symbols)
            continue

        name_node = definition.child_by_field_name("name")
        body = definition.child_by_field_name("body")
        if name_node is None or body is None:
            continue
        qualified_name = prefix + _text_of(name_node)
        node_id = f"{path}::{qualified_name}"
        start = child.start_point.row + 1
        end = child.end_point.row + 1
        docstring = _docstring_of_block(body)

        symbol = symbols.get(node_id)
        if symbol is None:
            symbol = _Symbol(
                node_id=node_id,
                qualified_name=qualified_name,
                is_function=definition.type == "function_definition",
                definition_starts=[],
                last_line=end,
                docstrings=[],
                definitions=[],
            )
            symbols[node_id] = symbol
        symbol.definitions.append(child)
        symbol.definition_starts.append(start)
        symbol.last_line = max(symbol.last_line, end)
        if docstring is not None:
            symbol.docstrings.append(docstring)

        _collect_symbols(path, body, qualified_name + ".", symbols)


def _symbol_node(path: str, symbol: _Symbol, test_file: bool, lines: list[str]) -> Node:
    """Return a symbol's node. A function or method whose name starts with `test`, in a test file, is a test.

    Implements [[REQ-LNK-009]].
    """
    name = symbol.qualified_name.rsplit(".", 1)[-1]
    is_test = test_file and symbol.is_function and name.startswith("test")
    content = " ".join(_code_content(definition) for definition in symbol.definitions)
    text = "\n\n".join(_docstring_text(docstring) for docstring in symbol.docstrings)
    claim = None
    internal_reason = None
    if is_test:
        claim = claim_of(text)
        internal_reason = internal_reason_of(text)
    return Node(
        id=symbol.node_id,
        kind=NodeKind.SYMBOL,
        location=Location(path, symbol.first_line),
        end_line=symbol.last_line,
        title=symbol.qualified_name,
        text=text,
        is_test=is_test,
        claim=claim,
        internal_reason=internal_reason,
        fingerprint=fingerprint(content),
        source_text="\n".join(lines[symbol.first_line - 1 : symbol.last_line]),
    )


def claim_of(docstring: str) -> str | None:
    """Return a test's claim: the first paragraph of its docstring, its lines joined by single spaces.

    Implements [[REQ-QRY-018]].

    Args:
        docstring: The docstring's text, without its quotes.

    Returns:
        The claim, or None when the docstring is empty.
    """
    paragraphs = _paragraphs(docstring)
    if not paragraphs:
        return None
    return paragraphs[0]


def internal_reason_of(docstring: str) -> str | None:
    """Return why a test is marked internal: the rest of a paragraph after the claim that starts with `Internal:`.

    Implements [[REQ-LNK-015]].

    Args:
        docstring: The docstring's text, without its quotes.

    Returns:
        The reason; an empty string for a mark with no reason, which is an error; None when there is no mark.
    """
    for paragraph in _paragraphs(docstring)[1:]:
        if paragraph.startswith(INTERNAL_PREFIX):
            return paragraph.removeprefix(INTERNAL_PREFIX).strip()
    return None


def _paragraphs(text: str) -> list[str]:
    """Return the paragraphs of a docstring, each with its lines stripped and joined by single spaces."""
    paragraphs = []
    current: list[str] = []
    for line in text.splitlines():
        if line.strip():
            current.append(line.strip())
            continue
        if current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs


def _code_content(node: SyntaxNode) -> str:
    """Return a node's code normalized for a fingerprint: its tokens without comments, separated by single spaces.

    The whitespace between tokens is not kept, and comments are left out, so a change to either does not change the
    result ([[REQ-FP-004]]). A change to a token does, even one a formatter makes, such as a trailing comma.
    Docstrings are tokens like any other string, so they are part of it ([[REQ-FP-003]]).
    """
    tokens = []
    pending = [node]
    while pending:
        current = pending.pop()
        if current.type == "comment":
            continue
        if current.child_count == 0:
            tokens.append(_text_of(current))
            continue
        pending.extend(reversed(current.children))
    return collapse_whitespace(" ".join(tokens))


def _is_test_file(path: str) -> bool:
    """Return whether a file is named as a test file: `test_*.py` or `*_test.py` ([[REQ-LNK-009]])."""
    name = PurePosixPath(path).name
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


def _docstring_of_block(block: SyntaxNode) -> SyntaxNode | None:
    """Return the string that is the first statement of a module or a body, if there is one."""
    for child in block.named_children:
        if child.type == "comment":
            continue
        if child.type == "expression_statement" and child.named_children:
            first = child.named_children[0]
            if first.type == "string":
                return first
        return None
    return None


def _docstring_text(docstring: SyntaxNode | None) -> str:
    if docstring is None:
        return ""
    parts = [_text_of(child) for child in docstring.named_children if child.type == "string_content"]
    return "".join(parts).strip()


def _links_in_docstring(path: str, docstring: SyntaxNode, origin: str, design_lines: bool) -> list[WrittenLink]:
    """Return the links written in a docstring.

    In the docstring of a module or of a test, a line that starts with `Design:` names the doc that explains it, and
    its links get that context ([[REQ-LNK-019]]). A test names the design section it checks this way
    ([[REQ-LNK-021]]). In any other docstring such a line is ordinary text.

    Args:
        path: The file the docstring is in.
        docstring: The docstring's syntax node.
        origin: The node the docstring belongs to.
        design_lines: Whether the docstring is a module's or a test's, where `Design:` lines are read.
    """
    written = []
    for line_number, column_shift, line in _lines_of(docstring):
        context = LinkContext.CODE_ANCHOR
        if design_lines and line.strip().startswith(DESIGN_PREFIX):
            context = LinkContext.DESIGN_LINE
        written.extend(_links_in_line(path, line, line_number, column_shift, origin, context))
    return written


def _links_in_comment(path: str, comment: SyntaxNode, origin: str) -> list[WrittenLink]:
    written = []
    for line_number, column_shift, line in _lines_of(comment):
        written.extend(_links_in_line(path, line, line_number, column_shift, origin, LinkContext.CODE_ANCHOR))
    return written


def _lines_of(node: SyntaxNode) -> list[tuple[int, int, str]]:
    """Return a node's text line by line, each with its line number in the file (from 1) and the column it starts at.

    The first line starts where the node starts; later lines start at column 0, because the node's text keeps their
    indentation.
    """
    first_line = node.start_point.row + 1
    lines = []
    for offset, line in enumerate(_text_of(node).splitlines()):
        column_shift = node.start_point.column if offset == 0 else 0
        lines.append((first_line + offset, column_shift, line))
    return lines


def _links_in_line(
    path: str, line: str, line_number: int, column_shift: int, origin: str, context: LinkContext
) -> list[WrittenLink]:
    written = []
    for found in find_links(line):
        written.append(
            WrittenLink(
                target=found.target,
                explicit_relation=found.explicit_relation,
                origin=origin,
                location=Location(path, line_number),
                context=context,
                columns=Columns(found.start + column_shift, found.end + column_shift),
            )
        )
    return written


def _comments(root: SyntaxNode) -> list[SyntaxNode]:
    found = []
    pending = [root]
    while pending:
        node = pending.pop()
        if node.type == "comment":
            found.append(node)
        pending.extend(node.children)
    return sorted(found, key=lambda comment: comment.start_point.row)


def _first_statement_line(root: SyntaxNode) -> int | None:
    """Return the line of the module's first statement that is not a comment or the docstring, if there is one."""
    docstring = _docstring_of_block(root)
    for child in root.named_children:
        if child.type == "comment":
            continue
        if docstring is not None and child.start_point.row <= docstring.start_point.row:
            continue
        return child.start_point.row + 1
    return None


def _anchor_for_comment(
    comment: SyntaxNode,
    lines: list[str],
    symbols: list[_Symbol],
    first_statement_line: int | None,
    module_id: str,
) -> str:
    """Return the ID of the anchor a comment's links attach to.

    A comment in a block of whole-line comments directly above a definition attaches to that definition. Otherwise a
    comment before the module's first statement attaches to the module, and any other comment attaches to the innermost
    symbol around it, or to the module.

    Implements the comment rules of [[REQ-ANC-002]].
    """
    line = comment.start_point.row + 1
    if _is_whole_line(comment, lines):
        line_after_block = _line_after_comment_block(line, lines)
        for symbol in symbols:
            if line_after_block in symbol.definition_starts:
                return symbol.node_id
        if first_statement_line is None or line < first_statement_line:
            return module_id
    return _innermost_symbol(line, symbols) or module_id


def _is_whole_line(comment: SyntaxNode, lines: list[str]) -> bool:
    line = lines[comment.start_point.row]
    return line.strip().startswith("#")


def _line_after_comment_block(line: int, lines: list[str]) -> int:
    """Return the first line after the block of whole-line comments that contains `line`."""
    index = line - 1
    while index < len(lines) and lines[index].strip().startswith("#"):
        index += 1
    return index + 1


def _innermost_symbol(line: int, symbols: list[_Symbol]) -> str | None:
    innermost: _Symbol | None = None
    for symbol in symbols:
        if symbol.first_line <= line <= symbol.last_line:
            if innermost is None or symbol.first_line >= innermost.first_line:
                innermost = symbol
    if innermost is None:
        return None
    return innermost.node_id


def _text_of(node: SyntaxNode) -> str:
    if node.text is None:
        return ""
    return node.text.decode("utf-8")
