# Architecture

What cairn is made of and how the parts talk. Why cairn exists is in [[approach]]; what it must do is in
[[spec/index]]. How each built part works, and why it works that way, is in its design page, linked from the table
below. [[plan]] says when each part arrives. To see the parts working together, follow one command through them in
`docs/traces/` ([[traces/check]] first).

## Concepts {#concepts}
explains: [[REQ-LNK-002]], [[REQ-LNK-005]], [[REQ-ANC-001]]

- **Node**: anything a link can point at. Four kinds: a **requirement** (from a source), a **doc section** (a heading
  in a doc page), a **code anchor** (a module, symbol or region) and a **test** (a code anchor the language adapter
  identifies as a test).
- **Link**: `[[target]]` written somewhere, attached to the node it is written in. A **tracked** link has a relation
  (`implements`, `tests`, `refines`, `explains`); any other link is a **reference**.
- **Source**: a folder or file of requirements, `read-only` or `editable`, declared in `cairn.toml`.
- **Fingerprint**: a hash of a node's normalized content.
- **Rule**: what happens when a watched end of a tracked link changes (`suspect`, `warn` or nothing).
- **Lock file**: `cairn.lock`, the reviewed state of every tracked link.

## The parts {#parts}
explains: [[REQ-QRY-001]], [[REQ-EDT-002]]

```mermaid
flowchart TD
  subgraph core [cairn core: Python library]
    config[config: cairn.toml]
    md[Markdown reader: requirements, doc sections, fields]
    adapters[language adapters: tree-sitter]
    graph[link graph]
    index[index cache]
    track[fingerprints, lock file, rules, snapshots]
    registry[command registry: queries]
  end
  config --> md
  config --> adapters
  md --> graph
  adapters --> graph
  index -.-> graph
  graph --> track
  graph --> registry
  track --> registry
  registry --> cli[CLI]
  registry --> mcp[MCP server]
  registry --> lsp[language server]
  lsp --> vscode[VS Code client + review panel]
  lsp --> other[other editors]
  graph --> mkdocs[MkDocs plugin]
```

| Part | Job | Module |
|---|---|---|
| Data types | The nodes, links and findings that pass between modules | `cairn.model` (built; [[design/reading#parsed-file]]) |
| Config | Read `cairn.toml`: docs root, sources, rule overrides, settings | `cairn.config` (built; [[design/reading#config]]) |
| Repository | List the files git tracks and send each to its reader | `cairn.repository` (built; [[design/reading#listing]]) |
| Link syntax | Find `[[links]]` in a line, outside code spans | `cairn.links` (built; [[design/reading#link-syntax]]) |
| Markdown reader | Find headings, IDs, field lines, statements, notes and links in Markdown | `cairn.markdown` (built; [[design/reading#markdown]]) |
| Language adapters | Per language: comments and docstrings, symbols and qualified names, tests, normalized bodies | `cairn.adapters.<language>` (Python built; [[design/python]]) |
| Link graph | Nodes and links from all files; resolving targets; inferring relations | `cairn.graph` (built; [[design/graph]]) |
| Index cache | Parsed files kept on disk in `.cairn/index/`, re-read when a file changes | `cairn.index` |
| Tracking | Fingerprints, `cairn.lock`, snapshots, rules, link-set events, clearance | `cairn.fingerprints`, `cairn.rules`, `cairn.lock`, `cairn.tracking`, `cairn.report` (built in slice 2a; [[design/tracking]]) |
| Command registry | Query commands defined once, as typed functions | `cairn.commands` |
| CLI | Commands for people and scripts | `cairn.cli` (built: `check`, `show`, `diff`, `lsp`, `status`, `explain`, `impact`, `clear`, `review`, `accept`, `reject`; [[design/graph#commands]]) |
| Navigation | What the editor asks of the graph: the link at a position, its target, hover text, references, completions | `cairn.navigation` (built; [[design/editor#navigation]]) |
| Diff | What changed in intent between a revision and the working tree | `cairn.diff` (built; [[design/diff]]) |
| Show | Describe one node and its links | `cairn.show` (built; [[design/graph#commands]]; moves into the command registry in slice 3) |
| MCP server | Six tools for agents | `cairn.mcp` |
| Language server | Editor features over LSP (pygls) | `cairn.lsp` (basics built in slice 1b; [[design/editor]]) |
| VS Code client | Starts the language server; the review panel | `editors/vscode` (TypeScript; starts the server and shows the review panel, built in slice 2b; [[design/editor#client]], [[design/editor#review-panel]]) |
| MkDocs plugin | Renders links, fields and status in the docs site | `cairn.mkdocs` |

The core never imports a frontend. Frontends only call the command registry and the graph.

## A Python core and thin frontends {#python-core}
explains: [[REQ-EDT-001]], [[REQ-EDT-002]]

The core is a Python library, and every frontend (the CLI, the MCP server, the language server) is a thin layer over
it. The VS Code extension is a client of the language server, written in TypeScript because VS Code requires it, with
no link logic of its own. The project uses uv for environments, dependencies and running tools.

Rejected: a TypeScript core, first proposed so that the extension, CLI and MCP server could share one implementation in
one process. The language server gives the same sharing across a process boundary, works in other editors too, and the
owner reviews Python well and TypeScript poorly: a project about lowering review effort should not have its core
reviewed in a language the reviewer is still learning. Requiring Python on developer machines is an acceptable cost for
a developer tool.

## Tree-sitter for code; no language servers in the core {#tree-sitter}

Language support uses tree-sitter, one parsing library with one API for every language, through one adapter per
language ([[design/python]]). Tree-sitter is used from the first adapter, so the second language does not mean a
rewrite, and it does not fail on code with syntax errors. It serves the principle [[approach#portable]].

Rejected: asking each language's own language server. It would be slow and fragile for a CLI an agent calls dozens of
times a session.

## The name {#name}

A cairn is a pile of stones left on a trail by those who passed, marking the way for whoever comes next: docs written by
those who knew, for the reader who arrives cold. Short to type, which matters because agents type it constantly.

Rejected: `trace`, the working name. It is a Python standard library module (shadowing bugs), it sits next to
*traceability*, "traces" commonly names hop-by-hop walkthroughs in docs (as in `docs/traces/`), and it cannot be
searched for.

## Files cairn reads and writes {#files}

| File | Written by | Committed |
|---|---|---|
| `cairn.toml` | people | yes |
| Requirements, docs, code, tests | people and agents | yes |
| `cairn.lock` | cairn (`clear`, review) | yes |
| `.cairn/snapshots/` | cairn | yes |
| `.cairn/index/` | cairn | no |
| `.cairn/log/` | cairn, when the query log is on | no |

## Repository layout {#layout}

```
cairn.toml            cairn's config for this repository
AGENTS.md             rules for coding agents
docs/
  spec/               the spec: requirements, one page per area
  approach.md         why cairn exists, and how its intent is reviewed
  architecture.md     this page
  design/             how each built part works and why, one page per part
  traces/             one command or editor action followed hop by hop through the code
  guide/              how to use cairn: requirements, links, cairn.toml, the commands, the editor
  how-to/             step-by-step recipes for common tasks
  plan.md             the slices, and what is deferred

  changes/            one change page per slice or branch
  testing.md          how the tests are written and reviewed
  style.md            how code is written
src/cairn/            the Python package
tests/                pytest tests, linked to requirements
```
