# Editor and docs site

### Language server {#REQ-EDT-001}

Cairn's language server makes links clickable, shows a link's target on hover, reports broken and suspect links as
diagnostics, shows the requirements and tests linked to each anchor above it, goes to a link's target, lists everything
that links to a node, and offers clearing a suspect link as a code action.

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
