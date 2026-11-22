# Architecture

What cairn is made of and how the parts talk. Why cairn exists is in [[approach]]; what it must do is in
[[spec/index]]. How each built part works, and why it works that way, is in its design page, linked from the table
below; [[decisions]] keeps the history of how it got there. [[plan]] says when each part arrives.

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
| Show | Describe one node and its links | `cairn.show` (built; [[design/graph#commands]]; moves into the command registry in slice 2) |
| MCP server | Six tools for agents | `cairn.mcp` |
| Language server | Editor features over LSP (pygls) | `cairn.lsp` (basics built in slice 1b; [[design/editor]]) |
| VS Code client | Starts the language server; the review panel | `editors/vscode` (TypeScript; starts the server and shows the review panel, built in slice 2b; [[design/editor#client]], [[design/editor#review-panel]]) |
| MkDocs plugin | Renders links, fields and status in the docs site | `cairn.mkdocs` |

The core never imports a frontend. Frontends only call the command registry and the graph.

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
  decisions.md        the history of the choices that shaped cairn
  plan.md             the slices
  changes/            one change page per slice or branch
  testing.md          how the tests are written and reviewed
  style.md            how code is written
src/cairn/            the Python package
tests/                pytest tests, linked to requirements
```
