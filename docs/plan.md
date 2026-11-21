# Plan

The order cairn is built in. Each slice ends in something usable, and cairn tracks its own spec from slice 1. The
reasons for the order are in [[decisions#slices]].

| Slice | Delivers | Usable as | Requirements |
|---|---|---|---|
| 0. Spec and skeleton | Decisions, spec, architecture, this plan, `cairn.toml`, `AGENTS.md`, uv project | The intent the build starts from | (none built) |
| 1. Links that resolve | Config, Markdown reader, Python adapter, link graph, `cairn check`, `cairn show` | Cairn checks its own links | `REQ-SRC-001`, `002`, `004`, `REQ-FMT-001`–`008`, `REQ-LNK`, `REQ-ANC-001`, `002`, `004` |
| 2. Suspects | Fingerprints, lock file, snapshots, rules, link-set events; the command registry with CLI commands `status`, `explain`, `clear`, `impact` | Drift detection | `REQ-FP`, `REQ-LCK`, `REQ-RUL`, `REQ-LST`, `REQ-CLR-001`–`003`, `REQ-QRY-001`, `011`, `012`, `REQ-SRC-003`, `005` |
| 3. Queries | `brief`, `links`, `find`; MCP server (which also exposes the suspect commands); detail levels; query log | Agents follow links instead of grepping; usage is logged | `REQ-QRY-002`–`010`, `013`, `014` |
| 4. Editor | Language server, VS Code client, MkDocs plugin | Clickable links and a rendered site | `REQ-EDT-001`, `002`, `004`, `REQ-FMT-009` |
| 5. Agent delivery and review | Hooks, review panel | The full loop | `REQ-QRY-015`, `REQ-EDT-003`, `REQ-CLR-004`–`006` |
| 6+. Breadth | More language adapters, regions, the hard cases | Portability | `REQ-ANC-003`, `REQ-USE-003`, `REQ-EDT-005` |
| Later. Evals | Linking pass on a corpus, tasks from real history, three-arm harness | Evidence on whether links and the query layer save agents tokens | `REQ-EVL` |

## Before slice 2: walk through snapshots {#before-slice-2}

Before any suspects code is written, go through the snapshot design ([[REQ-LCK-003]], [[REQ-CLR-005]],
[[decisions#clearance]]) with the owner, who has asked for it: what a snapshot is, when it is written, how the
reviewer's diff is built from it, and why it replaces recording commits. The design may change as a result.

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

## Evals, deferred {#evals}

The eval is not scheduled. It will run on cairn's own repository once development is far enough along to give it some
size; external corpora wait until cairn is adopted in a project that links its own code. The reasons and the shape the
eval will take are in [[decisions#evals]].
