# cairn for VS Code

Starts cairn's language server (`cairn lsp`) in a workspace that has a `cairn.toml`, and passes its features to the
editor: go to definition, hover, find references and completion on links, and `cairn check`'s findings as problems.
It also adds a cairn view to the activity bar with the links that wait for your review, by area and cause. **Review
next**, or clicking a link, opens the link in the editor (the diff, or both ends side by side) and turns the sidebar
into a control panel for it: the question to answer, quick answers, and Accept, Reject, Skip and Previous, with **←
Back to list** to return. All link and review logic is in the
server; this extension only starts it and shows what it answers.

## Build and install

Needs Node.js, and uv for the server.

```
cd editors/vscode
npm install
npm run compile
npm run package
code --install-extension cairn-0.2.0.vsix --force
```

Then reload VS Code with the repository open.

## Settings

- `cairn.server.command`: the command that starts the server, run in the workspace folder. The default is
  `uv run cairn lsp`.
