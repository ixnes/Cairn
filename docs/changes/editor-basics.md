# Slice 1b: editor basics

## Summary

Cairn now works in the editor and can say what changed. `cairn lsp` is a language server: go to definition, hover and
find references on `[[links]]`, link completion after `[[`, and `cairn check`'s findings as diagnostics that follow
unsaved edits. A thin VS Code extension in `editors/vscode` starts it. `cairn diff <revision>` lists what changed in
intent since a git revision: requirements, pages, doc sections and tests added, removed or changed, with the changed
lines, and tracked links added or removed. Moved ahead of slice 2 because keeping track of changes had become hard
without tools ([[plan#slice-1b]]).

The branch also adds the design docs: `docs/design/`, one page per built part, saying how it works and why. Until
now the layer between [[architecture]] and the code was missing, and its content was spread over the decisions
page, change pages and docstrings.

## Intent changes

1. **The plan's order, by the owner.** A new slice 1b, editor basics, comes before slice 2. Slice 4 keeps the rest of
   the language server (suspects, summaries above anchors, clearing) and the MkDocs plugin. The test rework
   ([[plan#tests-as-claims]]) now comes after slice 1b, so the reworked tests are reviewed with the editor.
2. **[[REQ-EDT-007]], link completion, new.** Not in the spec before; part of the scope the owner approved in
   conversation.
3. **[[REQ-QRY-020]], `cairn diff`, new.** Also part of the approved scope. Its first wording said code is compared by
   its docstrings; what was built compares only requirements, pages, sections and tests, so the requirement now says
   "Other code is not compared." A code change shows up as a tracked link added or removed, and later as a suspect.
4. **Design docs are where "how it works and why" lives; the decisions page is history.** Decided by the owner,
   after finding there was nothing between [[architecture]] and the code to read before the tests. Each built part
   has a page in `docs/design/` ([[design/reading]], [[design/python]], [[design/graph]], [[design/editor]],
   [[design/diff]]); each module's `Design:` line points at its page; [[architecture#parts]] links them;
   [[approach#stand-ins]] now says design docs stand in for "how it works", with `docs/decisions.md` as the history.
   `AGENTS.md` adds them to the reading list, to rule 4 (docs change with behavior) and to the conventions. This
   answers open question 10 on [[changes/approach]].

## Decisions

1. **The server rebuilds the whole graph on every change to an open file**, using the editor's unsaved text for open
   files and the disk for the rest. On this repository a rebuild takes about 0.1 s, so there is no cache or debounce.
   The file list from git is refreshed only on save.
2. **What the editor asks of the graph is in [[src/cairn/navigation.py]]**, as functions of plain values, and
   [[src/cairn/lsp.py]] only translates between those and LSP. The navigation functions are tested without a server.
3. **Columns are Python characters, not the UTF-16 units LSP counts.** They differ only after a character outside the
   Basic Multilingual Plane (most emoji); cairn's own files have none. Recorded in the server's docstring.
4. **Diagnostics cover the whole line** they are on, because findings record a line, not a column.
   **Reversal, after the owner's first use:** a red underline across a whole line is hard to read when the line has
   several links. Diagnostics about one link now cover just that link (decision 20).
5. **Find references excludes links written inside the node itself**, so a requirement's own `refines:` line is not
   listed as pointing at it. On a line that is not a link, it uses the innermost node around the cursor, so it works on
   a heading.
6. **`cairn diff` builds the old graph from a temporary git worktree** at the revision, with the same code as the
   current graph, then removes it. There is one way of reading files.
7. **`Graph.resolve` is public** (it wraps the resolver the graph already used), `FoundLink` records its columns, and
   `cairn.show`'s `kind_label` and `subject_of` are public so hover labels links as `cairn show` does.
8. **The VS Code client holds no link logic**, as [[REQ-EDT-002]] says. It starts `uv run cairn lsp` in the workspace
   folder by default; the command is a setting. It activates in a workspace with a `cairn.toml`.
9. **The extension's npm audit reports a moderate issue** in `minimatch`, used by `vscode-languageclient` to match
   document patterns. The only patterns are the extension's own fixed ones, so it is not reachable with outside input;
   the suggested fix downgrades the client two major versions. Left as is.
10. **The test repository helpers moved to `tests/support.py`** (`CONFIG`, `make_repository`, `write_files`,
    `commit_all`), shared by the CLI, diff and language server tests.
11. **New tests follow [[testing]]**: the first paragraph of each docstring is its claim. One test, for an unknown
    revision, is marked `Internal:` ([[REQ-LNK-015]]); the check for the mark is built with the test rework.
12. **The language server tests start a real server** and talk JSON-RPC to it with a small client in
    `tests/lsp_client.py`, so they test what VS Code sees. Coverage does not follow the server process, so the
    coverage report shows `cairn.lsp` as mostly unrun although these tests run it.
13. **The README** now links [[approach#not-quality-records]] for what cairn's outputs are, since [[REQ-USE-002]] was
    withdrawn.
14. **Go to definition and hover name the whole link as their range.** Found by the owner on first use: with only a
    target location in the answer, VS Code underlined just the word under the mouse, `REQ`, `LNK` or `009`. The
    server now answers with a location link whose origin is the whole `[[...]]`, and hover carries the same range.
    Editors that do not support location links still get a plain location.
15. **Ctrl+click on a Markdown heading lists what links to it, and that is kept.** VS Code's built-in Markdown
    support treats a heading as the definition of its own anchor, so Ctrl+hover underlines the heading word by word and
    Ctrl+click finds a definition where the cursor already is. VS Code then runs Find All References, which includes
    cairn's references, so the click lists every `[[link]]` to the heading. Cairn's server answers nothing for go to
    definition on a heading (checked), and the word-by-word underline is the built-in provider's. The owner tried it and
    keeps it as a useful side effect.
16. **The design pages were written from the code as it is**, by reading each module again, and from the slice 1
    and slice 1b change pages, whose decisions were current design facts filed as branch history. Each page opens with
    "the story" of its part, then a section per concern with `explains:` links to its requirements, and ends with where
    to start reading the code. `cairn show <requirement>` therefore lists "explained by `design/...`" first, so a
    reviewer reads the story before the tests.
17. **The tree-sitter introduction** the owner asked for in slice 1 is now [[design/python#tree-sitter]].
18. **[[plan#before-slice-2]] now starts by writing `docs/design/tracking.md`**, so the snapshot walkthrough reviews a
    written design, not code.
19. **Fixed in passing:** "an **requirement**" in [[architecture#concepts]] and [[REQ-LNK-002]], two more places the
    item-to-requirement rename missed because of the bold markers.
20. **A problem with one link is marked on that link alone.** Each written link records its columns
    ([[src/cairn/model.py::Columns]]), computed in the file, not in the docstring or comment it sits in: a
    docstring's or comment's first line starts at its own column, and later lines at column 0. The graph passes a
    link's columns on to the findings about it (broken target, unknown relation, relation that cannot hold), and the
    server uses them as the diagnostic's range. Other findings, which are about a heading or a field, still cover
    their line. The claim of the language server's diagnostic test was strengthened to match: from "on the line it is
    written on" to "covers the link, not the rest of its line".
21. **Guidance on writing requirements is in [[guide/requirements]]**, asked for by the owner after noticing that some
    requirements bundle several features: [[REQ-EDT-001]] has 16 tests and 6 `explains` links, and the plan builds it
    across two slices. The page gives the rules (one behavior you could review on its own, what someone observes, a
    handful of claims, built in one slice, structure in refinement), the signs a requirement is too big, and
    [[REQ-EDT-001]] split as a worked example. No requirement is split yet; each split is an intent change for the
    owner. The spec index and `AGENTS.md` link the page.
22. **The docs restructure is deferred, and recorded in [[plan#docs-restructure]]** so the decisions made about it in
    conversation are not lost: remove the decisions page, reshape the design pages, add traces, a guide and how-tos,
    check docstrings, split the largest requirements, and leave out `Used by:` and `Uses:` lines.

## Changes

- New: [[src/cairn/navigation.py]], [[src/cairn/lsp.py]], [[src/cairn/diff.py]], `editors/vscode` (package,
  TypeScript client, README), this page.
- [[src/cairn/cli.py]]: `cairn diff <revision>` and `cairn lsp`.
- [[src/cairn/graph.py]], [[src/cairn/links.py]], [[src/cairn/repository.py]] (unsaved text for open files),
  [[src/cairn/show.py]]: see decision 7.
- Tests: `tests/test_navigation.py`, `tests/test_diff.py`, `tests/test_lsp.py`, `tests/lsp_client.py`;
  `tests/support.py` and `tests/test_cli.py` (decision 10).
- Docs: [[plan]] (slice 1b), [[REQ-EDT-007]], [[REQ-QRY-020]], [[architecture#parts]], `README.md`.
- Requirements guidance: [[guide/requirements]], linked from [[spec/index]] and `AGENTS.md`; [[plan#docs-restructure]].
- Design docs: [[design/reading]], [[design/python]], [[design/graph]], [[design/editor]], [[design/diff]]; the
  `Design:` line of every module; [[architecture]] (intro, table, layout), [[approach#stand-ins]], `AGENTS.md`,
  [[plan#before-slice-2]], [[testing#review]].
- `pyproject.toml`: `pygls` as a dependency; `lsp_client` as a first-party test module. `.gitignore`: the extension's
  build outputs.

## Verification

- `uv run ruff format`, `uv run ruff check`, `uv run mypy` (strict, 27 files): clean.
- `uv run pytest`: 77 passed, then 79 after decision 14's fix, then 82 after decision 20's. The six language server
  tests passed five runs in a row, after a race in the test client was fixed.
- `uv run cairn check`: 0 errors, 0 warnings (486 nodes, 184 tracked links, 347 references; 553, 226 and 507 with the
  design docs).
- `uv run cairn diff slice-1` on this repository lists the approach work: new and changed requirements with their
  lines, the withdrawn ones, and the rule tables.
- By hand: the server started on this repository, whose path has a space, answered go to definition and hover on a
  link in [[approach]].
- The extension compiles and packages (`editors/vscode/cairn-0.1.0.vsix`, not committed).
- Not run at first: the extension inside VS Code. The owner then installed it and found the underline problem in
  decision 14; the fix is tested with the capabilities VS Code announces, and has not been looked at in VS Code again.
- In VS Code, by the owner: the whole-link underline (decision 14), the heading references (decision 15) and the
  link-only diagnostics (decision 20) look right.

## Open questions

1. Once you have used it, is anything in hover missing or too much? It shows the target's ID, kind, title, text (cut at
   800 characters) and its links.
2. `cairn diff` compares lines, so a re-wrapped paragraph shows all its lines as changed even when one word moved.
   Comparing words would be quieter. Worth it now, or later?
