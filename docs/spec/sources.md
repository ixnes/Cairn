# Sources

### Sources are declared in the config {#REQ-SRC-001}

Requirement items come from sources declared in `cairn.toml`. Each source has an ID, a path (a folder or a file,
relative to the repository root), a mode and an ID pattern (a regular expression that item IDs in the source match in
full).

### Source modes {#REQ-SRC-002}

A source's mode is `read-only` or `editable`. Items in either mode can be the target of any link. Only items in an
editable source can be changed in the repository.

### Read-only sources are not edited in place {#REQ-SRC-003}

Cairn reports an error when the content of a read-only source differs from its last recorded import, unless the change
is recorded as a new import.

Note: How items get from a QMS or another requirements tool into the repository is out of scope; an importer
writes Markdown in the item format.

### Items belong to exactly one source {#REQ-SRC-004}

An item belongs to the source whose path contains its file. Cairn reports an error for a heading with an explicit ID in
a source file that does not match the source's pattern, for an ID used by more than one item, and for source paths that
overlap.

### Sources can require a link {#REQ-SRC-005}

A source can require that each of its items has a link of a given relation to an item of another given source. Cairn
reports each item that lacks it.

Note: Example: every item in `dev` refines an item in `srs`.
