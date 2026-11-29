# The link graph

How cairn turns what the readers found ([[design/reading]], [[design/python]]) into one graph of nodes and links:
every target resolved, every relation decided, every problem found. `cairn check`, `cairn show`, the language server
and `cairn diff` all start from this graph.

## The story {#story}

[[src/cairn/graph.py::build_graph]] takes every parsed file. It first collects all the nodes, reporting an ID used twice
([[#findings]]). Then, for each written link, it **resolves** the target text to a node ([[#resolving]]): a link that
resolves to nothing is a broken link, reported with suggestions. For a link that resolves, it **decides the relation**
([[#relations]]): either one of the four tracked relations, or none, which makes it a reference. Tracked links written
at both ends are **merged** into one ([[#merging]]). Last, it checks that every test links a requirement or is marked
internal ([[#tests]]). The result is a [[src/cairn/graph.py::Graph]]: nodes by ID, tracked links, references and
findings, plus the resolver, kept so the editor can resolve a link under the cursor later. [[traces/check]] and
[[traces/show]] follow it hop by hop.

Where to start reading the code:

- [[src/cairn/graph.py::build_graph]], then `_add_written_link`: one link's whole path through the graph.
- `_Resolver` and `_can_hold` in [[src/cairn/graph.py]]: the rules below, as code.
- [[src/cairn/show.py]]: reading links from one side.

## How the code meets its requirements {#how}

### Node IDs and kinds {#ids}
explains: [[REQ-LNK-002]]

| Kind | ID | From |
|---|---|---|
| requirement | its declared ID, `REQ-LNK-001` | a heading with an ID in a source file |
| page | its path under the docs root without `.md`, `spec/links` | a Markdown file under the docs root |
| section | page and anchor, `approach#tests` | any other heading on a page |
| module | its path, `src/cairn/graph.py` | a code file |
| symbol | path and qualified name, `src/cairn/graph.py::Graph.resolve` | a class, function or method |

A test is a symbol marked as a test, not a kind of its own. A link's target text is read by its shape: an ID that
matches a source pattern is a requirement, text with `::` or ending in `.py` is code, `#anchor` is a section of the
same page, and anything else is a page or `page#anchor`.

### Resolving a target {#resolving}
explains: [[REQ-LNK-004]]

The resolver (`_Resolver` in [[src/cairn/graph.py]]) turns target text into a node ID by its shape: requirement and
code IDs are looked up directly; `page#anchor` goes through the page's anchors, so an anchor can be an explicit ID or a
slug ([[design/reading#slugs]]); `#anchor` uses the page the link is written on. A target that resolves to nothing is a
**broken link**, and the finding suggests the closest existing IDs of the same shape, using Python's `difflib`. Text
that has no clear shape could be a mistyped requirement ID as easily as a page, so both are offered.

[[src/cairn/graph.py::Graph.resolve]] exposes the same resolution for one target at a time, which the editor uses.

### Deciding the relation {#relations}
explains: [[REQ-LNK-005]], [[REQ-LNK-006]], [[REQ-LNK-007]], [[REQ-LNK-008]], [[REQ-LNK-016]], [[REQ-LNK-017]], [[REQ-LNK-018]], [[REQ-LNK-019]]

A tracked link is `implements`, `tests`, `refines` or `explains`; anything else is a **reference**, checked only for
whether its target exists. A link written `[[target]]{relation}` states its relation, which must be a real one and must
be able to hold between its two ends. Otherwise the relation is inferred from the link's context
([[design/reading#parsed-file]]):

| Written | Relation |
|---|---|
| In a code anchor that is not a test, pointing at a requirement | `implements` |
| In a test, pointing at a requirement | `tests` |
| On a `refines:` line | `refines` |
| On an `explains:` line, or a `Design:` line in code | `explains` |
| Anywhere else, including code pointing at a doc or at other code | reference |

A relation **can hold** only between the right kinds of node: `refines` from a requirement to a requirement;
`implements` between non-test code and a requirement; `tests` between a test and a requirement; `explains` between a doc
(a page or section) and code or a requirement. A field or `Design:` link whose relation cannot hold, such as `refines:`
naming a page, is an error, because the line says what it means; prose that happens to mention something is just a
reference. A link written in a file that is not a node (`README.md`) is always a reference.

Only `refines` has a direction. For the others the graph records the link with whichever end wrote it as its origin,
and `cairn show` works out which end acts ([[#commands]]).

### Merging links written twice {#merging}
explains: [[REQ-LNK-010]]

The same link is often written at both ends: a module's `Design:` line names a section, and that section's `explains:`
line names the module. The graph keys tracked links by their two ends (in sorted order) and relation, so the second
written link adds its location to the first instead of making a second link. A link therefore has one or more
locations, and the editor's find references lists all of them.

### Every test says what it is for {#tests}
explains: [[REQ-LNK-014]]

After the links are decided, [[src/cairn/graph.py::build_graph]] goes through every test. A test with a `tests` link
to a requirement is fine. So is a test with an `explains` link from a doc, which its `Design:` line gives
([[design/python#design-lines]]), and a test its adapter marked internal ([[design/python#internal]]). Any other test
is an error at the test's first line, naming the three ways to fix it. The check is in the graph, not the adapter,
because only the graph knows which links resolved, and to what.

The check asks that a test says what it is for. It does not ask whether that is true: a test that calls one function
and links a requirement passes, though by [[approach#kinds]] it should not link one. Cairn cannot see whether a test
runs the product or fakes part of it, so that stays with review, helped by where the test's file is
([[testing#layout]]).

### Findings {#findings}
explains: [[REQ-SRC-004]]

Findings are errors or warnings with a location. The readers report some (unknown fields, IDs that do not match their
source, files that are not UTF-8, an internal mark with no reason); the graph adds broken links, IDs used twice,
unknown or impossible relations, and tests that are neither linked nor internal. Errors make `cairn check` exit with 1;
warnings never do.

### Anchors at a line {#anchors-at}
explains: [[REQ-ANC-004]]

[[src/cairn/graph.py::Graph.anchors_at]] returns the code anchors whose lines include a given line, innermost first: the
method, then its class, then the module. Their links are the intent that governs that line. No command uses it yet;
suspects in the editor and `brief` will.

What a user can already see of [[REQ-ANC-004]] is its effect on tracking, which needs no lookup. A symbol's
fingerprint covers its whole syntax tree, the definitions nested in it included, and a module's covers the whole file
([[design/tracking#fingerprints]]). So a change to one line changes the fingerprint of every anchor around it, and
the rule for each of their links applies: an inner anchor does not take a line away from an outer one. The
requirement tests show exactly that, with a rule that makes code changes suspect
(`tests/requirements/test_anchors.py`). Only the order, innermost first, shows nowhere yet.

### cairn check and cairn show {#commands}
explains: [[REQ-QRY-016]], [[REQ-QRY-018]], [[REQ-QRY-022]], [[REQ-CMD-001]]

`cairn check` builds the graph and prints every finding, then a summary line. `cairn show <id>` prints one node: its
kind and location, its title, fields, text and notes, then its links read from its own side. Reading from the node's
side needs to know which end of a link acts: the code implements, the test tests, the refining requirement refines,
the doc explains. [[src/cairn/show.py::subject_of]] decides that, and the node gets an active label ("implements") or
a passive one ("implemented by"). Hover in the editor uses the same labels ([[design/editor#definition]]). After the
links come the references to the node, each with the place it is written. Given an ID that is no node,
[[src/cairn/cli.py::_show]] says so on standard error with up to three close IDs, found with Python's `difflib`, and
exits with code 1 ([[REQ-QRY-022]]).

Under each linked test, `cairn show` prints the test's **claim**, so the claims under a requirement can be read
together, without opening the test files ([[testing#review]]). The claim is whatever the adapter put in the node's
`claim` ([[design/python#claims]]); a test without one is shown with "(no claim)".

**Exit codes.** Every command exits 0 when it ran, 1 when it ran and found something wrong (`check` found errors,
`show` was given an ID that does not exist, or a tracking command was refused), and 2 when it could not run
([[REQ-CMD-001]]). A command line that cannot be understood is one that could not run: Python's argument parser
stops with a message on standard error and code 2, which is what command-line tools usually do, so cairn leaves it
to the parser. The parts raise their own errors
(`ConfigError`, `RepositoryError`, `LockError`); [[src/cairn/cli.py::main]] and [[src/cairn/cli.py::_tracking]]
turn them into a message on standard error and code 2, so no part has to know about exit codes.

## Why it is built this way {#why}
explains: [[REQ-LNK-003]]

**Node IDs are paths, not module names.** Code IDs are the file path and qualified name
(`src/cairn/graph.py::Graph.suspects`). Dotted module paths were rejected because they mean different things in each
language; path plus qualified name works everywhere. The cost is that moving a file breaks its links, which is the
point: a loud break instead of a quiet one.

**One link syntax, read by shape.** A link is `[[target]]` in Markdown, docstrings and comments in every language, and
the kind of target is clear from its shape. Compatibility with any earlier link syntax is not a goal.

**Relations are inferred from where a link sits**, so most links need no `{relation}`; an explicit relation overrides
inference and should be rare.

**Two tiers: tracked links and references.** Only tracked links are fingerprinted and can become suspect; any other
link is checked for existence only. Tracking every passing mention in prose would bury real suspects in noise within a
week. A third, weaker tier ("worth a look") may be wanted later; the `warn` rule level covers part of it
([[plan#deferred]]).

**The unlinked-test check is in the graph**, at the end of building it, rather than in each adapter: the adapter knows
what a test is and how it is marked internal, but only the graph knows whether its links resolved to requirements.

## Traps {#traps}

- A link in a code anchor pointing at a doc or at other code is a reference, not an error. Only field and `Design:`
  lines say what they mean strongly enough for an impossible relation to be an error.
- Merged links keep the origin of the first written location. Code that needs "the end that acts" must call
  [[src/cairn/show.py::subject_of]], not read `origin`.

## Testing {#testing}

The graph is tested with several small files written in the test (`tests/parts/test_graph.py`,
`tests/parts/test_show.py`). Those on resolving targets, deciding relations, merging links and which end of a link acts
are design tests of the sections above; the rest are internal ([[testing#kinds]]). The requirement tests of links run
`cairn check` and `cairn show` on a real repository: `tests/requirements/test_link_targets.py` for syntax, targets
and links that lead nowhere, `tests/requirements/test_link_relations.py` for relations,
`tests/requirements/test_show_command.py` for what `cairn show` prints, and
`tests/requirements/test_kinds_of_test.py` for what the graph asks of tests. `tests/requirements/test_cli.py` runs
`cairn check` on cairn's own repository, as an internal test that keeps this repository passing its own check.
