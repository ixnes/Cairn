# Add a language adapter

How to teach cairn a second language. The Python adapter is the model: read [[design/python]] and
[[src/cairn/adapters/python.py]] first. [[architecture#tree-sitter]] says why adapters use tree-sitter.

## Steps {#steps}

1. **Add the grammar** with `uv add tree-sitter-<language>`.
2. **Write `src/cairn/adapters/<language>.py`** with `EXTENSIONS` and a `read_<language>(path, text)` that returns a
   [[src/cairn/model.py::ParsedFile]]:
   - a module node for the file, and a symbol node per class, function and method, named `path::Qualified.name`;
   - each node's fingerprint, from its syntax tree without comments ([[design/tracking#fingerprints]]), and its text
     as written;
   - which symbols are **tests**, the way the language's main test framework finds them;
   - each test's **claim**, its **internal mark** and the **design section it names**, from where the language puts
     a test's description;
   - every link in comments and doc comments, attached by the rules of [[REQ-ANC-002]], with its columns.
3. **Send files to it** in [[src/cairn/repository.py::read_files]], by extension, and teach the graph's resolver the
   new extensions.
4. **Write the requirements** for its language-specific rules as refinements of the general ones, as
   [[REQ-LNK-015]] and [[REQ-LNK-021]] refine [[REQ-LNK-014]] and [[REQ-QRY-018]] refines [[REQ-QRY-016]]. Each is an
   intent change.
5. **Test it.** Each requirement gets requirement tests that run cairn on a repository in that language
   ([[testing#requirement-tests]]); the adapter's own rules get design tests in
   `tests/parts/test_<language>_adapter.py`, like `tests/parts/test_python_adapter.py`.
6. **Write its design page** in `docs/design/`, and add it to [[architecture#parts]].

## Hard cases {#hard-cases}

Judgement calls for languages unlike Python, agreed before any code and not yet worked out in detail:

- **Overloads** (C++, Java, C#): the qualified name is followed by the parameter types in parentheses when it would
  otherwise be ambiguous ([[REQ-LNK-003]]).
- **Declaration and definition** (C, C++): the link goes on the definition; a link on the declaration in a header is
  accepted as the same anchor.
- **Anonymous code** (lambdas, callbacks, closures): use a region ([[REQ-ANC-003]]).
- **Intent in data files**: YAML, TOML and SQL have comments, so regions work. JSON has none and is not supported.
- **Generated code** is never anchored; link the generator or its input.
