# Intended use

### What cairn is {#REQ-USE-001}

Withdrawn.

Note: No test can show it, so it is now the principle [[approach#what-cairn-is]] ([[decisions#principles]]).

### What cairn's outputs are not {#REQ-USE-002}

Withdrawn.

Note: No test can show it, so it is now the principle [[approach#not-quality-records]] ([[decisions#principles]]).

### Portable across repositories {#REQ-USE-003}

Withdrawn.

Note: No test can show it, so it is now the principle [[approach#portable]] ([[decisions#principles]]).

### Cairn tracks itself {#REQ-USE-004}

Cairn's own spec, docs, code and tests are linked with cairn, and cairn's checks pass on its own repository.

Note: From slice 1 onward.

### Plain vocabulary {#REQ-USE-005}

Cairn's commands, output and docs use *review* rather than *approval*, *link graph* rather than *traceability*, and the
relation name `tests` rather than *verifies*. Text from read-only sources keeps its own terms.

Note: Once [[REQ-LNK-013]] is built, this requirement refines the principle [[approach#not-quality-records]], which it
serves.
