# cairn for VS Code

Starts cairn's language server (`cairn lsp`) in a workspace that has a `cairn.toml`, and passes its features to the
editor: go to definition, hover, find references and completion on links, and `cairn check`'s findings as problems.
All link logic is in the server; this extension only starts it.

## Build and install

Needs Node.js, and uv for the server.

```
cd editors/vscode
npm install
npm run compile
npm run package
code --install-extension cairn-0.1.0.vsix
```

Then reload VS Code with the repository open.

## Settings

- `cairn.server.command`: the command that starts the server, run in the workspace folder. The default is
  `uv run cairn lsp`.
