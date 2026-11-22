# The Python adapter

How cairn reads a Python file: its module, classes, functions and methods, which of them are tests, and which code
anchor each link in a docstring or comment belongs to. It is the first language adapter; others will follow the same
shape ([[decisions#tree-sitter]] says why the parsing library is tree-sitter).

## The story {#story}

[[src/cairn/adapters/python.py::read_python]] parses the file with tree-sitter into a syntax tree ([[#tree-sitter]]).
The file itself is a **module** node, named by its path. Walking the tree, every class, function and method becomes a
**symbol** node named `path::Qualified.name` ([[#symbols]]). A function whose name starts with `test` in a test file is
also marked as a **test** ([[#tests]]). Then the adapter collects links: those in each docstring belong to the symbol or
module the docstring documents, and those in comments are attached by a few rules about where the comment sits
([[#attachment]]). The result is a parsed file like the Markdown reader's ([[design/reading#parsed-file]]), every link
with the context `code anchor`, or `Design:` for a design line ([[#design-lines]]).

## tree-sitter in brief {#tree-sitter}

Tree-sitter is a parsing library: given a grammar for a language (the `tree_sitter_python` package) and source text, it
returns a syntax tree. Cairn uses it because it is one library with one API for every language, so later adapters will
look like this one, and because it does not fail on code with syntax errors. For this snippet:

```python
@property
def root(self):
    """Doc."""
    return 1  # note
```

the tree is:

```
module
└─ decorated_definition
   ├─ decorator
   └─ function_definition          field "definition"
      ├─ identifier "root"         field "name"
      ├─ parameters
      └─ block                     field "body"
         ├─ expression_statement
         │  └─ string              the docstring
         │     ├─ string_start  """
         │     ├─ string_content Doc.
         │     └─ string_end    """
         ├─ return_statement
         └─ comment "# note"
```

The adapter uses six things from the API:

| API | Meaning |
|---|---|
| `Parser(PYTHON).parse(bytes)` | Parse the file and get the tree |
| `node.type` | What kind of node it is: `"function_definition"`, `"comment"` and so on |
| `node.named_children` | Child nodes, skipping punctuation and keywords such as `def` and `:` |
| `node.child_by_field_name("body")` | A specific child, by its role in the grammar |
| `node.start_point.row` | The line, counting from 0, which is why the code adds 1 everywhere |
| `node.text` | The source bytes the node covers |

Python has no "docstring" node: a docstring is a body whose first statement is a bare string, and
[[src/cairn/adapters/python.py::_docstring_of_block]] checks exactly that.

## Symbols and their IDs {#symbols}
explains: [[REQ-ANC-001]], [[REQ-LNK-003]]

[[src/cairn/adapters/python.py::_collect_symbols]] walks down the tree. A `decorated_definition` is unwrapped to the
function or class inside, but the symbol's first line is the first decorator's, so a comment above the decorators
still counts as directly above the definition. Each body is walked again with the qualified name so far as a prefix, so
a method is `Class.method` and a function nested in it is `Class.method.inner`, not Python's `<locals>` form. A symbol's
lines run from its first decorator to the end of its body; a module's run over the whole file.

## Names defined more than once {#same-name}
explains: [[REQ-ANC-001]]

A property and its setter, `@overload` stubs, or a function defined in both branches of an `if` share one qualified
name. They are one symbol: its lines run from the start of the first definition to the end of the last, it keeps the
docstrings of all of them, and a comment block above any of them attaches to it. A method written between two of the
definitions is still its own, innermost symbol, so its lines are not claimed by the outer one.

## Where links attach {#attachment}
explains: [[REQ-ANC-002]]

A link in a docstring belongs to the module or symbol whose docstring it is. A link in a comment is attached by
[[src/cairn/adapters/python.py::_anchor_for_comment]]:

1. A comment in a block of whole-line comments directly above a definition (decorators count) attaches to that
   definition.
2. Otherwise, a comment before the module's first statement attaches to the module: a header comment.
3. Otherwise, the comment attaches to the innermost symbol around it, or to the module. A comment after code on the
   same line is always this case, never the definition below it.

Which anchors govern a given line, innermost first, is answered by the graph ([[design/graph#anchors-at]]).

## Tests {#tests}
explains: [[REQ-LNK-009]]

A symbol is a test when it is a function or method whose name starts with `test`, in a file named `test_*.py` or
`*_test.py`, which is how pytest finds tests. A test is a symbol like any other, marked as a test, which changes what
its links mean: a test's link to a requirement is `tests`, any other code's is `implements`
([[design/graph#relations]]).

## Design lines {#design-lines}

A line in a module's docstring that starts with `Design:` names the doc that explains the module, and its links get the
context `Design:`, which the graph reads as `explains`. Every module in `src/cairn/` has one, pointing at its section in
these design pages.

## Where to start reading the code {#code}

- [[src/cairn/adapters/python.py::read_python]]: the whole adapter in one function, calling the steps above in order.
- [[src/cairn/adapters/python.py::_collect_symbols]] and [[src/cairn/adapters/python.py::_anchor_for_comment]]: the two
  parts with rules worth reading closely.
- `tests/test_python_adapter.py`: each rule above as a small example.
