# The query layer

How cairn will answer questions about the links for coding agents and people: `brief`, `links`, `find`, the MCP server
and the hooks. **Not built yet**: this page holds the design agreed before any code, so that slice 3 starts from it
([[plan]]). The requirements are in [[spec/queries]] and [[spec/evals]]. `cairn show`, `cairn diff` and the tracking
commands are built and are described in [[design/graph#commands]], [[design/diff]] and [[design/tracking]].

## The story {#story}

An agent about to change some code asks cairn what governs it. `cairn brief src/cairn/graph.py:120` answers with the
requirements linked to the anchors around that line, their statements, the requirements they refine, the doc sections
that explain them, the tests linked to them with their claims, and any open suspects. The agent follows the IDs in the
answer with `links` or `show` instead of grepping and reading unrelated files. Before an edit, a hook pushes a short
`brief` for the lines being edited; before the agent ends its turn, a hook reports the suspects it caused.

The same commands are defined once, in a command registry, and the CLI, the MCP server and the language server are
generated from it ([[architecture#python-core]]).

## How the code will meet its requirements {#how}

### Shaped for agents {#agents}
explains: [[REQ-QRY-003]], [[REQ-QRY-004]], [[REQ-QRY-005]], [[REQ-QRY-007]]

Following current practice for agent tools:

- a few task-shaped tools rather than one per operation;
- output in readable IDs the agent can pass straight back;
- a `detail` level (`concise`, `normal`, `full`) rather than token budgets, which models choose poorly;
- truncation that says how to get the rest;
- errors that suggest the right ID;
- results that are always current;
- tool descriptions treated as prompts, and tested.

### Empty results say why {#empty}
explains: [[REQ-QRY-006]]

If code has no links, an agent will read "nothing returned" as "nothing governs this code". Cairn distinguishes "not
linked" from "no intent", says how much of the file or folder is linked at all, and points at doc pages that mention
the code without linking it.

### Pushed context is short {#hooks}
explains: [[REQ-QRY-015]]

The pre-edit hook injects context the agent did not ask for, and irrelevant context makes agents worse. Pushed context
uses the `concise` level, the innermost anchors only, and at most once per anchor per session; pulled context can be
complete. Hooks are per-agent adapters on top; MCP, the CLI and `cairn guide` are the portable floor.

### Tools {#tools}
explains: [[REQ-QRY-001]], [[REQ-QRY-002]], [[REQ-QRY-013]]

MCP exposes six tools (`cairn_brief`, `cairn_links`, `cairn_find`, `cairn_impact`, `cairn_status`, `cairn_clear`).
The CLI keeps finer-grained commands for people and scripts. All are generated from one command registry, whose
docstrings are the tool descriptions and the text of `cairn guide`.

## Why it is designed this way {#why}

Eleven overlapping commands were first proposed for agents. Overlap makes a model hesitate over which tool to use, so
the MCP set was consolidated to six.

The command registry was first planned for the suspects slice, whose `status`, `explain`, `clear` and `impact` would be
its first commands. It moved to slice 3 ([[plan#order]]): it exists to generate several frontends from one definition,
and the MCP server is the first second frontend. Until then the CLI and the review panel call the same core functions.

## Evals {#evals}
explains: [[REQ-EVL-001]], [[REQ-EVL-002]], [[REQ-EVL-003]], [[REQ-EVL-004]]

Whether `brief` beats grep and file reading is a hypothesis. An eval harness runs realistic tasks with and without
cairn's tools and records task success, tool calls, tokens and errors against a grep-only baseline. It is re-run on
each new model, which is how cairn stays useful as models change. An opt-in query log ([[REQ-QRY-014]]) records what
agents call, so evidence from real use accumulates in the meantime.

A fair eval needs three things that are real work:

- a **linking pass** on a corpus (requirements and links added by an agent and a person), measured as part of the
  result, because that is what adopting cairn on an existing codebase costs;
- **tasks with an answer nobody on the project wrote**, replayed from the corpus's real history (check out the commit
  before a merged fix, give the agent the issue, judge by the fix's own tests), with links made before the tasks are
  chosen so they cannot point at the answers;
- **three arms**: the original repository with search only, the linked repository with search only, and the linked
  repository with cairn's tools. The first comparison measures the links, the second measures the query layer.

The harness copies a corpus to a temporary folder, converts it there, and never modifies the original.

**Why it waits.** The documentation system is worth having even if the query layer saves agents nothing, so the eval
is deferred ([[plan#evals]]) until cairn's own repository is large enough to be a useful first corpus.

Rejected, in turn:

- **A private project as the larger corpus.** Public projects replaced it, so anyone can reproduce a run and nothing
  private enters this repository.
- **Three public Python projects** (attrs, packaging, pydantic), converting their existing cross-references to cairn
  links. Converting cross-references only produces references from docs to code: no requirements, no `implements` or
  `tests` links, nothing that can become suspect. And links we add to someone else's code measure our linking more than
  cairn. The candidate list was removed by the owner.

Cairn's own repository is not ideal (it is small, and its links were written by the people building the tool), but it
is the only corpus with real links. External corpora wait until cairn is adopted in a project that links its own code.

## Traps {#traps}

- An empty answer is the most misleading output an agent can get ([[#empty]]).
- Token budgets look precise but models choose them poorly; detail levels are the knob.
