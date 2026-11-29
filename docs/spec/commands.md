# The command line

### When cairn cannot run {#REQ-CMD-001}

When a command cannot do what it was asked because something it needs is missing or cannot be used, cairn says what is
wrong on standard error, naming what is at fault, and exits with code 2. It uses code 2 for nothing else, so a script or
CI job can tell a run that failed from one that completed, whatever that run found. That is the case when:

- the command line cannot be understood: it names a command cairn does not have, leaves out an argument the command
  needs, or gives an argument a value it does not take;
- there is no `cairn.toml` at or above the folder cairn runs in, it is not valid TOML, or a requirement on sources
  refuses what it declares ([[REQ-SRC-001]]);
- git cannot be run, or the folder is not in a git repository;
- `cairn.lock` cannot be read;
- a revision given to `diff` does not exist.

Note: Specific cases can be refined into their own requirements if their tests grow heavy. Exit code 2 for a
command line that cannot be understood is what command-line tools usually do.
