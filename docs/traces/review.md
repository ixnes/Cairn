# Trace: a review from the panel

What happens, hop by hop, when you press **Review next** in cairn's sidebar in VS Code, look at the link it shows, and
accept it.

## 0. Before: the list {#before}

When the extension started (`editors/vscode/src/extension.ts`), it registered the list (`ReviewTree` in
`editors/vscode/src/review.ts`) and the link view (`LinkView` in `editors/vscode/src/detail.ts`), and a watcher on
`cairn.lock`. The list fills itself with the `cairn/reviewItems` request: the server's handler calls
[[src/cairn/review_requests.py::review_items]], which reads `cairn.lock` ([[src/cairn/lock.py::read_lock]]) and
compares it with the current graph ([[src/cairn/tracking.py::assess]]). Each waiting link comes back as plain JSON:
its ends, relation, kind, state and cause.

## 1. Review next {#next}

The command `cairn.review.next` calls `LinkView.next`. It refreshes the list, takes the **queue** (the links ready for
review, ordered by area, cause, then link), and shows the one after the current link, or the first.

## 2. The link's detail {#detail}

`LinkView.show` sends `cairn/linkDetail` with the link's two ends and relation. On the server,
[[src/cairn/review_requests.py::link_detail]] reads the lock again, assesses, finds the item
([[src/cairn/tracking.py::find_item]]), and adds what the control panel shows: both ends' text, the change in the
cause as diff lines (from the snapshots, [[src/cairn/tracking.py::text_changes]]), why it waits
([[src/cairn/report.py::format_explain]]), and the other links under the same cause. A refused request answers with
`{"error": ...}`, and the extension shows it as an error message.

## 3. Showing it {#show}

The sidebar swaps the list for the link view, which lays out the detail (every value escaped). At the same time
`openItem` opens the link in the editor area: VS Code's diff for a suspect or warned link, whose two sides are fetched
from the server with `cairn/snapshotText` and `cairn/nodeText`, or both ends side by side for a new link
([[design/editor#review-panel]]).

## 4. Accepting {#accept}

**Accept** (or Ctrl+Enter) posts a message from the page to `LinkView`, which sends `cairn/accept` with the link and
the note. [[src/cairn/review_requests.py::accept_link]] finds the item again, and
[[src/cairn/tracking.py::accept]] records it: for each end its rule watches, it writes the node's text as a snapshot
and keeps its fingerprint, then puts a new lock entry with the reviewer's git identity
([[src/cairn/tracking.py::git_identity]]) and today's date. [[src/cairn/lock.py::write_lock]] writes `cairn.lock`
sorted, and prunes snapshots no entry mentions ([[design/tracking#lock-file]], [[design/tracking#snapshots]]).

## 5. Moving on {#move-on}

The server answers with a sentence ("Accepted ..."), shown in the status bar. The link view refreshes the list, and
since the accepted link left the queue, the link that followed it takes its place. The watcher on `cairn.lock` also
refreshes the list, so the same happens after `cairn accept` on the command line.
