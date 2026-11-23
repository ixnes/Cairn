# Intended use

### What cairn is {#REQ-USE-001}
withdrawn: No test can show it; it is now a principle.

Cairn is a development aid. It links requirements, documentation, code and tests in a repository, reports links
that may no longer hold, and answers questions about the links for people and coding agents.

Note: It is now the principle [[approach#what-cairn-is]] ([[approach#principles]]).

### What cairn's outputs are not {#REQ-USE-002}
withdrawn: No test can show it; it is now a principle.

Cairn's outputs (the lock file, clearances, review records, reports and query results) are records of developer review.
They are not quality records, and they do not replace code review, design verification or any other quality process.

Note: It is now the principle [[approach#not-quality-records]] ([[approach#principles]]).

### Portable across repositories {#REQ-USE-003}
withdrawn: No test can show it; it is now a principle.

Cairn works in any git repository. It does not depend on the project's build system or documentation generator, and it
supports a project's languages through language adapters.

Note: It is now the principle [[approach#portable]] ([[approach#principles]]).

### Cairn tracks itself {#REQ-USE-004}
withdrawn: It is how cairn's own repository is developed, not anything cairn does for its users; it is now a practice.

Cairn's own spec, docs, code and tests are linked with cairn, and cairn's checks pass on its own repository.

Note: No design verification would check it. `AGENTS.md` says to run `cairn check` before committing, [[plan#slices]]
says cairn tracks itself from slice 1, and an internal test keeps the repository passing its own check.

### Plain vocabulary {#REQ-USE-005}
withdrawn: It is a writing rule, not behavior that a test or verification step could check; it is now a style rule.

Cairn's commands, output and docs use *review* rather than *approval*, *link graph* rather than *traceability*, and the
relation name `tests` rather than *verifies*. Text from read-only sources keeps its own terms.

Note: The vocabulary is now a rule in [[style#vocabulary]], with its reason in [[approach#vocabulary]]. The relation
name `tests` is fixed by [[REQ-LNK-005]].
