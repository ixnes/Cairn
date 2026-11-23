# Plan

The order cairn is built in. Each slice ends in something usable, and cairn tracks its own spec from slice 1 ([[#slices]]
says why).

| Slice | Delivers | Usable as | Requirements |
|---|---|---|---|
| 0. Spec and skeleton | Decisions, spec, architecture, this plan, `cairn.toml`, `AGENTS.md`, uv project | The intent the build starts from | (none built) |
| 1. Links that resolve | Config, Markdown reader, Python adapter, link graph, `cairn check`, `cairn show` | Cairn checks its own links | `REQ-SRC-001`, `002`, `004`, `007`–`010`, `REQ-FMT-001`–`008`, `REQ-LNK-001`–`011`, `016`–`019`, `REQ-ANC-001`, `002`, `004` |
| 1b. Editor basics | Language server with go to definition, hover, references, diagnostics and link completion; a thin VS Code client; `cairn diff` | Follow links in the editor, and see what intent changed between revisions | `REQ-EDT-001`, `002`, `007`–`011`, `REQ-QRY-020`, `021` |
| 2a. Suspects and review | Fingerprints, lock file, snapshots, rules, link-set events; CLI commands `status`, `explain`, `impact`, `clear`, `review`, `accept`, `reject` | Drift detection, and reviewing every link from the command line | `REQ-FP-001`–`004`, `REQ-LCK-001`–`003`, `REQ-RUL`, `REQ-LST`, `REQ-CLR`, `REQ-QRY-011`, `012` |
| 2b. Review panel | A review view in VS Code: what waits for review, grouped by cause; VS Code's diff; accept and reject | Reviewing in the editor | `REQ-EDT-003` |
| 2c. Approach additions | `tested-by:` and gaps, principles, foreign sources and `relies-on`, edits to read-only sources, required links | Declared limits, principles and other repositories' requirements | `REQ-FP-005`, `REQ-LCK-004`, `REQ-QRY-017`, `REQ-SRC-003`, `005`, `006`, `REQ-LNK-012`, `013`, `REQ-FMT-010`, `011` and the new field keys in `002` and `008` |
| 3. Queries | `brief`, `links`, `find`; MCP server (which also exposes the suspect commands); detail levels; query log | Agents follow links instead of grepping; usage is logged | `REQ-QRY-001`–`010`, `013`, `014`, `019` |
| 4. Editor | The rest of the language server, MkDocs plugin | Suspects in the editor and a rendered site | `REQ-EDT-004`, `006`, `012`–`014`, `REQ-FMT-009`, `012` |
| 5. Agent delivery and review | Hooks (the review panel moved to slice 2b) | The full loop | `REQ-QRY-015` |
| 6+. Breadth | More language adapters, regions, the hard cases | Portability | `REQ-ANC-003`, `REQ-EDT-005` |
| Later. Evals | Linking pass on a corpus, tasks from real history, three-arm harness | Evidence on whether links and the query layer save agents tokens | `REQ-EVL` |

## Slice 1b: editor basics {#slice-1b}

Moved ahead of slice 2 by the owner: after the approach work, keeping track of changes had become hard without tools.
Following links and seeing what changed is most of what the tooling is for, and the core already has what these
features need.

**In:** a language server (`cairn lsp`, pygls) that goes to a link's target, shows the target on hover, lists what
links to a node, reports `cairn check`'s findings as diagnostics, and completes links as they are typed; a VS Code
client that starts it and holds no link logic; `cairn diff <revision>`, which lists what changed in intent since a
revision.

**Out:** suspects in the editor, the summaries above each anchor and the clearing action (they need slice 2); claims in
hover (they come with the test rework); the review panel; other editors' clients, though any LSP client can start
`cairn lsp`.

## The order after slice 1b {#order}

Set by the owner, who needs to review the whole repository and wants the tools for it first:

1. Slice 2a, suspects and review from the command line.
2. Slice 2b, the review panel, moved up from slice 5.
3. A quick check by the owner that review works the way they want.
4. The docs restructure ([[#docs-restructure]]) and the test rework ([[#tests-as-claims]]).
5. The owner's systematic review of the repository, with the panel.
6. Slice 2c, then slice 3.

The command registry ([[REQ-QRY-001]]) moves to slice 3: it exists to generate several frontends from one definition,
and the MCP server in slice 3 is the first second frontend. Until then the CLI and the review panel call the same core
functions.

## Before slice 2: walk through snapshots {#before-slice-2}

Before any suspects code is written, write `docs/design/tracking.md`, then go through it with the owner, who has asked
for it, starting from the snapshot design ([[REQ-LCK-003]], [[REQ-CLR-005]], [[design/tracking#clearance]]): what a snapshot
is, when it is written, how the reviewer's diff is built from it, and why it replaces recording commits. The design may
change as a result.

## After slice 2b: tests as claims {#tests-as-claims}

**Done** on the `docs-and-tests` branch ([[changes/docs-and-tests]]).

Moved after slice 2b by the owner, so suspect tracking and review come first ([[#order]]). Tests written in slice 2
already follow [[testing]]. Then rework the older tests to it: every test's docstring starts with its claim in a
paragraph of its own, each test makes one claim, a test that checks several behaviors is split, and a test that links no
requirement either gets one or is marked internal ([[REQ-LNK-015]]). The tests for exit codes, non-UTF-8 files and a
missing git link no requirement today and are marked internal: those details become requirements only if something comes
to rely on them. Rewording a claim to say what an existing test already enforces is not an intent change; a claim that
turns out to enforce something nobody decided is flagged.

This work also builds [[REQ-LNK-014]] and [[REQ-LNK-015]], so `cairn check` holds every reworked test to them, and the
`cairn show` part of [[REQ-QRY-016]] and its Python refinement [[REQ-QRY-018]]: `cairn show` lists each linked test's
claim, so the reworked tests can be reviewed that way. The rest of [[REQ-QRY-016]] arrives with `brief` (slice 3) and
the docs site and editor (slice 4).

## Slice 1: links that resolve {#slice-1}

**In:**

- `cairn.toml`: docs root and sources (mode and ID pattern); `cairn check` reports overlapping sources.
- Markdown reader: headings, explicit IDs, field lines, statements, notes, links in prose; requirements and doc
  sections.
- Python adapter on tree-sitter: modules, classes, functions and methods; links in comments and docstrings; attaching
  links to module and symbol anchors; identifying pytest tests.
- Link graph: resolving targets of every kind, inferring relations, explicit relations, merging links written twice.
- `cairn check`: broken links with suggestions, duplicate IDs, IDs that do not match their source, unknown fields and
  relations.
- `cairn show <id>`: one node and its links.
- Tests for all of it, linked to the requirements they test, and cairn's own repository passing `cairn check`.
- Tooling for [[style]]: Ruff (format and lint) and a type checker, run with uv.

**Out:** fingerprints and everything about suspects, regions, other languages, the index cache (files are read on
every run), MCP, the language server, the MkDocs plugin, hooks.

## After slice 2b: docs restructure {#docs-restructure}

**Done** on the `docs-and-tests` branch ([[changes/docs-and-tests]]), the four requirement splits included, each
accepted or reshaped by the owner.

Agreed with the owner during slice 1b and put off until after slice 2b ([[#order]]). In its own branch, before the
test rework:

- **Remove `docs/decisions.md`.** It has grown large and repeats the change pages, design docs and requirements. Its
  entries move where they belong: the problem, the approach and principles to [[approach]]; per-part decisions to the
  design pages; fingerprints, link-set events, rules and clearance to a new `design/tracking.md`; the query layer and
  evals to a new `design/queries.md` and this plan; the name, Python and tree-sitter to [[architecture]]; CI, slicing
  and what is deferred to this plan. Every link to it is re-pointed.
- **Reshape the design pages**: the story; how the code meets its requirements (one section per group, with
  `explains:`); why it is built this way, with rejected alternatives; traps; testing, where the strategy adds something.
  Requirements stay the primary intent; a fact may be in a requirement and a design page when one links the other.
- **Add the other doc layers**: `docs/traces/` (what happens, hop by hop, when `cairn check`, `cairn show`, `cairn diff`
  and a hover run), `docs/guide/` (writing requirements and links, `cairn.toml`, the commands, the editor;
  [[guide/requirements]] moves there) and `docs/how-to/` (add a requirement, review a branch, add a language adapter). The
  generated reference waits for the docs site (slice 4).
- **Check docstrings**: every public module, class and function has one (ruff's pydocstyle rules, Google convention).
  Checking `Design:` lines and test claims comes with the test rework.
- **Split the largest requirements** by [[guide/requirements]], starting with [[REQ-EDT-001]], then [[REQ-QRY-020]],
  [[REQ-SRC-001]] and [[REQ-LNK-007]]. Each split is an intent change for the owner to accept.

Not adopted: `Used by:` and `Uses:` lines in module docstrings (find references in the editor covers them).

## Why slices, in this order {#slices}

Each slice ends in something usable, so the owner can use and review it before the next one starts, and cairn tracks
its own spec from slice 1, so every later slice is built under the links it checks.

Queries first came before suspects, to test the riskiest assumption (that the query layer saves agents tokens) early,
while suspect links are proven ground (Doorstop has done fingerprinted links for years). **Reversed:** with the eval
deferred ([[#evals]]) nothing in the query slice tests that assumption, and suspect tracking is the core of the
documentation system, worth having whether or not the query layer pays off. So suspects come second and queries third.
The order after slice 1b was then set by the owner ([[#order]]).

## Evals, deferred {#evals}

The eval is not scheduled. It will run on cairn's own repository once development is far enough along to give it some
size; external corpora wait until cairn is adopted in a project that links its own code. The shape the eval will take,
and why it waits, are in [[design/queries#evals]].

## Deferred {#deferred}

Not scheduled in any slice, and not designed in detail yet:

- **Requirement IDs that cannot collide.** Today only an ID used twice in one tree is caught (`cairn check`,
  [[REQ-SRC-004]]); agents pick the next number by reading the spec, nothing stops a deleted ID from being reused, and
  two branches that each add the same next number collide only when merged. The owner's idea: agents give a new
  requirement a **provisional ID** that cannot collide (the area and a short random tag, such as `REQ-LNK-~7f3a`, fixed
  when the requirement is written; not its fingerprint, which changes as it is edited), and the tool **numbers them**
  when it is time for readable names, such as on merge, rewriting every link (Markdown, docstrings, change pages,
  `cairn.lock`). Merges are serial, so numbering never races. Related: `cairn check` could refuse an ID that
  `cairn.lock` shows once meant something else.
- **CI.** Nothing in the design depends on it. Review state is plain data, so a CI step or a code-host bot can be added
  later without redesign.
- **Import from a QMS or another requirements tool.** Cairn reads requirements as Markdown; an importer writes them
  ([[design/reading#why]]).
- **Tests in frameworks other than pytest**: how they are identified and linked (markers, annotations, comments).
- **Whether the change page becomes part of cairn** or stays a convention it supports. Branches keep one by hand.
- **A weaker "worth a look" tier** of links, beyond what the `warn` rule level covers ([[design/graph#why]]).
- **The hard cases of anchors** in other languages, beyond the judgement calls in [[how-to/add-a-language-adapter]].

