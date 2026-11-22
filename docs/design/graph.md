# The link graph

How cairn turns what the readers found ([[design/reading]], [[design/python]]) into one graph of nodes and links:
every target resolved, every relation decided, every problem found. `cairn check`, `cairn show`, the language server
and `cairn diff` all start from this graph.

## The story {#story}

[[src/cairn/graph.py::build_graph]] takes every parsed file. It first collects all the nodes, reporting an ID used twice
([[#findings]]). Then, for each written link, it **resolves** the target text to a node ([[#resolving]]): a link that
resolves to nothing is a broken link, reported with suggestions. For a link that resolves, it **decides the relation**
([[#relations]]): either one of the four tracked relations, or none, which makes it a reference. Tracked links written
at both ends are **merged** into one ([[#merging]]). The result is a [[src/cairn/graph.py::Graph]]: nodes by ID, tracked
links, references and findings, plus the resolver, kept so the editor can resolve a link under the cursor later.

## Node IDs and kinds {#ids}
explains: [[REQ-LNK-002]]

| Kind | ID | From |
|---|---|---|
| requirement | its declared ID, `REQ-LNK-001` | a heading with an ID in a source file |
| page | its path under the docs root without `.md`, `spec/links` | a Markdown file under the docs root |
| section | page and anchor, `decisions#links` | any other heading on a page |
| module | its path, `src/cairn/graph.py` | a code file |
| symbol | path and qualified name, `src/cairn/graph.py::Graph.resolve` | a class, function or method |

A test is a symbol marked as a test, not a kind of its own. A link's target text is read by its shape: an ID that
matches a source pattern is a requirement, text with `::` or ending in `.py` is code, `#anchor` is a section of the
same page, and anything else is a page or `page#anchor`.

## Resolving a target {#resolving}
explains: [[REQ-LNK-004]]

The resolver (`_Resolver` in [[src/cairn/graph.py]]) turns target text into a node ID by its shape: requirement and
code IDs are looked up directly; `page#anchor` goes through the page's anchors, so an anchor can be an explicit ID or a
slug ([[design/reading#slugs]]); `#anchor` uses the page the link is written on. A target that resolves to nothing is a
**broken link**, and the finding suggests the closest existing IDs of the same shape, using Python's `difflib`. Text
that has no clear shape could be a mistyped requirement ID as easily as a page, so both are offered.

[[src/cairn/graph.py::Graph.resolve]] exposes the same resolution for one target at a time, which the editor uses.

## Deciding the relation {#relations}
explains: [[REQ-LNK-005]], [[REQ-LNK-006]], [[REQ-LNK-007]], [[REQ-LNK-008]]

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

## Merging links written twice {#merging}
explains: [[REQ-LNK-010]]

The same link is often written at both ends: a module's `Design:` line names a section, and that section's `explains:`
line names the module. The graph keys tracked links by their two ends (in sorted order) and relation, so the second
written link adds its location to the first instead of making a second link. A link therefore has one or more
locations, and the editor's find references lists all of them.

## Findings {#findings}
explains: [[REQ-SRC-004]]

Findings are errors or warnings with a location. The readers report some (unknown fields, IDs that do not match their
source, files that are not UTF-8); the graph adds broken links, IDs used twice, unknown or impossible relations. Errors
make `cairn check` exit with 1; warnings never do.

## Anchors at a line {#anchors-at}
explains: [[REQ-ANC-004]]

[[src/cairn/graph.py::Graph.anchors_at]] returns the code anchors whose lines include a given line, innermost first: the
method, then its class, then the module. Their links are the intent that governs that line. No command uses it yet;
suspects and `brief` will.

## cairn check and cairn show {#commands}

`cairn check` builds the graph and prints every finding, then a summary line. `cairn show <id>` prints one node: its
kind and location, its title, fields, text and notes, then its links read from its own side. Reading from the node's
side needs to know which end of a link acts: the code implements, the test tests, the refining requirement refines,
the doc explains. [[src/cairn/show.py::subject_of]] decides that, and the node gets an active label ("implements") or
a passive one ("implemented by"). Hover in the editor uses the same labels ([[design/editor#definition]]).

## Where to start reading the code {#code}

- [[src/cairn/graph.py::build_graph]], then `_add_written_link`: one link's whole path through the graph.
- `_Resolver` and `_can_hold` in [[src/cairn/graph.py]]: the rules above, as code.
- [[src/cairn/show.py]]: reading links from one side.
