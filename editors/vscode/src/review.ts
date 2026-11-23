// The review panel: cairn's own view in the sidebar, showing the links that wait for review.
//
// By default it shows only what waits for the reviewer (links ready for review), grouped by area (`REQ-LNK`, a doc
// page, a module), then by cause (the requirement or doc whose links they are), all collapsed. "Review next" narrows
// the view to one cause and opens its first link; accepting moves on to the next link, then the next cause. A status bar
// item says where the review is.
//
// All review logic is in the language server (`cairn.review_requests`); this file only shows what it answers.
// Implements REQ-EDT-003. Written as plain text because cairn's adapters do not read TypeScript.

import * as vscode from "vscode";
import { LanguageClient } from "vscode-languageclient/node";

export const SCHEME = "cairn-review";

const READY = "ready for review";

interface End {
  id: string;
  path: string | null;
  line: number | null;
}

interface Clearance {
  kind: string;
  reason: string;
  clearedBy: string;
  fingerprint: string;
}

interface Change {
  nodeId: string;
  end: string;
  level: string;
  before: string | null;
}

export interface Item {
  kind: string;
  state: string;
  cause: string;
  causeTitle: string;
  description: string;
  downstream: End;
  upstream: End;
  relation: string;
  clearance: Clearance | null;
  rejection: string;
  changes: Change[];
  /** For a withdrawn requirement: why, and the reviewed links that accepting the withdrawal forgets. */
  reason: string;
  withdrawnLinks: { downstream: string; upstream: string; relation: string }[];
}

const WITHDRAWN = "withdrawn";

/** The request parameters that name an item: a link by its ends, or a withdrawn requirement by its ID alone. */
export function linkOf(item: Item): { first: string; second: string; relation: string } {
  if (item.kind === WITHDRAWN) {
    return { first: item.cause, second: "", relation: "" };
  }
  return { first: item.downstream.id, second: item.upstream.id, relation: item.relation };
}

interface Answer {
  message?: string;
  error?: string;
}

export type Entry =
  | { type: "area"; area: string; items: Item[] }
  | { type: "cause"; cause: string; title: string; items: Item[] }
  | { type: "item"; item: Item };

export class ReviewTree implements vscode.TreeDataProvider<Entry> {
  private items: Item[] = [];
  private showEverything = false;
  private readonly changed = new vscode.EventEmitter<void>();
  readonly onDidChangeTreeData = this.changed.event;
  private readonly status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);

  constructor(private readonly client: LanguageClient) {
    this.status.command = "cairn.review.next";
  }

  dispose(): void {
    this.status.dispose();
    this.changed.dispose();
  }

  async refresh(): Promise<void> {
    this.items = await this.client.sendRequest<Item[]>("cairn/reviewItems", {});
    this.changed.fire();
    this.updateStatus();
  }

  setShowEverything(showEverything: boolean): void {
    this.showEverything = showEverything;
    void vscode.commands.executeCommand("setContext", "cairn.review.showEverything", showEverything);
    this.changed.fire();
  }

  /** The links ready for review, in the order the link view goes through them: by area, cause, then link. */
  queue(): Item[] {
    return this.items
      .filter((item) => item.state === READY)
      .sort((first, second) => byAreaThenId(first.cause, second.cause) || first.description.localeCompare(second.description));
  }

  getChildren(entry?: Entry): Entry[] {
    const visible = this.visibleItems();
    if (entry === undefined) {
      return groupBy(visible, (item) => areaOf(item.cause))
        .sort(([first], [second]) => first.localeCompare(second))
        .map(([area, items]) => ({ type: "area", area, items }));
    }
    if (entry.type === "area") {
      return groupBy(entry.items, (item) => item.cause)
        .sort(([first], [second]) => byAreaThenId(first, second))
        .map(([cause, items]) => causeEntry(cause, items));
    }
    if (entry.type === "cause") {
      return entry.items.map((item) => ({ type: "item", item }));
    }
    return [];
  }

  getTreeItem(entry: Entry): vscode.TreeItem {
    if (entry.type === "area") {
      const tree = new vscode.TreeItem(entry.area, vscode.TreeItemCollapsibleState.Collapsed);
      const causes = new Set(entry.items.map((item) => item.cause)).size;
      tree.description = `${plural(entry.items.length, "link")} under ${plural(causes, "cause")}`;
      tree.iconPath = new vscode.ThemeIcon("folder");
      return tree;
    }
    if (entry.type === "cause") {
      const tree = new vscode.TreeItem(entry.cause, vscode.TreeItemCollapsibleState.Collapsed);
      const ready = entry.items.filter((item) => item.state === READY).length;
      tree.description = this.showEverything ? `${entry.title}  ·  ${ready} of ${entry.items.length} ready` : entry.title;
      tree.contextValue = ready > 0 ? "cause.ready" : "cause";
      tree.iconPath = new vscode.ThemeIcon("symbol-key");
      return tree;
    }

    const item = entry.item;
    const tree = new vscode.TreeItem(otherEndOf(item), vscode.TreeItemCollapsibleState.None);
    tree.description =
      item.kind === WITHDRAWN
        ? item.reason
        : this.showEverything
          ? `${item.relation} · ${item.kind}, ${item.state}`
          : `${item.relation} · ${item.kind}`;
    tree.tooltip = tooltipOf(item);
    tree.iconPath = iconOf(item);
    const ready = item.state === READY;
    tree.contextValue = !ready ? "item" : item.clearance !== null ? "item.ready.cleared" : "item.ready";
    // Every click runs this: a single click opens the link in the editor, a double click also shows its control panel.
    tree.command = { command: "cairn.review.click", title: "Select", arguments: [item] };
    return tree;
  }

  private visibleItems(): Item[] {
    return this.showEverything ? this.items : this.items.filter((item) => item.state === READY);
  }

  private updateStatus(): void {
    const ready = this.queue().length;
    if (ready === 0) {
      this.status.hide();
      return;
    }
    this.status.text = `$(checklist) cairn: ${plural(ready, "link")} to review`;
    this.status.tooltip = "Review the next link";
    this.status.show();
  }
}

