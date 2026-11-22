// The VS Code client for cairn: it starts cairn's language server and passes its features to the editor. All link
// logic is in the server (`cairn lsp`); this file only says how to start it and which files it serves.
//
// Implements REQ-EDT-002. Written as plain text here because the TypeScript client is not read by cairn's adapters.

import * as vscode from "vscode";
import { LanguageClient, LanguageClientOptions, ServerOptions } from "vscode-languageclient/node";

const DEFAULT_SERVER_COMMAND = ["uv", "run", "cairn", "lsp"];

export async function activate(context: vscode.ExtensionContext): Promise<void> {
  const folder = vscode.workspace.workspaceFolders?.[0];
  if (folder === undefined) {
    return;
  }

  const command = vscode.workspace
    .getConfiguration("cairn")
    .get<string[]>("server.command", DEFAULT_SERVER_COMMAND);
  const [executable, ...args] = command;

  const serverOptions: ServerOptions = {
    command: executable,
    args,
    options: { cwd: folder.uri.fsPath },
  };
  const clientOptions: LanguageClientOptions = {
    documentSelector: [
      { scheme: "file", language: "markdown" },
      { scheme: "file", language: "python" },
    ],
  };

  const client = new LanguageClient("cairn", "cairn", serverOptions, clientOptions);
  context.subscriptions.push(client);
  await client.start();
}

export function deactivate(): void {
  // The client is in the extension's subscriptions, so VS Code stops it.
}
