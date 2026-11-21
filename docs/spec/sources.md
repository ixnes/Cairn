# Sources

### Sources are declared in the config {#REQ-SRC-001}

Requirements come from sources declared in `cairn.toml`. Each source has an ID, a path (a folder or a file, relative to
the repository root), a mode and an ID pattern (a regular expression that requirement IDs in the source match in full).

### Source modes {#REQ-SRC-002}

A source's mode is `read-only` or `editable`. Requirements in either mode can be the target of any link. Only
requirements in an editable source can be changed in the repository.

### Read-only sources are not edited in place {#REQ-SRC-003}

Cairn reports an error when the content of a read-only source differs from its last recorded import, unless the change
is recorded as a new import.

Note: How requirements get from a QMS or another requirements tool into the repository is out of scope; an importer
writes Markdown in the requirement format.

### Requirements belong to exactly one source {#REQ-SRC-004}

A requirement belongs to the source whose path contains its file. Cairn reports an error for a heading with an explicit
ID in a source file that does not match the source's pattern, for an ID used by more than one requirement, and for
source paths that overlap.

### Sources can require a link {#REQ-SRC-005}

A source can require that each of its requirements has a link of a given relation to a requirement of another given
source. Cairn reports each requirement that lacks it.

Note: Example: every requirement in `dev` refines a requirement in `srs`.

### Foreign sources {#REQ-SRC-006}

A source can be declared foreign. A foreign source holds requirements of another component, copied into the repository
at a recorded revision, for reference. It is read-only. Nothing in the repository implements, tests or refines a
foreign requirement: such a link to one is an error. A requirement of the repository depends on a foreign requirement
through `relies-on` ([[REQ-LNK-012]]). Foreign requirements are never reported as gaps ([[REQ-QRY-017]]).
