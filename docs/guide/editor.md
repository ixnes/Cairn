# The editor and the review panel

Cairn in VS Code: following links, seeing problems as you type, and reviewing links in cairn's sidebar. How it works is
in [[design/editor]]. Any other editor with an LSP client can start `cairn lsp` and get the link features; the review
panel is VS Code's only.

## Installing {#install}

Build and install the extension as `editors/vscode/README.md` says, then reload VS Code with a repository that has a
`cairn.toml` open. The extension starts `uv run cairn lsp` in the workspace folder; the `cairn.server.command` setting
changes that.

## Following links {#links}

In Markdown and Python files:

- **Ctrl+click** a link, or **Go to Definition**, opens its target.
- **Hover** a link to see the target's ID, kind, title, text and links.
- **Find All References** on a link, a heading, or inside a function lists every place that links to it. Ctrl+click on
  a Markdown heading does the same, through VS Code's own Markdown support.
- Type `[[` and **completion** offers every ID that starts with what you type, with its title.
- `cairn check`'s errors and warnings show as **problems**, on the link itself when the problem is one link, and follow
  unsaved edits.

## Reviewing in the panel {#review}

Cairn's icon in the activity bar (four stacked stones) opens its sidebar.

**The list** shows the links ready for your review, grouped by area (a requirement prefix such as `REQ-LNK`, a doc
page, or a code file), then by cause, all collapsed. **Show everything** adds the links that wait for a clearance or
are deferred. A single click on a link opens it in the editor: VS Code's diff of what changed in its cause, or both ends
side by side for a new link. A double click, or its **→** button, opens it in the link view too. ✓ accepts a link, ✗
rejects its clearance, and ✓✓ on a cause accepts every ready link under it.

**Review next** (in the title bar, or the status bar item that counts what is left) opens the first ready link in the
**link view**: the link, the question to answer ("does this code implement this requirement?"), the clearance and its
reason, quick answers (what changed in a line, each end, why it waits, the cause's other links), and **Accept**
(Ctrl+Enter), **Reject clearance** (needs a note), **Skip** and **Previous**. Accepting moves on to the next link.
**← Back to list** returns to the list.

Accepting and rejecting are the same as `cairn accept` and `cairn reject`, recorded with your git identity. The panel
refreshes after each action, after a save, and when `cairn.lock` changes, so work done on the command line shows up at
once. [[traces/review]] follows one review through the code.
