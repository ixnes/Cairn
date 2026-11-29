// The VS Code client for cairn: it starts cairn's language server and passes its features to the editor, and shows the
// review panel. All link and review logic is in the server (`cairn lsp`); this file only says how to start it, which
// files it serves, and how the panel is wired up.
//
// Implements REQ-EDT-002 and REQ-EDT-003. Written as plain text here because cairn's adapters do not read TypeScript.

import * as vscode from "vscode";
import { LanguageClient, LanguageClientOptions, ServerOptions } from "vscode-languageclient/node";
import { LINK_VIEW, LinkView } from "./detail";
import { acceptCause, acceptItem, Entry, Item, openItem, rejectItem, ReviewTexts, ReviewTree, SCHEME } from "./review";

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
  registerReviewPanel(context, client);
}

/** How long the panel waits after a file changes on disk before it refreshes, so a burst of changes is one refresh. */
const REFRESH_DELAY_MS = 500;

function registerReviewPanel(context: vscode.ExtensionContext, client: LanguageClient): void {
  const tree = new ReviewTree(client);
  const linkView = new LinkView(client, tree);
  const clicks = new DoubleClicks();
  // Any file in the workspace: edits made outside the editor (by an agent, a checkout, or cairn itself writing
  // cairn.lock) change what waits for review. Bursts of changes are folded into one refresh.
  const fileWatcher = vscode.workspace.createFileSystemWatcher("**/*");
  let pending: ReturnType<typeof setTimeout> | undefined;
  const refreshSoon = (): void => {
    if (pending !== undefined) {
      clearTimeout(pending);
    }
    pending = setTimeout(() => {
      pending = undefined;
      void tree.refresh();
    }, REFRESH_DELAY_MS);
  };
  context.subscriptions.push(
    tree,
    vscode.window.registerTreeDataProvider("cairnReview", tree),
    vscode.window.registerWebviewViewProvider(LINK_VIEW, linkView, { webviewOptions: { retainContextWhenHidden: true } }),
    vscode.workspace.registerTextDocumentContentProvider(SCHEME, new ReviewTexts(client)),
    vscode.commands.registerCommand("cairn.review.refresh", () => tree.refresh()),
    vscode.commands.registerCommand("cairn.review.next", () => linkView.next()),
    // A click on a link in the list passes the link; its inline button passes the tree entry that holds it.
    vscode.commands.registerCommand("cairn.review.show", (target: Item | Entry) =>
      linkView.show("type" in target && target.type === "item" ? target.item : (target as Item)),
    ),
    // A single click opens the link in the editor; a double click also turns the sidebar into its control panel.
    vscode.commands.registerCommand("cairn.review.click", (item: Item) => {
      if (clicks.isDoubleClick(item)) {
        void linkView.show(item);
      } else {
        void openItem({ type: "item", item });
      }
    }),
    vscode.commands.registerCommand("cairn.review.back", () => linkView.backToList()),
    vscode.commands.registerCommand("cairn.review.showEverything", () => tree.setShowEverything(true)),
    vscode.commands.registerCommand("cairn.review.showMine", () => tree.setShowEverything(false)),
    vscode.commands.registerCommand("cairn.review.open", openItem),
    vscode.commands.registerCommand("cairn.review.accept", (entry) => acceptItem(client, tree, entry)),
    vscode.commands.registerCommand("cairn.review.reject", (entry) => rejectItem(client, tree, entry)),
    vscode.commands.registerCommand("cairn.review.acceptCause", (entry) => acceptCause(client, tree, entry)),
    // A save changes the graph; so does any file changed, created or deleted on disk, the lock file included.
    vscode.workspace.onDidSaveTextDocument(() => tree.refresh()),
    fileWatcher,
    fileWatcher.onDidChange(refreshSoon),
    fileWatcher.onDidCreate(refreshSoon),
    fileWatcher.onDidDelete(refreshSoon),
  );
  void tree.refresh();
}

/**
 * VS Code's tree has no double-click event: every click on an item runs its command. Two clicks on the same link
 * within half a second count as a double click.
 */
class DoubleClicks {
  private static readonly WITHIN_MS = 500;
  private lastKey = "";
  private lastTime = 0;

  isDoubleClick(item: Item): boolean {
    const key = `${item.downstream.id}|${item.upstream.id}|${item.relation}`;
    const now = Date.now();
    const isDouble = key === this.lastKey && now - this.lastTime < DoubleClicks.WITHIN_MS;
    // After a double click, the next click starts a new pair.
    this.lastKey = isDouble ? "" : key;
    this.lastTime = now;
    return isDouble;
  }
}

export function deactivate(): void {
  // The client and the panel are in the extension's subscriptions, so VS Code disposes of them.
}
