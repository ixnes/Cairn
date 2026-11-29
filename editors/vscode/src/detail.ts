// The review page: one link at a time, in the editor area. It shows the question to answer for the link, the change to
// review or the two ends to compare, and the actions; everything else (why it waits, the other links under the same
// cause, the files themselves) is one click away. "Review next" and accepting move through the links that wait for
// review, cause by cause.
//
// The page's content comes from the server's `cairn/linkDetail` request; this file only lays it out.
// Implements REQ-EDT-003. Written as plain text because cairn's adapters do not read TypeScript.

import * as vscode from "vscode";
import { LanguageClient } from "vscode-languageclient/node";
import { Item, linkOf, openItem, ReviewTree, showEnd } from "./review";

interface EndDetail {
  end: string;
  id: string;
  path: string | null;
  line: number | null;
  label: string;
  title: string;
  text: string;
  cut: boolean;
}

interface DiffLine {
  tag: "same" | "removed" | "added" | "folded";
  text: string;
}

interface Diff {
  nodeId: string;
  hasBefore: boolean;
  lines: DiffLine[];
}

interface Detail extends Item {
  ends: EndDetail[];
  diffs: Diff[];
  explanation: string;
  siblings: Item[];
  error?: string;
}

interface Answer {
  message?: string;
  error?: string;
}

interface PageMessage {
  command: string;
  note?: string;
  end?: string;
  index?: number;
}

/** The view that shows one link in the sidebar, in place of the list, while it is being reviewed. */
export const LINK_VIEW = "cairnLink";
const LIST_VIEW = "cairnReview";
const SHOWING_LINK = "cairn.review.showingLink";

export class LinkView implements vscode.WebviewViewProvider {
  private view: vscode.WebviewView | undefined;
  private current: Item | undefined;
  private detail: Detail | undefined;

  constructor(
    private readonly client: LanguageClient,
    private readonly tree: ReviewTree,
  ) {}

  /** Called by VS Code when the link view first becomes visible. */
  resolveWebviewView(view: vscode.WebviewView): void {
    this.view = view;
    view.webview.options = { enableScripts: true };
    view.webview.onDidReceiveMessage((message: PageMessage) => this.onMessage(message));
    view.onDidDispose(() => {
      this.view = undefined;
    });
    this.render();
  }

  /** Show one link in the sidebar, in place of the list. */
  async show(item: Item): Promise<void> {
    const detail = await this.client.sendRequest<Detail>("cairn/linkDetail", linkOf(item));
    if (detail.error !== undefined) {
      void vscode.window.showErrorMessage(`cairn: ${detail.error}`);
      return;
    }
    this.current = item;
    this.detail = detail;
    await this.reveal();
    await openItem({ type: "item", item });
  }

  /** Show the link after the current one in the review queue, or say there is nothing left. */
  async next(): Promise<void> {
    await this.tree.refresh();
    const queue = this.tree.queue();
    const index = this.current === undefined ? -1 : queue.findIndex((item) => sameLink(item, this.current!));
    await this.showAt(queue, index + 1);
  }

  async previous(): Promise<void> {
    const queue = this.tree.queue();
    const index = this.current === undefined ? 0 : queue.findIndex((item) => sameLink(item, this.current!));
    await this.showAt(queue, Math.max(index - 1, 0));
  }

  /** Go back to the list, where the review can be picked up again with Review next. */
  async backToList(): Promise<void> {
    await vscode.commands.executeCommand("setContext", SHOWING_LINK, false);
    await vscode.commands.executeCommand(`${LIST_VIEW}.focus`);
  }

  /** Switch the sidebar from the list to the link view, and draw the current link in it. */
  private async reveal(): Promise<void> {
    await vscode.commands.executeCommand("setContext", SHOWING_LINK, true);
    await vscode.commands.executeCommand(`${LINK_VIEW}.focus`);
    this.render();
  }

  private async showAt(queue: Item[], index: number): Promise<void> {
    const item = queue[index] ?? queue[0];
    if (item === undefined) {
      this.current = undefined;
      this.detail = undefined;
      await this.reveal();
      return;
    }
    await this.show(item);
  }

  /** After accepting or rejecting the current link it leaves the queue, so the link that followed it takes its place. */
  private async act(request: string, note: string): Promise<void> {
    if (this.current === undefined) {
      return;
    }
    const queue = this.tree.queue();
    const index = queue.findIndex((item) => sameLink(item, this.current!));
    const answer = await this.client.sendRequest<Answer>(request, { ...linkOf(this.current), note });
    if (answer.error !== undefined) {
      void vscode.window.showErrorMessage(`cairn: ${answer.error}`);
      return;
    }
    void vscode.window.setStatusBarMessage(`cairn: ${answer.message ?? ""}`, 4000);
    await this.tree.refresh();
    await this.showAt(this.tree.queue(), Math.max(index, 0));
  }

