# Requirement and doc format

## Requirements

### A requirement is a heading with an ID {#REQ-FMT-001}

A requirement is a Markdown heading, of any level, in a file of a source, with an explicit ID written `{#ID}` at the end
of the heading line. The text before the ID is the requirement's title.

### Field lines {#REQ-FMT-002}

Lines of the form `key: value` directly under a heading, up to the first blank line, are fields. The known keys on a
requirement are `refines`, `relies-on`, `revision`, `tags`, `tested-by` and `withdrawn`. Cairn keeps unknown keys, shows
them, and warns that they have no effect.

### Withdrawing a requirement {#REQ-FMT-013}

A requirement is withdrawn by a `withdrawn:` field that says why, and where its intent went if it went anywhere. Its
heading, ID and statement stay as they were, so links to it keep resolving and its ID is never used again.

### The statement {#REQ-FMT-003}

A requirement's statement is its content after the field lines up to its first note or the next heading, whichever comes
first. Lists, tables and code blocks in that range are part of the statement.

### Notes {#REQ-FMT-004}

A paragraph that starts with `Note:` begins the requirement's notes, which run to the next heading. Notes are shown with
the requirement and are not part of the statement.

### Headings without IDs group requirements {#REQ-FMT-005}

A heading without an explicit ID in a source file groups the requirements under it. It is not a node.

### Nested requirements are separate {#REQ-FMT-006}

A requirement heading nested under another requirement is its own node. The parent's statement does not include it, and
nesting does not create a link between them.

### Declared testing {#REQ-FMT-010}

A requirement can have a `tested-by:` field that says how it is tested other than by tests in this repository: a
link, a URL or a sentence, for example `tested-by: by hand: [[procedures/alarm-audibility]]` or
`tested-by: not tested: needs hardware we do not have`. Links in it are checked as references. A requirement can have
both linked tests and a `tested-by:` field.

## Doc sections

### Every other heading is a doc section {#REQ-FMT-007}

Every heading in a Markdown file under the docs root that is not in a source is a doc section. Its anchor is its
explicit ID when it has one, and otherwise the slug MkDocs would generate. A doc section's body runs to the next heading
of the same or a higher level, without its field lines.

### Doc sections use the same fields {#REQ-FMT-008}

Field lines under a doc section heading follow [[REQ-FMT-002]], except that the known keys on a doc section are
`explains`, `kind` and `tags`. `explains:` lists the requirements, doc sections or code that the section explains.

### Principles {#REQ-FMT-011}

A doc section with the field `kind: principle` is a principle: intent the owner holds that no test can show. A
principle needs no links. Nothing implements or tests a principle, and it is never reported as a gap
([[REQ-QRY-017]]).

## Rendering

### Files render in MkDocs {#REQ-FMT-009}

Requirement and doc files are valid Markdown that MkDocs renders with the `attr_list` extension. With the cairn MkDocs
plugin, links render as links, field lines render as a compact strip under the heading, notes render as muted text, and
requirements from read-only sources are marked as imported, with their revision.

### Withdrawn requirements render apart {#REQ-FMT-012}
refines: [[REQ-FMT-009]]

With the cairn MkDocs plugin, a withdrawn requirement (one with a `withdrawn:` field, [[REQ-FMT-013]]) is not rendered
among the page's current requirements but at the end of the page, in a collapsed section of withdrawn requirements,
each with its reason and its statement as it was. Its anchor still works, so links to it from change pages and
elsewhere still lead to it.
