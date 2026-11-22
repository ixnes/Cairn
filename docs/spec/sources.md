# Sources

### Sources are declared in the config {#REQ-SRC-001}

Requirements come from sources declared in `cairn.toml`. Cairn uses the nearest `cairn.toml` at or above the folder it
runs in. When there is none, or it is not valid TOML, cairn stops and says why. A `cairn.toml` whose content cannot be
used, as the requirements below say, also stops cairn, with a message naming what is wrong.

#### Source ID {#REQ-SRC-007}
refines: [[REQ-SRC-001]]

Each `[[source]]` has an `id`. A source without one, or with the same `id` as another source, is refused.

#### Source path {#REQ-SRC-008}
refines: [[REQ-SRC-001]]

Each `[[source]]` has a `path`: a folder or a file, relative to the folder that holds `cairn.toml`. Every file under it
belongs to the source. A source without a `path`, or whose path does not exist, is refused.

#### Source mode {#REQ-SRC-002}
refines: [[REQ-SRC-001]]

Each `[[source]]` has a `mode`: `read-only` or `editable`. A source without a mode, or with any other, is refused.

#### Source ID pattern {#REQ-SRC-010}
refines: [[REQ-SRC-001]]

Each `[[source]]` has an `id_pattern`: a regular expression that the IDs of the requirements in the source match in
full. A source without one, or whose pattern is not a valid regular expression, is refused.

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
