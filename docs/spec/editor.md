# Editor and docs site

### Language server {#REQ-EDT-001}

Cairn's link features are available in any editor with an LSP client, through cairn's language server (`cairn lsp`).

#### Go to a link's target {#REQ-EDT-008}
refines: [[REQ-EDT-001]]

Go to definition on a link opens the place its target is defined, so a link can be followed with a click.

#### Hover shows a link's target {#REQ-EDT-009}
refines: [[REQ-EDT-001]]

Hovering over a link shows its target's ID, kind, title and text, and the target's links.

#### Find references {#REQ-EDT-010}
refines: [[REQ-EDT-001]]

Find references on a link, or on a node, lists every place that links to the node.

#### Broken links are diagnostics {#REQ-EDT-011}
refines: [[REQ-EDT-001]]

`cairn check`'s findings are shown as diagnostics in the files they are in, and follow unsaved edits. A finding about one
link covers that link, not the rest of its line.

#### Suspect links are diagnostics {#REQ-EDT-012}
refines: [[REQ-EDT-001]]

A suspect or warned link is shown as a diagnostic where it is written.

#### Linked requirements and tests above each anchor {#REQ-EDT-013}
refines: [[REQ-EDT-001]]

Above each code anchor, the editor shows the requirements it is linked to and the tests linked to them.

#### Clearing from the editor {#REQ-EDT-014}
refines: [[REQ-EDT-001]]

A suspect link can be cleared from the editor, as a code action on its diagnostic.

### VS Code client {#REQ-EDT-002}

The VS Code extension starts cairn's language server and passes its features to the editor. It contains no link logic
of its own.

### Link completion {#REQ-EDT-007}

While a link is being typed, after `[[`, the language server offers the IDs that begin with what has been typed:
requirements, doc pages and sections, and code nodes, each with its title.

### Review panel {#REQ-EDT-003}

The VS Code extension has a review panel that lists pending clearances grouped by cause, shows each one's difference and
reason, and records an accept or reject verdict.

### MkDocs plugin {#REQ-EDT-004}

Cairn's MkDocs plugin renders links, field lines and notes as [[REQ-FMT-009]] describes, and lists under each
requirement and doc section the code and tests linked to it, with their status.

### Region markers without typing `§` {#REQ-EDT-005}

The VS Code extension inserts region markers for the user: a command, and a completion triggered by typing `region`,
each insert a start marker with a title placeholder and a matching end marker in the file's comment syntax, around the
selection if there is one.

Note: `§` is on few keyboards.

### Several repositories in one workspace {#REQ-EDT-006}

When several repositories that use cairn are open in one editor workspace, each is checked against its own config, lock
file and reviews, and a link to a foreign requirement ([[REQ-SRC-006]]) can be followed to the original when the
repository it was copied from is open.
