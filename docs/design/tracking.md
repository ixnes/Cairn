# Tracking: suspects, clearance and review

How cairn notices that a link may no longer hold, and how people resolve it. Written before the code, walked through
with the owner ([[plan#before-slice-2]]), and built in slice 2a; [[#as-built]] lists what building it settled. The
requirements are in [[spec/tracking]].

## The story {#story}

Today cairn knows which links exist. Slice 2 makes it remember what each linked thing looked like when a person last
reviewed the link, and notice when that changes.

1. Each tracked node gets a **fingerprint**: a hash of its content, ignoring formatting ([[#fingerprints]]).
2. `cairn.lock` records, for every tracked link, the fingerprints of the ends its rule watches, as they were at the last
   review ([[#lock-file]]). Next to it, `.cairn/snapshots/` keeps the text each fingerprint was computed from
   ([[#snapshots]]).
3. On every run, cairn recomputes the fingerprints. When a watched end's fingerprint differs from the lock file, the
   **rule** for that relation decides what happens: the link becomes **suspect**, gets a **warning**, or nothing
   ([[#rules]]). Links added, removed or changed since the lock file are **link-set events** ([[#link-set]]).
4. Someone, often the agent that made the change, **clears** each suspect link or event: `updated` (the other end was
   fixed), `no-impact` (it still holds, and why) or `deferred` (known, not fixed yet), with a reason ([[#clearance]]).
5. A person **reviews** each clearance. They see the cause's text as it was at the last review next to what it is now,
   built from the snapshots, and accept or reject. Accepting writes the new fingerprints and snapshots to the lock
   file, and the link is quiet again until something changes.

`cairn status` shows where everything stands; `cairn explain` says why one link is suspect; `cairn impact` says what
would become suspect if a node changed ([[REQ-QRY-011]], [[REQ-QRY-012]]). [[traces/review]] follows a review from the
panel hop by hop.

Where to start reading the code: [[src/cairn/tracking.py::assess]], which compares the graph with the lock file and
returns what waits; then [[src/cairn/tracking.py::clear]], [[src/cairn/tracking.py::accept]] and
[[src/cairn/tracking.py::reject]]. [[#as-built]] says which module holds what.

### A link's life {#states}

```
                 cairn review (accept)
   new ─────────────────────────────────────────► reviewed
    │ (link-set event "added")                     │  ▲
                                                   │  │ cairn review (accept)
          a watched end changes (rule: suspect)    ▼  │
                                                 suspect ──cairn clear──► cleared ──┐
                                                   ▲                                │
                                                   └──────── cairn review (reject) ◄┘
```

A `warn` rule produces a warning instead of a suspect: it is shown, but nothing has to be cleared. A link cleared as
`deferred` stays suspect, with its clearance shown ([[REQ-CLR-003]]).

## How the code meets its requirements {#how}

### Fingerprints {#fingerprints}
explains: [[REQ-FP-001]], [[REQ-FP-002]], [[REQ-FP-003]], [[REQ-FP-004]], [[REQ-FP-005]]

A fingerprint is a SHA-256 of a node's **normalized content**, so that only a change in meaning changes it:

| Node | Content | Normalized by |
|---|---|---|
| Requirement | its statement, and its `tested-by:` field | whitespace collapsed |
| Doc section | its body | whitespace collapsed, Markdown emphasis removed |
| Code (module or symbol) | its syntax tree, docstrings included | comments removed, whitespace collapsed |
| Principle | its body, like a doc section | as a doc section |

Code is fingerprinted from tree-sitter's tree ([[design/python#tree-sitter]]): the adapter walks it, skips comment
nodes, and joins the remaining tokens with single spaces. Reformatting, or editing a comment (links included), leaves
the fingerprint unchanged. A link added in a comment is a link-set event instead ([[#link-set]]).

A module's fingerprint covers the whole file, so it changes on almost any edit. That is why the default rules never
watch code from the code side for anything stronger than a warning.

### The lock file {#lock-file}
explains: [[REQ-LCK-001]], [[REQ-LCK-002]], [[REQ-LCK-004]]

`cairn.lock` is TOML, at the repository root, committed. It holds current state only; history is in git, and the story
is on the change page. One entry per tracked link, sorted by downstream node, upstream node and relation, always written
the same way, so two branches that touch different links touch different lines:

```toml
[[link]]
downstream = "src/cairn/navigation.py::completions"
upstream = "REQ-EDT-007"
relation = "implements"
upstream_fingerprint = "9f2c…"      # watched: the rule for implements watches upstream (suspect)
downstream_fingerprint = "41ab…"    # watched: and downstream (warn)
reviewed_by = "Erik Lampe <…>"
reviewed_at = "2026-11-23"

[link.clearance]                     # present only while a clearance waits for review
kind = "no-impact"
reason = "Completion only lists IDs; the new wording about titles does not change what is offered."
cause = "REQ-EDT-007"
cleared_by = "…"
cleared_at_fingerprint = "c07d…"     # see Open: stale clearances
```

Principles are recorded the same way, as entries with one fingerprint and no link ([[REQ-LCK-004]]).

An accepted withdrawal ([[#withdrawn]]) is a `[[withdrawn]]` entry after the links, sorted by requirement:

```toml
[[withdrawn]]
requirement = "REQ-USE-005"
reason = "It is a writing rule, not behavior that a test or verification step could check; it is now a style rule."
reviewed_by = "Erik Lampe <…>"
reviewed_at = "2026-11-23"
```

### Snapshots {#snapshots}
explains: [[REQ-LCK-003]], [[REQ-CLR-005]]

A fingerprint says *that* something changed, not *what*. To show the reviewer what changed, cairn keeps the text behind
every fingerprint the lock file mentions, in `.cairn/snapshots/<fingerprint>`, committed. A file is named by the hash of
its content, so it never changes once written and two links to the same node share it.

- **Written** when a review is accepted, for the fingerprints that review records, and
  when a link is cleared, for the fingerprint it was cleared against.
- **Read** when a clearance is reviewed: the diff is the snapshot of the cause at its last review against the snapshot
  it was cleared against. Both are files in the repository, so the diff is the same on every machine and after any
  merge.
- **Pruned** when the lock file is written: a snapshot no entry mentions any more is deleted. Old versions remain in
  git history.

**A snapshot is raw text.** The fingerprint is of the normalized form, but a diff of normalized code (no comments,
one line) is unreadable, so a snapshot holds the node's text as written, keyed by its fingerprint. Two versions that
differ only in formatting share a fingerprint, so only the first is kept, which is harmless. Decided by the owner in
the walkthrough.

### Rules {#rules}
explains: [[REQ-RUL-001]], [[REQ-RUL-002]], [[REQ-RUL-003]], [[REQ-RUL-004]], [[REQ-RUL-005]]

A rule is a row: relation, which end it watches, level. Upstream is the intent side ([[REQ-RUL-002]]). The defaults
([[REQ-RUL-003]]) make an intent change suspect and a code change at most a warning, and watch `tests` links at both
ends, because an agent quietly weakening a test is a common failure. `cairn.toml` can replace any row. Suspicion goes
one hop: a suspect link does not make others suspect, so a change upstream does not flood everything below it.

### Link-set events {#link-set}
explains: [[REQ-LST-001]], [[REQ-LST-002]]

Links are not part of any fingerprint ([[#why]]). The tracked links in the repository are compared with the entries in
the lock file, the same way `cairn diff` compares two graphs ([[design/diff#compared]]). Each difference is an event to
clear and review: **added**, **removed**, **relation changed**, or **moved** (removed and added with the same upstream
and relation). A removed `tests` link matters most: it is evidence disappearing.

### Clearance and review {#clearance}
explains: [[REQ-CLR-001]], [[REQ-CLR-002]], [[REQ-CLR-003]], [[REQ-CLR-004]], [[REQ-CLR-006]], [[REQ-CLR-008]],
[[REQ-CLR-009]]

`cairn clear <link> --kind <kind> --reason "<reason>"` records a clearance with the cause and the clearer's git
identity. Cairn rejects an empty or one-word reason; it does not judge the substance. `cairn review` then shows pending
clearances **grouped by cause**, so one requirement change that touches eight links shows its diff once, and records
`accept` or `reject` with the reviewer's git identity. Identity is honest, not tamper-proof: enough for a development
aid next to real code review ([[approach#not-quality-records]]).

**Clearing and reviewing are two acts by two parties.** Whoever caused a change clears what it disturbed, because they
have the context: usually the coding agent, sometimes a person who edited by hand. A person reviews each clearance,
because they have the judgment. So a clearance records two things: the **person responsible** (the git identity of the
checkout it was made in) and, when someone else did it, the **actor** (`cairn clear --by`, or `CAIRN_ACTOR`), shown as
"cleared by Claude Code for Erik Lampe" ([[REQ-CLR-008]]). Neither hides the other: the agent cannot pass its work off
as the person's, and responsibility does not vanish into "an agent did it". `AGENTS.md` asks agents to clear what their
changes disturb, under their own name, before saying a task is done, and never to review. The MCP server (slice 3) will
record the actor from the client's own name, so an agent will not choose it.

**Clearing a whole cause.** One change to a requirement can make many links suspect; `cairn clear --cause` clears all
of them that need it with one kind and reason ([[REQ-CLR-009]]), and a link that differs can be cleared on its own
first. **`intended`** is the kind for a link removed, moved or changed on purpose; a suspect link is `updated`,
`no-impact` or `deferred`.

A person who clears their own edit may also review it, which is not two parties. This is allowed and, for now, not
marked; showing "cleared and reviewed by the same person", and a setting to forbid it in teams, are deferred.

The cause of a link-set event is the link's upstream end: for an added `implements` link, the requirement. So when many
links are added at once, review is grouped by requirement, and each group shows the requirement with the code, tests
and docs newly linked to it.

**The first run has no baseline.** With no lock file, every tracked link is an *added* event, cleared and reviewed like
any other. Grouped by requirement, that is a structured review of the whole repository, which the owner chose over
recording the current state unreviewed. A baseline command can be added later for a repository too large to review
this way.

### Withdrawn requirements {#withdrawn}
explains: [[REQ-LST-003]], [[REQ-LST-004]], [[REQ-LNK-020]]

A withdrawn requirement ([[REQ-FMT-013]]) stays in the graph, so links to it resolve, but `assess` leaves every link
to or from it out of the links it compares with the lock file. Nothing about it is added, suspect, warned or moved.
The lock entries of its links, which would otherwise be removed events, are folded into one **withdrawn** item per
requirement whose withdrawal `cairn.lock` does not record yet. Its cause is the requirement; it has no link of its own.

A withdrawal is reviewed directly, like an added link: it is the owner's decision already, recorded as an intent
change, so a clearance would add nothing. Accepting it deletes the folded entries and writes a `[[withdrawn]]` entry
([[#lock-file]]); from then on the requirement has no items. A link written to it later is ignored too, and `cairn
check` warns about it, as about every tracked link left to a withdrawn requirement, at each place it is written, so
the links a withdrawal leaves behind are found and removed. References are not warned about: a change page that
mentions the requirement is history.

On the command line a withdrawal is named by the requirement alone (`cairn accept REQ-USE-005`); in the panel it
is an item whose question is whether the withdrawal is right, listing the links it forgets.

Rejected: reporting each reviewed link as a removed event, which is what happened before the field existed. Five
withdrawn requirements gave the owner the same question several times over, and none of the answers said anything
the withdrawal had not.

### As built {#as-built}

What slice 2a settled that the design above left open:

- **Modules.** Fingerprints are computed by the readers as they read ([[src/cairn/fingerprints.py]]), and every node
  keeps its text as written for its snapshot. [[src/cairn/rules.py]] holds the rules and decides which end of a link is
  upstream; [[src/cairn/lock.py]] reads and writes the lock file and snapshots; [[src/cairn/tracking.py]] compares the
  graph with the lock file and does clearing, accepting and rejecting; [[src/cairn/report.py]] writes the text of the
  commands. The CLI and, in slice 2b, the review panel call the same functions.
- **Fingerprints are the first 12 hex digits of a SHA-256**, short enough to read in the lock file and a snapshot's
  name. A module's fingerprint covers the whole file; a page's covers the whole page.
- **The review items.** Comparing the graph with the lock file gives one item per link that waits, with a kind (added,
  suspect, warned, removed, relation changed, moved) and a state (needs clearance, stale, deferred, ready for review).
  A link that only has warnings is reviewed directly, like an added link ([[REQ-CLR-004]]).
- **Only a clearance can be rejected.** An added or warned link that is wrong is fixed in the files, not rejected.
- **A deferred clearance cannot be accepted**: the link stays suspect until it is cleared as `updated` or
  `no-impact` ([[REQ-CLR-003]]).
- **The commands** are `cairn status`, `explain`, `impact`, `clear`, `review`, `accept` (one link, or every ready link
  under `--cause`) and `reject`. A link is named by its two ends in either order, and `--relation` when two links join
  the same nodes.
- **A relation changed event cannot happen yet**: today every pair of node kinds allows only one relation. It will
  matter once `relies-on` exists (slice 2c).

## Why it is built this way {#why}

**Fingerprints cover content only.** A requirement's covers its statement (not its title, fields or notes), a doc
section's its body, and code its syntax tree without comments. Docstrings are included, because they are the contract.
Formatting never changes a fingerprint, so it never raises a suspect.

**Links are diffed, not fingerprinted.** Putting a node's links into its fingerprint was considered and rejected: a
symbol's fingerprint is what other links watch, so adding a third link to a test would make its first two suspect.
Comparing the links found with those in the lock file gives named events instead ([[#link-set]]), and since links in
comments are parsed but comments are not fingerprinted, writing a link never changes the fingerprint of the code it sits
in.

**Rules are data.** This policy is the part most likely to change as the process develops and the most important to get
right, and a table of a dozen lines is easy to review and to change. `cairn explain` names the rule that fired.
Suspicion was first proposed from both ends of every link; that would make every edit to a linked function demand a
clearance, and people would learn to clear without reading, so it flows downward instead. Rules are written in terms of
**upstream** and **downstream** rather than the link's written origin and target, because the same relation can be
written from either end (`Design:` in code, `explains:` in a doc).

**Snapshots, not commits.** The reviewer must see what changed, and a hash cannot show that. Recording the commit of
the last review was rejected because squash merges, the default on some code hosts, delete those commits; the lock file
would then point at history that no longer exists. Snapshots cost some files in the repository and survive any way of
merging.

**Clearance is honest, not tamper-proof.** Anyone can clear, and the clearing identity is recorded; review is recorded
with the reviewer's git identity. The tool rejects empty or one-word reasons and does not pretend to judge substance.
That is enough for a development aid alongside real code review ([[approach#not-quality-records]]). The review record
is plain data in the repository, so the editor panel is the first place to review and a code-host bot could be a later
one.

**The lock file holds current state only.** History is in git, and the narrative is on the change page.

### Questions from the walkthrough {#open}

All four were answered by the owner in the walkthrough.

1. **The baseline.** On the first run there is no lock file, so every one of this repository's ~230 tracked links would
   be an "added" event to clear and review. The proposal was `cairn lock --baseline`, recording the current state as an
   unreviewed starting point. **Answered:** no baseline; the owner reviews everything, grouped by requirement
   ([[#clearance]]).
2. **Stale clearances.** A link is cleared, then its cause changes again before review. The proposal is that a
   clearance records the fingerprint it was cleared against; if the cause has moved on, the clearance is stale and the
   link is suspect again, so a reviewer never accepts a diff the clearer did not see. It needs a new requirement.
   **Answered:** yes ([[REQ-CLR-007]]).
3. **Raw or normalized snapshots.** **Answered:** raw text, so the diff is readable ([[#snapshots]]);
   [[REQ-LCK-003]] says so.
4. **One entry per link, or nodes and links apart?** Per link (as above) repeats a node's fingerprint in each of its
   links but keeps the review of one link on one entry. A node table plus a link table is smaller and changes fewer
   lines when one node changes. The proposal is per link, for legibility. **Answered:** one entry per link. It is
   needed, not only easier to read: each link is reviewed on its own, so after a node changes some of its links can
   be reviewed at the new version and others still at the old one, and only a per-link fingerprint can say so.

## Traps {#traps}

- A module node's fingerprint changes on nearly every edit to its file; a rule that made module changes suspect would
  make people clear without reading.
- Comments are not fingerprinted, but links are read from comments. Editing a link changes the link set, not a
  fingerprint.
- Two branches that clear the same link conflict on its lock entry. The fix is to rerun cairn after the merge, not to
  resolve the conflict by hand.

## Testing {#testing}

`tests/test_tracking.py` builds a scratch repository, accepts its links, edits files and checks what waits: one claim
per rule, state and event, withdrawals included. `tests/test_fingerprints.py`, `tests/test_lock.py` and `tests/test_rules.py` pin down the
parts; `tests/test_tracking_cli.py` runs the commands end to end. The design was also tried by hand in a scratch
repository before the tests were written ([[changes/slice-2]], decision 7).
