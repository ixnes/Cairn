# Evals

### Eval harness {#REQ-EVL-001}

An eval harness runs a set of tasks with a coding agent and records, for each run, whether the task succeeded, the
number of tool calls, the tokens used and the errors.

### Baseline {#REQ-EVL-002}

Every task is run with cairn's tools and without them (search and file reading only), so the results show the
difference cairn makes.

### Corpora are never modified {#REQ-EVL-003}

The harness copies each corpus to a temporary folder and runs there. It converts links from other syntaxes on the copy.
The original corpus is never modified.

### Repeatable per model {#REQ-EVL-004}

A run records the agent and model used, and the same task set can be re-run on another model and compared.
