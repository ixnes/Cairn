# The commands

Every command is run as `uv run cairn <command>` in cairn's own repository, or `cairn <command>` where cairn is
installed. `--root <folder>` runs it for another folder. Exit codes: 0 when there is nothing to report as an error, 1
when there is, 2 when cairn cannot run (a command line it cannot understand, no `cairn.toml`, not a git repository;
[[REQ-CMD-001]]).

## Checking links {#links}

| Command | What it does |
|---|---|
| `cairn check` | Reads every file, reports every broken link, impossible relation, ID used twice, unknown field and unlinked test, and exits with 1 if any is an error ([[traces/check]]) |
| `cairn show <id>` | Describes one node: what and where it is, its text, its links read from its side, the claim of each linked test, and what refers to it ([[traces/show]]) |
| `cairn diff <revision>` | Lists what changed in intent since a git revision: requirements, pages, sections and tests, then tracked links ([[traces/diff]]) |

`cairn show` is the way into a review: `cairn show REQ-LNK-007` lists the design section that explains the requirement,
the code that implements it, and the claims of its tests.

## Tracking and review {#tracking}

A link is named by its two ends, in either order, with `--relation` when two links join the same nodes.

| Command | What it does |
|---|---|
| `cairn status` | Lists the links that wait: those that need a clearance, then those ready for review, each grouped by cause |
| `cairn explain <a> <b>` | Says why a link waits: which end changed, from which fingerprint to which, and the rule that fired |
| `cairn impact <id>` | Lists the links a change to a node would make suspect or warned |
| `cairn clear <a> <b> --kind <kind> --reason "<reason>"` | Clears a suspect link or a removed or moved link: `updated`, `no-impact` or `deferred`, with a reason of more than one word |
| `cairn review [--cause <id>]` | Shows what is ready for review, grouped by cause, with each cause's change once |
| `cairn accept <a> <b>` or `cairn accept --cause <id>` | Accepts one link, or every ready link under a cause, with your git identity |
| `cairn reject <a> <b> --note "<note>"` | Rejects a link's clearance; the link needs a new one. The note is required: it says what is wrong |

How these fit together is in [[design/tracking#story]]; a whole review is in [[how-to/review-a-branch]].

## The editor {#editor}

`cairn lsp` runs the language server over stdin and stdout; the editor starts it ([[guide/editor]]).
