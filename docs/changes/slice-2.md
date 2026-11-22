# Slice 2: suspects

## Summary

Cairn now remembers what each linked thing looked like when its link was last reviewed, reports links that may no
longer hold, and lets people clear and review them from the command line: `cairn status`, `explain`, `impact`, `clear`,
`review`, `accept` and `reject` (slice 2a), and in VS Code's review panel (slice 2b). The design was written first
and walked through with the owner ([[design/tracking]]).

## Intent changes

1. **The plan's order, by the owner.** The test rework ([[plan#tests-as-claims]]) moves from before slice 2 to after
   it, so suspect tracking and review come first. Tests written in this slice already follow [[testing]].
2. **[[REQ-LCK-003]]: a snapshot is the node's text as written**, not the normalized text its fingerprint is computed
   from, so the reviewer's diff is readable. Decided by the owner in the walkthrough.
3. **[[REQ-CLR-007]], new: a clearance of an older version is stale.** Proposed in the walkthrough with an example and
   accepted by the owner: a reviewer can only accept a clearance made against what the cause says now.
4. **The plan's order and slice 2, by the owner** ([[plan#order]]): slice 2 is split into 2a (suspects and review from
   the command line), 2b (the review panel, moved up from slice 5) and 2c (the approach additions). After 2b come the
   owner's check, the docs restructure and test rework, the owner's systematic review, then 2c. The command registry
   ([[REQ-QRY-001]]) moves to slice 3, where the MCP server is the first second frontend; this was the agent's call,
   flagged here.
5. **[[REQ-CLR-001]] and [[REQ-CLR-004]]: an added link, and a link with only warnings, are reviewed directly**,
   without a clearance. Chosen by the owner for added links, so the first run is a review of the whole repository and
   not ~290 agent-written reasons; extended by the agent to warned links, which have nothing to explain either.

## Decisions