  private async onMessage(message: PageMessage): Promise<void> {
    const current = this.current;
    switch (message.command) {
      case "accept":
        await this.act("cairn/accept", message.note ?? "");
        return;
      case "reject":
        if ((message.note ?? "").trim() === "") {
          void vscode.window.showWarningMessage("cairn: say what is wrong with the clearance in the note first.");
          return;
        }
        await this.act("cairn/reject", message.note ?? "");
        return;
      case "skip":
        await this.next();
        return;
      case "previous":
        await this.previous();
        return;
      case "back":
        await this.backToList();
        return;
      case "open":
        if (current !== undefined) {
          await showEnd(message.end === "upstream" ? current.upstream : current.downstream, vscode.ViewColumn.One);
        }
        return;
      case "openBoth":
        if (current !== undefined) {
          await openItem({ type: "item", item: { ...current, changes: [] } });
        }
        return;
      case "openDiff":
        if (current !== undefined) {
          await openItem({ type: "item", item: current });
        }
        return;
      case "openSibling": {
        const sibling = this.detail?.siblings[message.index ?? -1];
        if (sibling !== undefined) {
          await this.show(sibling);
        }
        return;
      }
    }
  }

  private render(): void {
    if (this.view === undefined) {
      return;
    }
    const nonce = makeNonce();
    this.view.title = this.current === undefined ? "Link" : this.current.cause;
    this.view.webview.html = page(this.view.webview, nonce, this.detail, this.current, this.tree.queue());
  }
}

function page(webview: vscode.Webview, nonce: string, detail: Detail | undefined, current: Item | undefined, queue: Item[]): string {
  const security = [
    "default-src 'none'",
    `style-src ${webview.cspSource} 'unsafe-inline'`,
    `script-src 'nonce-${nonce}'`,
  ].join("; ");
  const body = detail === undefined || current === undefined ? donePage() : linkPage(detail, current, queue);
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="${security}">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>${STYLE}</style>
</head>
<body>
${body}
<script nonce="${nonce}">${SCRIPT}</script>
</body>
</html>`;
}

function donePage(): string {
  return `<nav><a href="#" data-command="back">← Back to list</a></nav>
<main class="done"><h1>Nothing waits for your review.</h1>
<p>Links that wait for a clearance, or are deferred, are in the Review view under <em>Show everything</em>.</p></main>`;
}

function linkPage(detail: Detail, current: Item, queue: Item[]): string {
  const index = queue.findIndex((item) => sameLink(item, current));
  const underCause = queue.filter((item) => item.cause === current.cause);
  const indexUnderCause = underCause.findIndex((item) => sameLink(item, current));
  const other = current.upstream.id === current.cause ? current.downstream.id : current.upstream.id;
  const causeEnd = detail.ends.find((end) => end.id === current.cause);
  const ready = detail.state === "ready for review";

  const where = `${esc(current.cause)}${causeEnd ? ` · ${esc(causeEnd.title)}` : ""}<br>link ${indexUnderCause + 1} of ${underCause.length} here · ${index + 1} of ${queue.length} in all`;
  const clearance = detail.clearance
    ? `<div class="note cleared"><strong>Cleared ${esc(detail.clearance.kind)}</strong> by ${esc(detail.clearance.clearedBy)}<p>${esc(detail.clearance.reason)}</p></div>`
    : "";
  const rejection = detail.rejection ? `<div class="note rejected"><strong>Last clearance rejected</strong><p>${esc(detail.rejection)}</p></div>` : "";

  const answers = quickAnswers(detail, current);

  return `<nav><a href="#" data-command="back">← Back to list</a></nav>
<header>
  <div class="where">${where}</div>
  ${
    detail.kind === "withdrawn"
      ? `<h1><span class="node">${esc(current.cause)}</span> <span class="relation">withdrawn</span></h1>`
      : `<h1><span class="node">${esc(other)}</span> <span class="relation">${esc(detail.relation)}</span> <span class="node">${esc(current.cause)}</span></h1>`
  }
  <div class="badges"><span class="badge">${esc(detail.kind)}</span><span class="badge ${ready ? "ready" : "waiting"}">${esc(detail.state)}</span></div>
</header>
<main>
  <p class="question">${esc(questionFor(detail))}</p>
  ${clearance}${rejection}
  ${answers}
</main>
<footer>
  <textarea id="note" rows="2" placeholder="${detail.clearance ? "A note: optional to accept, needed to reject" : "A note, if you want one (optional)"}"></textarea>
  <div class="actions">
    <button id="accept" ${ready ? "" : "disabled"} title="Accept (Ctrl+Enter)">Accept</button>
    ${detail.clearance ? `<button id="reject" class="secondary" ${ready ? "" : "disabled"}>Reject clearance</button>` : ""}
    <button id="skip" class="secondary" title="Skip to the next link">Skip</button>
    <button id="previous" class="secondary">Previous</button>
  </div>
</footer>`;
}

function questionFor(detail: Detail): string {
  if (detail.kind === "withdrawn") {
    return `${detail.cause} has been withdrawn: ${detail.reason}. Is the withdrawal right? Accepting it forgets ${plural(detail.withdrawnLinks.length, "reviewed link")} to it, and cairn then ignores links to it.`;
  }
  const downstream = detail.ends[1];
  const { who, verb, what } = claimOf(detail);
  switch (detail.kind) {
    case "added":
      return `New link: does ${who} ${verb} ${what}?`;
    case "suspect":
      return `${detail.cause} changed since this link was last reviewed. Does ${who} still ${verb} ${what}?`;
    case "warned":
      return `${detail.cause} changed. Does it still ${verb} ${what}?`;
    case "removed":
      return `This link is no longer written anywhere. Is it right that ${who} no longer claims to ${verb} ${what}?`;
    case "moved":
      return `This link moved to ${downstream.id}. Does ${who} ${verb} ${what}?`;
    default:
      return `This link's relation changed to ${detail.relation}. Does ${who} ${verb} ${what}?`;
  }
}