export class ReviewTexts implements vscode.TextDocumentContentProvider {
  constructor(private readonly client: LanguageClient) {}

  async provideTextDocumentContent(uri: vscode.Uri): Promise<string> {
    const query = new URLSearchParams(uri.query);
    const fingerprint = query.get("snapshot");
    if (fingerprint !== null) {
      const text = await this.client.sendRequest<string | null>("cairn/snapshotText", { fingerprint });
      return text ?? "(no text was kept for this version)";
    }
    const id = query.get("node") ?? "";
    const text = await this.client.sendRequest<string | null>("cairn/nodeText", { id });
    return text ?? `(${id} no longer exists)`;
  }
}

/** Open a link in editors: VS Code's diff of what changed, or, when nothing changed, its two ends side by side. */
export async function openItem(entry: Entry): Promise<void> {
  if (entry.type !== "item") {
    return;
  }
  const item = entry.item;
  const change = item.changes.find((each) => each.nodeId === item.cause) ?? item.changes[0];
  if (change !== undefined) {
    const before = textUri(`${change.nodeId} (reviewed)`, `snapshot=${change.before ?? ""}`);
    const clearedVersion = item.clearance !== null && item.clearance.fingerprint !== "";
    const after = clearedVersion
      ? textUri(`${change.nodeId} (cleared)`, `snapshot=${item.clearance!.fingerprint}`)
      : textUri(`${change.nodeId} (now)`, `node=${encodeURIComponent(change.nodeId)}`);
    const title = `${change.nodeId}: reviewed ↔ ${clearedVersion ? "cleared" : "now"}`;
    await vscode.commands.executeCommand("vscode.diff", before, after, title);
    return;
  }
  await showEnd(item.upstream, vscode.ViewColumn.One);
  await showEnd(item.downstream, vscode.ViewColumn.Two);
}

export async function acceptItem(client: LanguageClient, tree: ReviewTree, entry: Entry): Promise<void> {
  if (entry.type !== "item") {
    return;
  }
  const item = entry.item;
  const answer = await client.sendRequest<Answer>("cairn/accept", linkOf(item));
  await afterAction(answer, tree);
}

export async function rejectItem(client: LanguageClient, tree: ReviewTree, entry: Entry): Promise<void> {
  if (entry.type !== "item") {
    return;
  }
  const note = await vscode.window.showInputBox({ prompt: `What is wrong with the clearance of ${entry.item.description}?` });
  if (note === undefined || note.trim() === "") {
    return;
  }
  const item = entry.item;
  const answer = await client.sendRequest<Answer>("cairn/reject", { ...linkOf(item), note });
  await afterAction(answer, tree);
}

