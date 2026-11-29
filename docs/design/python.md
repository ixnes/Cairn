# The Python adapter

How cairn reads a Python file: its module, classes, functions and methods, which of them are tests, what each test
claims, and which code anchor each link in a docstring or comment belongs to. It is the first language adapter; others
will follow the same shape ([[how-to/add-a-language-adapter]]), and [[architecture#tree-sitter]] says why the parsing
library is tree-sitter.

## The story {#story}

[[src/cairn/adapters/python.py::read_python]] parses the file with tree-sitter into a syntax tree ([[#tree-sitter]]).
The file itself is a **module** node, named by its path. Walking the tree, every class, function and method becomes a
**symbol** node named `path::Qualified.name` ([[#symbols]]). A function whose name starts with `test` in a test file is
also marked as a **test** ([[#tests]]), and its docstring gives its **claim** and, if it has one, its **internal mark**
([[#claims]], [[#internal]]). Then the adapter collects links: those in each docstring belong to the symbol or module
the docstring documents, and those in comments are attached by a few rules about where the comment sits
([[#attachment]]). The result is a parsed file like the Markdown reader's ([[design/reading#parsed-file]]), every link
with the context `code anchor`, or `Design:` for a design line ([[#design-lines]]).

Where to start reading the code:

- [[src/cairn/adapters/python.py::read_python]]: the whole adapter in one function, calling the steps below in order.
- [[src/cairn/adapters/python.py::_collect_symbols]] and [[src/cairn/adapters/python.py::_anchor_for_comment]]: the two
  parts with rules worth reading closely.
- `tests/parts/test_python_adapter.py`: each rule below as a small example.

## tree-sitter in brief {#tree-sitter}

Tree-sitter is a parsing library: given a grammar for a language (the `tree_sitter_python` package) and source text, it
returns a syntax tree. For this snippet:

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

## How the code meets its requirements {#how}

### Symbols and their IDs {#symbols}
explains: [[REQ-ANC-001]], [[REQ-LNK-003]]

[[src/cairn/adapters/python.py::_collect_symbols]] walks down the tree. A `decorated_definition` is unwrapped to the
function or class inside, but the symbol's first line is the first decorator's, so a comment above the decorators
still counts as directly above the definition. Each body is walked again with the qualified name so far as a prefix, so
a method is `Class.method` and a function nested in it is `Class.method.inner`, not Python's `<locals>` form. A symbol's
lines run from its first decorator to the end of its body; a module's run over the whole file.

### Names defined more than once {#same-name}
explains: [[REQ-ANC-001]]

A property and its setter, `@overload` stubs, or a function defined in both branches of an `if` share one qualified
name. They are one symbol: its lines run from the start of the first definition to the end of the last, it keeps the
docstrings of all of them, and a comment block above any of them attaches to it. A method written between two of the
definitions is still its own, innermost symbol, so its lines are not claimed by the outer one.

### Where links attach {#attachment}
explains: [[REQ-ANC-002]]

A link in a docstring belongs to the module or symbol whose docstring it is. A link in a comment is attached by
[[src/cairn/adapters/python.py::_anchor_for_comment]]:

1. A comment in a block of whole-line comments directly above a definition (decorators count) attaches to that
   definition.
2. Otherwise, a comment before the module's first statement attaches to the module: a header comment.
3. Otherwise, the comment attaches to the innermost symbol around it, or to the module. A comment after code on the
   same line is always this case, never the definition below it.

Which anchors govern a given line, innermost first, is answered by the graph ([[design/graph#anchors-at]]).

### Tests {#tests}
explains: [[REQ-LNK-009]]

A symbol is a test when it is a function or method whose name starts with `test`, in a file named `test_*.py` or
`*_test.py`, which is how pytest finds tests. A test is a symbol like any other, marked as a test, which changes what
its links mean: a test's link to a requirement is `tests`, any other code's is `implements`
([[design/graph#relations]]).

### A test's claim {#claims}
explains: [[REQ-QRY-018]]

A test's claim is the first paragraph of its docstring: the lines before the first blank line, stripped and joined with
single spaces, so a claim wrapped over two lines reads as one sentence. [[src/cairn/adapters/python.py::claim_of]] works
it out from the docstring's text, and the adapter stores it on the test's node. A test with no docstring has no claim.
Only tests get a claim; other symbols keep their docstring as text and nothing more.

### Internal tests {#internal}
explains: [[REQ-LNK-015]]

A test is marked internal by a paragraph of its docstring that starts with `Internal:`. The rest of the paragraph is
the reason, and the adapter keeps it on the test's node ([[src/cairn/adapters/python.py::internal_reason_of]]). A mark
with nothing after `Internal:` is an error at the test, because the reason is what makes the mark deliberate. The
mark can be any paragraph but the first, which is the claim; by convention it is where the requirement links or the
`Design:` line would be ([[testing#claims]]).

### Design lines {#design-lines}
explains: [[REQ-LNK-021]]

A line in a module's docstring that starts with `Design:` names the doc that explains the module, and its links get the
context `Design:`, which the graph reads as `explains`. Every module in `src/cairn/` has one, pointing at its section in
these design pages.

The same line in a **test's** docstring names the design section the test checks, which makes it a design test
([[testing#design-tests]]). The adapter reads `Design:` lines in module and test docstrings only
([[src/cairn/adapters/python.py::_links_in_docstring]]); in any other docstring such a line is ordinary text, and a
link on it is whatever a link in code is. The link is the same `explains` link either way: the section is its
upstream end, so a change to the section makes the link suspect, and the question for whoever clears it is whether
the test still checks what the section now says ([[design/tracking#rules]]).

## Why it is built this way {#why}

**Anchors are nested.** A link attaches to the module, a symbol or (later) a region, and a line is governed by every
anchor that encloses it, innermost first. So a link on a class means the whole class sits under that intent.
Granularity is about navigation (which intents govern the line being edited) more than fingerprints, because suspicion
flows downward ([[design/tracking#rules]]). The guidance is to link where a rule is decided, not everywhere its effects
flow.

**Symbols are named by qualified name, not Python's `<locals>` form**, so the ID reads as the code does and stays
stable when a function's body changes.

**One symbol for a name defined twice.** A property and its setter are one thing to a reader; two nodes with one ID
would be a duplicate-ID error on correct code.

**The claim is the first paragraph, not a field.** Python already has a place for a test's description, and pytest
and editors show it. A separate `Claim:` line would duplicate it.

## Traps {#traps}

- tree-sitter counts rows from 0; the adapter adds 1 everywhere it makes a [[src/cairn/model.py::Location]].
- A comment after code on the same line never attaches to the definition below it, even when that definition follows
  directly.
- A module's fingerprint covers the whole file, so it changes on almost any edit ([[design/tracking#fingerprints]]).
- A docstring's first line starts at its own column in the file; later lines start at column 0. Link columns are
  computed that way so the editor marks the right characters.

## Testing {#testing}

`tests/parts/test_python_adapter.py` gives each rule above as a small Python file written in the test, and checks the
nodes and links the adapter returns. Those on symbols, attachment, names defined twice, what is a test, claims and
marks are design tests of the sections above; the rest are internal. The requirements these sections explain are
tested through the command line ([[testing#kinds]]): where links attach, and which anchors govern a line, in
`tests/requirements/test_anchors.py`, what
counts as a test in `tests/requirements/test_link_relations.py`, and claims and marks in
`tests/requirements/test_kinds_of_test.py`.