/**
 * What a link claims, as "<who> <verb> <what>": the end that acts, what it does, and to what.
 *
 * The downstream end acts on the upstream one, except where a doc explains code: there the doc is upstream and is the
 * one that explains. When that code is a test, the link is a design test's: the test checks what the section says.
 */
function claimOf(detail: Detail): { who: string; verb: string; what: string } {
  const [upstream, downstream] = detail.ends;
  const verbs: Record<string, string> = {
    implements: "implement",
    tests: "test",
    refines: "refine",
    explains: "explain",
    "relies-on": "rely on",
  };
  const docExplainsCode = detail.relation === "explains" && (upstream.label === "section" || upstream.label === "page");
  if (docExplainsCode && downstream.label === "test") {
    return { who: downstream.id, verb: "check", what: `what ${upstream.id} says` };
  }
  if (docExplainsCode) {
    return { who: upstream.id, verb: "explain", what: downstream.id };
  }
  return { who: downstream.id, verb: verbs[detail.relation] ?? detail.relation, what: upstream.id };
}

/** The quick answers: what changed, the ends, why the link waits, and the other links under the same cause. */
function quickAnswers(detail: Detail, current: Item): string {
  const changed = detail.diffs
    .map((diff) => {
      const added = diff.lines.filter((line) => line.tag === "added").length;
      const removed = diff.lines.filter((line) => line.tag === "removed").length;
      const kept = diff.hasBefore ? "" : " (no text was kept from the last review)";
      return `<li><a href="#" data-command="openDiff">What changed in ${esc(diff.nodeId)}</a><span class="dim">: ${plural(added, "line")} added, ${removed} removed${kept}</span></li>`;
    })
    .join("");
  const ends = detail.ends
    .map((end) => {
      const where = end.path ? ` · ${esc(end.path)}:${end.line ?? 1}` : "";
      return `<li><span class="end">${esc(end.end)}</span> <a href="#" data-command="open" data-end="${esc(end.end)}">${esc(end.id)}</a><span class="dim"> ${esc(end.label)}${where}</span></li>`;
    })
    .join("");
  const siblings =
    detail.siblings
      .map(
        (sibling, index) =>
          `<li><a href="#" data-command="openSibling" data-index="${index}">${esc(sibling.upstream.id === current.cause ? sibling.downstream.id : sibling.upstream.id)}</a><span class="dim"> ${esc(sibling.relation)} · ${esc(sibling.kind)}, ${esc(sibling.state)}</span></li>`,
      )
      .join("") || `<li class="dim">none</li>`;
  const forgotten = detail.withdrawnLinks
    .map((link) => `<li>${esc(link.downstream)} <span class="dim">${esc(link.relation)}</span> ${esc(link.upstream)}</li>`)
    .join("");
  const withdrawn =
    detail.kind === "withdrawn"
      ? `<details open><summary>Reviewed links it forgets (${detail.withdrawnLinks.length})</summary><ul class="answers">${forgotten || `<li class="dim">none</li>`}</ul></details>`
      : "";
  return `${withdrawn}<ul class="answers">
  ${changed}
  <li><a href="#" data-command="openBoth">Show both ends side by side</a></li>
  ${ends}
</ul>
<details><summary>Why does it wait?</summary><pre class="plain">${esc(detail.explanation)}</pre></details>
<details><summary>Other links of ${esc(current.cause)} (${detail.siblings.length})</summary><ul class="answers">${siblings}</ul></details>
`;
}

function plural(count: number, word: string): string {
  return `${count} ${word}${count === 1 ? "" : "s"}`;
}