export async function acceptCause(client: LanguageClient, tree: ReviewTree, entry: Entry): Promise<void> {
  if (entry.type !== "cause") {
    return;
  }
  const answer = await client.sendRequest<Answer>("cairn/acceptCause", { cause: entry.cause });
  await afterAction(answer, tree);
}

/** Report what an action from the tree did, and refresh. Moving on to the next link is the review page's job. */
async function afterAction(answer: Answer, tree: ReviewTree): Promise<void> {
  if (answer.error !== undefined) {
    void vscode.window.showErrorMessage(`cairn: ${answer.error}`);
  } else if (answer.message !== undefined) {
    void vscode.window.setStatusBarMessage(`cairn: ${answer.message}`, 4000);
  }
  await tree.refresh();
}

export async function showEnd(end: End, column: vscode.ViewColumn): Promise<void> {
  const folder = vscode.workspace.workspaceFolders?.[0];
  if (folder === undefined || end.path === null) {
    return;
  }
  const document = await vscode.workspace.openTextDocument(vscode.Uri.joinPath(folder.uri, end.path));
  const line = Math.max((end.line ?? 1) - 1, 0);
  const position = new vscode.Position(line, 0);
  await vscode.window.showTextDocument(document, {
    viewColumn: column,
    selection: new vscode.Range(position, position),
  });
}

function causeEntry(cause: string, items: Item[]): Entry {
  return { type: "cause", cause, title: items[0].causeTitle, items };
}

/** The area a cause belongs to: `REQ-LNK` for `REQ-LNK-007`, the page for a doc section, the file for code. */
export function areaOf(cause: string): string {
  const numbered = /^(.*)-\d+$/.exec(cause);
  if (numbered !== null) {
    return numbered[1];
  }
  if (cause.includes("::")) {
    return cause.split("::")[0];
  }
  return cause.split("#")[0];
}

function byAreaThenId(first: string, second: string): number {
  return areaOf(first).localeCompare(areaOf(second)) || first.localeCompare(second);
}

/** The end of a link that is not its cause: what the reviewer checks against the cause. */
function otherEndOf(item: Item): string {
  if (item.kind === WITHDRAWN) {
    return "withdrawn";
  }
  return item.upstream.id === item.cause ? item.downstream.id : item.upstream.id;
}

function groupBy(items: Item[], key: (item: Item) => string): [string, Item[]][] {
  const groups = new Map<string, Item[]>();
  for (const item of items) {
    const group = groups.get(key(item)) ?? [];
    group.push(item);
    groups.set(key(item), group);
  }
  return [...groups.entries()];
}

function plural(count: number, word: string): string {
  return `${count} ${word}${count === 1 ? "" : "s"}`;
}

function textUri(label: string, query: string): vscode.Uri {
  return vscode.Uri.from({ scheme: SCHEME, path: label, query });
}

function tooltipOf(item: Item): vscode.MarkdownString {
  const lines = [`**${item.description}**`, "", `${item.kind}, ${item.state}; cause: \`${item.cause}\``];
  if (item.reason !== "") {
    lines.push("", `Reason: ${item.reason}`);
  }
  if (item.clearance !== null) {
    lines.push("", `Cleared *${item.clearance.kind}* by ${item.clearance.clearedBy}:`, "", item.clearance.reason);
  }
  if (item.rejection !== "") {
    lines.push("", `Last clearance rejected: ${item.rejection}`);
  }
  return new vscode.MarkdownString(lines.join("\n"));
}

function iconOf(item: Item): vscode.ThemeIcon {
  if (item.state !== READY) {
    switch (item.state) {
      case "stale":
        return new vscode.ThemeIcon("history");
      case "deferred":
        return new vscode.ThemeIcon("watch");
      default:
        return new vscode.ThemeIcon("warning");
    }
  }
  switch (item.kind) {
    case "added":
      return new vscode.ThemeIcon("diff-added");
    case "removed":
      return new vscode.ThemeIcon("diff-removed");
    case "warned":
      return new vscode.ThemeIcon("info");
    case WITHDRAWN:
      return new vscode.ThemeIcon("circle-slash");
    default:
      return new vscode.ThemeIcon("diff-modified");
  }
}
