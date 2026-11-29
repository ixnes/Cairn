# Links

## Syntax and targets

### Link syntax {#REQ-LNK-001}

A link is `[[target]]`, optionally followed directly by `{relation}`. The same syntax is used in Markdown, in docstrings
and in comments, in every supported language.

### Code in Markdown is not scanned {#REQ-LNK-011}

Text inside Markdown code spans and code blocks is not scanned for links, so docs can show link syntax as an example.

### Target kinds {#REQ-LNK-002}

A link target is one of:

- a **requirement**: an ID that matches a source's ID pattern;
- a **code node**: `path::qualname` for a symbol, or `path` alone for a module, where `path` is relative to the
  repository root and ends in an extension a language adapter reads (`.py`);
- a **doc page or section**: `page` or `page#anchor`, where `page` is the file's path under the docs root without
  `.md`, or `#anchor` alone for a section of the same page.

### Code node IDs {#REQ-LNK-003}

A code node's ID is its file path and its qualified name as the language adapter reports it
(`src/cairn/graph.py::Graph.suspects`). When a qualified name alone is ambiguous, it is followed by the parameter types
in parentheses.

### Every link resolves {#REQ-LNK-004}

`cairn check` reports every link whose target does not exist, with its file and line, and suggests the closest existing
targets.

## Relations

### Tracked relations {#REQ-LNK-005}

A tracked link has one of five relations: `implements`, `tests`, `refines`, `explains` or `relies-on`. Any other link is
a reference.

### References are checked for existence only {#REQ-LNK-006}

A reference is checked by [[REQ-LNK-004]] and has no fingerprint, rule or clearance.

### Relations are inferred from position {#REQ-LNK-007}

A link without an explicit relation gets one from where it is written, as the requirements below say. A link written
anywhere else, including one in code that points at anything but a requirement, is a reference.

#### Code that links a requirement implements it {#REQ-LNK-016}
refines: [[REQ-LNK-007]]

A link attached to a code anchor that is not a test ([[REQ-ANC-002]]), pointing at a requirement, is `implements`.

#### A test that links a requirement tests it {#REQ-LNK-017}
refines: [[REQ-LNK-007]]

A link attached to a test ([[REQ-LNK-009]]), pointing at a requirement, is `tests`.

#### Field lines give their relation {#REQ-LNK-018}
refines: [[REQ-LNK-007]]

A link on a `refines:` field line is `refines`, and a link on an `explains:` field line is `explains`. A link on either
whose relation cannot hold between its two nodes is an error.

#### A Design: line names the doc that explains the code {#REQ-LNK-019}
refines: [[REQ-LNK-007]]

A link on a `Design:` line in the docstring of a module or of a test is `explains`. A link on it whose relation cannot
hold between its two nodes is an error.

### Explicit relation {#REQ-LNK-008}

`{relation}` directly after a link sets its relation and overrides inference. `cairn check` reports an unknown
relation name, and a relation that cannot hold between the two kinds of node (for example, a requirement that `tests`
something).

### Tests are identified by the language adapter {#REQ-LNK-009}

Whether a code anchor is a test is decided by its language adapter. For Python: functions and methods whose names start
with `test`, in files named `test_*.py` or `*_test.py`.

### The same link written twice is one link {#REQ-LNK-010}

A link between the same two nodes with the same relation, written in more than one place (for example `Design:` in the
code and `explains:` in the doc), is one tracked link.

### relies-on {#REQ-LNK-012}

A requirement `relies-on` a foreign requirement ([[REQ-SRC-006]]) when it holds only if the other component behaves as
the foreign requirement says. It is written as a `relies-on:` field on the requirement, and it is a tracked link
whose upstream end is the foreign requirement. By default, a change to the foreign requirement makes the link suspect.

### A requirement can refine a principle {#REQ-LNK-013}

A requirement that exists to serve a principle ([[REQ-FMT-011]]) `refines` it. The principle is the link's upstream
end, and by default a change to the principle makes the link suspect. A principle cannot refine anything.

### Every test says what it is for {#REQ-LNK-014}

A test must do one of three things: link at least one requirement it tests, name the design section it checks, or be
marked internal, with a reason. An internal test is one that neither a requirement nor a design section asks for, kept
on purpose. How a test names a design section or is marked internal is decided by its language adapter, as
[[REQ-LNK-009]] decides what is a test. `cairn check` reports an error for a test that does none of the three.

### A Python test is marked internal in its docstring {#REQ-LNK-015}
refines: [[REQ-LNK-014]]

A Python test is marked internal by a paragraph of its docstring that starts with `Internal:` followed by the reason. A
mark with no reason is an error.

### A Python test names its design section on a Design: line {#REQ-LNK-021}
refines: [[REQ-LNK-014]]

A Python test names the design section it checks with a line of its docstring that starts with `Design:` and links the
section ([[REQ-LNK-019]]).

### A tracked link to a withdrawn requirement is a warning {#REQ-LNK-020}

`cairn check` warns about every tracked link to or from a withdrawn requirement ([[REQ-FMT-013]]), at each place it is
written, so the links left behind by a withdrawal are found. A reference to it, such as a mention on a change page,
is not warned about.