1. **[[design/tracking]] is written ahead of the code**, as [[plan#before-slice-2]] says. Its four *Open* questions are
   for the walkthrough: a baseline for the first run, stale clearances, raw or normalized snapshots, and the shape of
   the lock file. The first two would be new requirements; the third changes [[REQ-LCK-003]].
2. **No baseline.** The owner chose to review every existing link rather than record the current state as an
   unreviewed starting point. On the first run every tracked link is an *added* event; review is grouped by each
   event's cause, its upstream end, so it goes requirement by requirement ([[design/tracking#clearance]]). That the
   cause of a link-set event is its upstream end is a design choice, not yet in the spec.
3. **One lock entry per link.** Accepted by the owner in the walkthrough. Each link is reviewed on its own, so each
   needs its own record of the version it was reviewed at ([[design/tracking#lock-file]]).
4. **The walkthrough is done** ([[plan#before-slice-2]]); [[design/tracking#open]] records the four answers.
5. **What building slice 2a settled** is in [[design/tracking#as-built]]: the modules, 12-digit fingerprints, the
   review items and their states, that only a clearance can be rejected, that a deferred clearance cannot be accepted,
   the commands, and that a relation changed event cannot happen until `relies-on` exists.
6. **A requirement's fingerprint normalizes whitespace only**, as [[REQ-FP-001]] says; a doc section's also drops
   emphasis, as [[REQ-FP-002]] says.
7. **Tested by hand in a scratch repository** before the tests were written: first run, accept, edit, suspect,
   explain, clear, review with the diff, a second edit making the clearance stale, and accept refused.
8. **The review panel is a tree in the Explorer and VS Code's own diff**, not a custom webview: a tree grouped by
   cause, a diff of read-only documents the server supplies, and inline accept and reject buttons
   ([[design/editor#review-panel]]). It is far smaller than a webview, and the logic stays in the server
   ([[src/cairn/review_requests.py]]). It refreshes after each action, after a save, and when `cairn.lock` changes.
9. **A refused panel action answers with `{"error": ...}`** instead of failing the request, so the extension can show
   the reason.
10. **The panel, reworked after the owner's first look.** A flat list of 94 causes under the Explorer was too much to
    look at; the owner liked seeing a requirement's links together and the two ends opening side by side, and wanted
    "a cleaner way of seeing the portion you need to concern yourself with". So: cairn's own view in the activity bar,
    with an icon of four stacked stones; only links ready for review by default, with a toggle for everything; grouping
    by area, then cause, collapsed; and a focus mode, **Review next**, that shows one cause, opens its links one after
    another as they are accepted, then moves to the next cause, with a status bar item showing where the review is
    ([[design/editor#review-panel]]). The server's requests did not change. Extension version 0.3.0.
    **Reversal of the version number:** the owner asked not to raise the version on every iteration. The extension is
    0.2.0 for all of slice 2; reinstalling it needs `code --install-extension ... --force`.
11. **A review page, one link at a time.** After trying 0.3.0, the owner asked for "a detailed view for every link to be
    reviewed", cycled through by Review next, showing only what relates to that link, with the main information first
    and other questions a click or two away. So review moved from the tree into a page in the editor area (a webview,
    which decision 8 had avoided): the link, the question to answer, the clearance, the change as diff lines or both
    ends' text, and Accept, Reject, Skip and Previous; why it waits, the cause's other links and the files are one click
    away ([[design/editor#review-panel]]). The tree stays as the overview and opens links on the page. The page's
    content comes from one new request, `cairn/linkDetail`, built and tested on the server. **Reversal, after the owner
    tried it:** the detail belongs in the sidebar, not in an editor tab. The owner meant that Review next, or clicking a
    link in the list, shows the link's detail *in the panel*, with a way back to the list. The page is now a webview
    view in cairn's sidebar, shown in place of the list; **← Back to list** swaps back ([[design/editor#review-panel]]).
    The list's focus mode (narrowing it to one cause) was removed: with the list hidden during review it had nothing
    left to do. The status bar now counts links, not causes. **Then, after the owner's next look:** the sidebar is a
    *control panel*, not a view: no code in it. Opening a link opens the editor split (the diff, or both ends side by
    side), and the sidebar shows the link, the question, the clearance, quick answers (what changed in a line, the ends,
    why it waits, the cause's other links, each openable) and the actions. Each link in the list also gets a **→ Review
    this link** button, as a visible way to open a specific link besides a click. **And:** a link opens from the list on
    a double click, as the owner asked; a single click opens it in the editor without the control panel (the owner's
    correction). VS Code's tree reports every click, not double clicks, so two clicks on the same link within half a
    second count as one.

## Changes

- New: [[design/tracking]], this page.
- [[plan#tests-as-claims]]: after slice 2b; [[plan#order]]; slice 2 split into 2a, 2b and 2c.
- Spec: [[REQ-LCK-003]], [[REQ-CLR-001]], [[REQ-CLR-004]]; [[REQ-CLR-007]], new.
- Fingerprints: [[src/cairn/fingerprints.py]], computed by [[src/cairn/markdown.py]] and
  [[src/cairn/adapters/python.py]]; every node keeps its fingerprint and its text as written ([[src/cairn/model.py]]).
- Rules: [[src/cairn/rules.py]], with `[[rule]]` overrides read by [[src/cairn/config.py]].
- Lock file and snapshots: [[src/cairn/lock.py]].
- Tracking: [[src/cairn/tracking.py]] (review items, clear, accept, reject, impact); [[src/cairn/report.py]] (the
  text of `status`, `explain`, `impact` and `review`); [[src/cairn/cli.py]] (the commands).
- Tests: `tests/test_fingerprints.py`, `tests/test_lock.py`, `tests/test_rules.py`, `tests/test_tracking.py`,
  `tests/test_tracking_cli.py`, each test's docstring a claim ([[testing]]).
- [[architecture#parts]], `README.md`.
- Review panel: [[src/cairn/review_requests.py]] and its registration in [[src/cairn/lsp.py]]; `editors/vscode`
  (`src/review.ts`, `src/extension.ts`, `package.json`: the view, commands and buttons; version 0.2.0);
  [[design/editor#review-panel]]; `tests/test_review_panel.py`. The review page: `src/detail.ts`, the
  `cairn/linkDetail` request in [[src/cairn/review_requests.py]], and its tests.

## Verification

- `uv run ruff format`, `uv run ruff check`, `uv run mypy` (strict, 37 files): clean.
- `uv run pytest`: 115 passed, 33 of them new for slice 2a.
- `uv run cairn check`: 0 errors, 0 warnings.
- On this repository, with no lock file: 291 added links under 94 causes, all ready for review. No `cairn.lock` is
  written here yet; the owner's review creates it.
- The panel's requests were driven by hand against the scratch repository (list, both texts of a diff, accept), and
  `tests/test_review_panel.py` drives them the way the extension does; it passed three runs in a row.
- The extension compiles and packages (`editors/vscode/cairn-0.2.0.vsix`, not committed).
- The owner installed the first panel and then the reworked one (decisions 10 and 11). The review page (decision 11)
  compiles and packages as 0.2.0, with its icon, which was rendered and checked at 24 px on dark and light backgrounds.
  The `cairn/linkDetail` request it is built on is tested end to end. The owner tried the page in an editor tab and
  asked for it in the sidebar (decision 11); the sidebar version compiles and packages, and has not been looked at in
  VS Code.

## Open questions

1. The four open questions in [[design/tracking#open]]. **Answered** in the walkthrough.
2. Should the cause of a link-set event being its upstream end (decision 2) be a requirement?
