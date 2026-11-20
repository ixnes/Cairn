# Intended use

### What cairn is {#REQ-USE-001}

Cairn is a development aid. It links requirements, documentation, code and tests in a repository, reports links
that may no longer hold, and answers questions about the links for people and coding agents.

### What cairn's outputs are not {#REQ-USE-002}

Cairn's outputs (the lock file, clearances, review records, reports and query results) are records of developer review.
They are not quality records, and they do not replace code review, design verification or any other quality process.

Note: Changing this requirement changes what cairn is for. It is an intent change and must be decided on purpose.

### Portable across repositories {#REQ-USE-003}

Cairn works in any git repository. It does not depend on the project's build system or documentation generator, and it
supports a project's languages through language adapters.

### Cairn tracks itself {#REQ-USE-004}

Cairn's own spec, docs, code and tests are linked with cairn, and cairn's checks pass on its own repository.

Note: From slice 1 onward.

### Plain vocabulary {#REQ-USE-005}

Cairn's commands, output and docs use *review* rather than *approval*, *link graph* rather than *traceability*, and the
relation name `tests` rather than *verifies*. Text from read-only sources keeps its own terms.