function sameLink(first: Item, second: Item): boolean {
  return first.downstream.id === second.downstream.id && first.upstream.id === second.upstream.id && first.relation === second.relation;
}

function esc(text: string): string {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function makeNonce(): string {
  const characters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
  let nonce = "";
  for (let i = 0; i < 32; i++) {
    nonce += characters.charAt(Math.floor(Math.random() * characters.length));
  }
  return nonce;
}

const STYLE = `
body { font-family: var(--vscode-font-family); font-size: var(--vscode-font-size); color: var(--vscode-foreground);
  background: var(--vscode-sideBar-background); padding: 0 12px 150px; }
nav { padding: 8px 0 0; }
header { padding: 8px 0 8px; border-bottom: 1px solid var(--vscode-panel-border); }
.where { color: var(--vscode-descriptionForeground); font-size: 0.92em; }
h1 { font-size: 1.1em; margin: 6px 0; font-weight: 600; overflow-wrap: anywhere; }
h1 .node { font-family: var(--vscode-editor-font-family); }
h1 .relation { color: var(--vscode-textLink-foreground); font-weight: 400; padding: 0 4px; }
h2 { font-size: 1em; margin: 16px 0 6px; font-weight: 600; overflow-wrap: anywhere; }
summary { overflow-wrap: anywhere; }
.badges { display: flex; gap: 6px; }
.badge { border: 1px solid var(--vscode-panel-border); border-radius: 10px; padding: 1px 9px; font-size: 0.85em; }
.badge.ready { background: var(--vscode-testing-iconPassed, #3c8); color: var(--vscode-editor-background); border-color: transparent; }
.badge.waiting { background: var(--vscode-editorWarning-foreground); color: var(--vscode-editor-background); border-color: transparent; }
.question { font-size: 1.05em; margin: 12px 0 6px; overflow-wrap: anywhere; }
.note { border-left: 3px solid var(--vscode-textLink-foreground); padding: 6px 12px; margin: 10px 0;
  background: var(--vscode-textBlockQuote-background); }
.note.rejected { border-left-color: var(--vscode-editorError-foreground); }
.note p { margin: 4px 0 0; }
pre.plain { font-family: var(--vscode-editor-font-family); font-size: var(--vscode-editor-font-size); margin: 0;
  background: var(--vscode-textCodeBlock-background); padding: 8px; white-space: pre-wrap; overflow-wrap: anywhere; }
details { margin: 14px 0; }
summary { cursor: pointer; color: var(--vscode-textLink-foreground); }
summary .dim, h2 .dim { color: var(--vscode-descriptionForeground); font-weight: 400; }
.end { text-transform: uppercase; font-size: 0.78em; letter-spacing: .05em; color: var(--vscode-descriptionForeground); }
.dim { color: var(--vscode-descriptionForeground); }
.links a, a { color: var(--vscode-textLink-foreground); text-decoration: none; }
.links { margin-top: 18px; }
footer { position: fixed; left: 0; right: 0; bottom: 0; padding: 8px 12px 10px; background: var(--vscode-sideBar-background);
  border-top: 1px solid var(--vscode-panel-border); }
footer textarea { width: 100%; box-sizing: border-box; font-family: inherit; color: var(--vscode-input-foreground);
  background: var(--vscode-input-background); border: 1px solid var(--vscode-input-border, transparent); padding: 6px; }
.actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
button { font-family: inherit; padding: 5px 12px; border: none; cursor: pointer; color: var(--vscode-button-foreground);
  background: var(--vscode-button-background); }
button:hover { background: var(--vscode-button-hoverBackground); }
button.secondary { color: var(--vscode-button-secondaryForeground); background: var(--vscode-button-secondaryBackground); }
button.secondary:hover { background: var(--vscode-button-secondaryHoverBackground); }
button:disabled { opacity: .5; cursor: default; }
main.done { padding-top: 16px; }
ul.answers { list-style: none; padding: 0; margin: 12px 0; }
ul.answers li { padding: 3px 0; overflow-wrap: anywhere; }
`;

const SCRIPT = `
const vscode = acquireVsCodeApi();
const note = () => (document.getElementById("note") || { value: "" }).value;
const send = (command, extra) => vscode.postMessage(Object.assign({ command, note: note() }, extra || {}));
for (const id of ["accept", "reject", "skip", "previous"]) {
  const button = document.getElementById(id);
  if (button) button.addEventListener("click", () => send(id));
}
for (const link of document.querySelectorAll("[data-command]")) {
  link.addEventListener("click", (event) => {
    event.preventDefault();
    send(link.dataset.command, { end: link.dataset.end, index: Number(link.dataset.index) });
  });
}
document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    const accept = document.getElementById("accept");
    if (accept && !accept.disabled) send("accept");
  }
});
`;
