# The editor

How cairn works inside an editor: a language server that answers go to definition, hover, find references and
completion on links and reports problems as you type, and a VS Code extension that starts it. Built in slice 1b
([[plan#slice-1b]]).

## The story {#story}

The editor starts `cairn lsp` and talks to it over stdin and stdout with the Language Server Protocol (LSP), a standard
set of JSON messages most editors speak. When the editor opens the repository, the server reads the config and builds
the link graph ([[design/graph]]). Every time an open file changes, the server rebuilds the graph with the unsaved text
and publishes `cairn check`'s findings as diagnostics ([[#rebuilding]]). When you hover, Ctrl+click, ask for references
or type `[[`, the editor sends a request with the file and cursor position; the server finds the link at that position
and answers from the graph.

The work is split in three, so each part is small:

- [[src/cairn/navigation.py]] holds everything the editor asks of the graph, as plain functions of paths, lines,
  columns and text ([[#navigation]]). It knows nothing about LSP, and is tested without a server.
- [[src/cairn/lsp.py]] is the server: it keeps the graph current and translates between LSP messages and the navigation
  functions. It holds no link logic.
- `editors/vscode` is the VS Code extension: it only starts the server ([[#client]]). [[traces/hover]] follows a hover hop by hop, and [[traces/review]] a review from the panel.

Where to start reading the code:

- [[src/cairn/navigation.py]]: what the editor can ask, top to bottom.
- [[src/cairn/lsp.py::create_server]]: one handler per LSP request, each a few lines that call navigation.
- `editors/vscode/src/extension.ts`: starting the client; `editors/vscode/src/review.ts`: the list;
  `editors/vscode/src/detail.ts`: the link view.
- [[src/cairn/review_requests.py]]: the panel's requests, each a call into [[src/cairn/tracking.py]].

## How the code meets its requirements {#how}

### Rebuilding on every change {#rebuilding}
explains: [[REQ-EDT-001]], [[REQ-EDT-011]]

The server keeps its state in one small object: the config, the file list, the current graph, and which files it last
published diagnostics for. On open, change and close it rebuilds the whole graph, reading open files from the editor's
unsaved text and the rest from disk ([[design/reading#listing]]). On save it also asks git for the file list again,
which catches new files. A full rebuild takes about 0.1 s on this repository, so there is no cache and no debounce.
When the repository grows, an index cache ([[architecture#parts]]) is where this would change.

### Navigation {#navigation}
explains: [[REQ-EDT-008]], [[REQ-EDT-009]], [[REQ-EDT-010]]

[[src/cairn/navigation.py]] answers, for a file, a line and a column:

- [[src/cairn/navigation.py::link_at]]: which link covers the column, using the columns
  [[src/cairn/links.py::find_links]] records ([[design/reading#link-syntax]]).
- [[src/cairn/navigation.py::link_target_at]]: that link and the node it resolves to, through
  [[src/cairn/graph.py::Graph.resolve]]. A broken link has no target.
- [[src/cairn/navigation.py::node_at]]: the innermost node whose lines include the line, for requests made on a heading
  or inside a function rather than on a link.
- [[src/cairn/navigation.py::hover_text]], [[src/cairn/navigation.py::references_to]] and
  [[src/cairn/navigation.py::completions]]: the answers to the requests below.

Navigation counts lines and columns from 0, as editors do; the graph's locations count lines from 1.

### Go to definition and hover {#definition}
explains: [[REQ-EDT-008]], [[REQ-EDT-009]]

Go to definition on a link answers with where its target is defined: the heading of a requirement or section, the
first line of a page, the definition of a code symbol. The answer is a **location link**, which also names the whole
`[[...]]` as where it starts from; without that, VS Code underlines only the word under the mouse (`REQ`, `LNK` or
`009`). An editor that cannot take location links gets a plain location.

Hover shows the target's ID and kind, its title and text (cut at 800 characters), and its links, labelled from the
target's side as `cairn show` labels them ([[design/graph#commands]]), and it covers the whole link.

On a Markdown heading, VS Code's own Markdown support finds the heading as its own definition and falls back to Find
All References, which lists cairn's references too. So Ctrl+click on a heading lists what links to it. This is VS
Code's behavior, kept on purpose.

### Find references {#references}
explains: [[REQ-EDT-010]]

Find references on a link lists every place that links to its target; on a line that is not a link, it uses the node
around the cursor, so it works on a heading or inside a function. The places are the locations of every tracked link
to the node ([[design/graph#merging]]) and every reference, leaving out links written inside the node itself: a
requirement's own `refines:` line points away from it, not at it.

### Completion {#completion}
explains: [[REQ-EDT-007]]

When `[[` comes before the cursor with no `]]` between them, the text typed since `[[` is a prefix.
[[src/cairn/navigation.py::completions]] offers every node ID that starts with it, ignoring case, sorted, each with its
title, and says where the typed part starts. The server turns each into a completion item that replaces the typed part
with the full ID, so accepting `REQ-ACC-001` after typing `req-acc` leaves `[[REQ-ACC-001`. The server registers `[` as
a trigger character, so the list appears as soon as the second bracket is typed.

### Diagnostics {#diagnostics}
explains: [[REQ-EDT-011]]

After each rebuild the server groups the graph's findings by file and publishes them: errors and warnings, with
cairn as their source. A file that had diagnostics and now has none gets an empty list, which clears it in the editor.
A problem with one link (broken, an unknown relation, a relation that cannot hold) covers only that link: readers
record each link's columns, and the graph passes them on to the finding. Any other problem, such as an unknown
field or an ID used twice, covers its whole line.

### The VS Code client {#client}
explains: [[REQ-EDT-002]]

The extension in `editors/vscode` is one short TypeScript file. When a workspace with a `cairn.toml` opens, it starts
the command in the `cairn.server.command` setting (by default `uv run cairn lsp`) in the workspace folder, and tells the
language client library to send Markdown and Python files to it. It has no link logic of its own, so any other editor
with an LSP client can start `cairn lsp` the same way. How to build and install it is in its README.

### The review panel {#review-panel}
explains: [[REQ-EDT-003]]

Review happens in cairn's own sidebar (its activity bar icon is a cairn of four stones,
`editors/vscode/media/cairn.svg`), which shows one of two views at a time: **the list** of what waits for review, and
**the link view**, one link in detail. Review next, double-clicking a link in the list, or its **→** button, swaps the
list for the link view and opens the link in the editor area; **← Back to list**, at the top of the link view and in its
title bar, swaps back.

The link view is a **control panel, not a view of the code**: the code is always in the editor, and the sidebar answers
quick questions about the link and takes the decision. Opening a link opens the editor split with it: VS Code's diff of
what changed in its cause for a suspect or warned link, or both ends side by side for a new one.

**The link view** shows only what belongs to one link:

- At the top, the way back to the list, then the link (`navigation.py::completions implements REQ-EDT-007`), its kind
  and state, and where the review is: which link of how many under this cause, and of how many in all.
- The question to answer, in a sentence: for a new link, "does this code implement this requirement?"; for a suspect
  link, "the requirement changed; does the code still implement it?".
- The clearance and its reason, and the note of any rejected clearance.
- Quick answers: what changed in the cause, in a line (`2 lines added, 1 removed`) with a link back to the diff;
  both ends side by side; each end by name, what it is and where, opening it; why the link waits (`cairn explain`,
  folded); and the other links of the same cause, each of which opens like any other link. More questions can be
  added here as review shows what is asked often.
- At the bottom, a note and the actions: **Accept** (also Ctrl+Enter), **Reject clearance** (needs the note), **Skip**
  and **Previous**.

**The list is current.** Files change outside the editor: a coding agent edits them, a checkout swaps them, cairn
writes `cairn.lock`. The language server hears only of the editor's own saves, so before answering the list it lists
the repository's files afresh and rebuilds the graph, about a third of a second on cairn's own repository; and the
extension watches the workspace and refreshes the list half a second after the last change on disk. Without this, a
requirement added by an agent did not show up until something was saved in the editor.

**Review next** (in either view's title bar, or the status bar item) shows the first link that waits for review.
Accepting or rejecting moves on to the link that followed it; the queue goes area by area, cause by cause. The link
view's content comes from one request, `cairn/linkDetail` ([[src/cairn/review_requests.py::link_detail]]), which builds
the ends, the diff lines (counted for the summary), the explanation and the sibling links on the server, where they are
tested; the link view (`editors/vscode/src/detail.ts`) only lays them out, with every value escaped and a content
security policy that allows only its own script.

**The view** is the overview:

- **Only what waits for the reviewer**, by default: links ready for review. What waits for a clearance (usually the
  agent's job) or is deferred is hidden until **Show everything** is on ([[design/tracking#states]]).
- **Grouped by area, then cause, all collapsed**: `REQ-LNK`, then `REQ-LNK-007`, then its links. An area is a
  requirement ID's prefix, a doc page, or a code file. A single click opens a link in the editor (the diff, or both
  ends); a double click, or its **→** button, shows it in the link view. VS Code's tree has no double-click event, so
  the extension counts two clicks on the same link within half a second as one.
- **Accept** (✓) and **reject** (✗) on a link, and **accept all** (✓✓) on a cause, work from the view too.
- It refreshes after each action, after every save, and whenever `cairn.lock` changes, so a clearance made from the
  command line shows up at once. A status bar item says how many links are left, and starts Review next.

Accepting and rejecting are the same functions as `cairn accept` and `cairn reject`, recorded with the git identity of
whoever runs VS Code. A refused action answers with its reason instead of failing the request, and the extension shows
it as an error message.

## Why it is built this way {#why}

**Navigation is apart from the server.** What the editor asks of the graph is in [[src/cairn/navigation.py]], as
functions of plain values, and [[src/cairn/lsp.py]] only translates between those and LSP. The navigation functions are
tested without a server, and the server stays a list of short handlers.

**The whole graph is rebuilt on every change**, with no cache and no debounce, because a rebuild takes about 0.1 s on
this repository. The index cache ([[architecture#parts]]) is where this would change when repositories grow.

**Location links, not locations.** With only a target location in its answer, VS Code underlined just the word under
the mouse (`REQ`, `LNK` or `009`); naming the whole `[[...]]` as the origin underlines the whole link. Found by the
owner on first use.

**A problem with one link is marked on that link alone**, because a red underline across a line with several links is
hard to read. Readers record each link's columns so the graph can pass them on.

**The review panel is a control panel in cairn's sidebar.** It went through three shapes, each tried by the owner
([[changes/slice-2]], decisions 8, 10 and 11): a tree in the Explorer with VS Code's diff (too much to look at with 94
causes), a page per link in an editor tab (the detail belonged in the sidebar), and now the list and the link view in
cairn's own sidebar, with the code always in the editor. The link view's content is built on the server
(`cairn/linkDetail`), where it is tested; the TypeScript only lays it out.

**The extension stays at version 0.2.0 for slice 2**, at the owner's request; reinstalling it needs
`code --install-extension ... --force`.

## Traps {#traps}

- **Positions.** LSP counts columns in UTF-16 code units; cairn counts Python characters. They differ only after a
  character outside the Basic Multilingual Plane, such as most emoji, where columns are off by one. Cairn's own files
  have none.
- **Double clicks.** VS Code's tree reports every click, not double clicks, so the extension counts two clicks on the
  same link within half a second as one.
- **Ctrl+click on a heading** lists what links to it. That is VS Code's own Markdown support falling back to Find All
  References, not cairn; it is kept on purpose ([[#definition]]).
- **Coverage.** The server runs in its own process in the tests, so the coverage report shows `cairn.lsp` as mostly
  unrun although the tests run it.

## Testing {#testing}

The server is tested through its protocol (`tests/requirements/test_lsp.py`). Each test opens a scratch repository
in an `Editor` (`tests/lsp_client.py`), which starts a real `cairn lsp` there and exchanges JSON-RPC messages with it
the way an editor does, announcing what VS Code supports. The test says what a person does in the editor (open a
file, go to definition on a link in a line), and the `Editor` sends the request an editor would send and gives the
answer back in the same words: a file and a line counted from 1, the text a problem is under. The review panel's
requests are tested the same way (`tests/requirements/test_review_panel.py`), sent as the extension sends them.
These are the editor's requirement tests ([[testing#kinds]]).

To read a file's problems, the `Editor` first asks the server a question with no effect and waits for the answer.
The server deals with messages in the order they arrive and publishes diagnostics while it deals with the change that
caused them, so by then the diagnostics of every earlier change have arrived.

The navigation functions are also tested directly on small graphs (`tests/parts/test_navigation.py`), as internal
tests, for the cases the server tests do not reach. The TypeScript in `editors/vscode` has no tests; it holds no
logic that is not layout or wording.
