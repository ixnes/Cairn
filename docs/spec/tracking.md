# Tracking

## Fingerprints

### Requirement fingerprint {#REQ-FP-001}

A requirement's fingerprint is a hash of its statement with whitespace normalized. The title, fields and notes are not
part of it, except the `tested-by:` field ([[REQ-FP-005]]).

### Doc section fingerprint {#REQ-FP-002}

A doc section's fingerprint is a hash of its body with whitespace and Markdown emphasis normalized.

### Code fingerprint {#REQ-FP-003}

A code anchor's fingerprint is a hash of its syntax tree with comments removed and whitespace normalized. Docstrings are
part of it.

### Whitespace and comments never change a fingerprint {#REQ-FP-004}
refines: [[REQ-FP-003]]

Changing only the whitespace and line breaks of code, or adding, removing or editing a comment (links included),
leaves its fingerprint unchanged.

Note: A formatter can do more than that. A trailing comma, the quotes of a string or redundant brackets that it adds
or removes are tokens of the code, so they change the fingerprint.

### Declared testing is fingerprinted {#REQ-FP-005}

A requirement's fingerprint also covers its `tested-by:` field ([[REQ-FMT-010]]), so adding, changing or removing the
declaration makes the requirement's links suspect.

## The lock file

### The lock file records tracked links {#REQ-LCK-001}

`cairn.lock`, in TOML, records each tracked link: its downstream and upstream node, its relation, the fingerprints its
rules watch, and its clearance and review if it has them.

### Merge-friendly layout {#REQ-LCK-002}

Entries in `cairn.lock` are sorted by downstream node, upstream node and relation, and are written the same way every
time, so that unrelated changes do not touch the same lines.

### Snapshots {#REQ-LCK-003}

For every fingerprint recorded in `cairn.lock`, the text of the node it was computed from, as written, is kept in
`.cairn/snapshots/`, named by the fingerprint, and committed.

### Principles are recorded {#REQ-LCK-004}

`cairn.lock` records the fingerprint of every principle ([[REQ-FMT-011]]), whether or not anything links to it. A
principle whose fingerprint differs from the recorded one is reported by `status` as changed until it is reviewed.

## Rules

### Rules are a table {#REQ-RUL-001}

What happens when a watched end of a tracked link changes is decided by a table of rules. Each rule names a relation,
the end it watches (`upstream`, `downstream` or `both`) and a level (`suspect`, `warn` or `none`). Cairn ships default
rules, and `cairn.toml` can replace any of them.

### Upstream and downstream {#REQ-RUL-002}

The upstream end of a tracked link is the intent side:

| Relation | Upstream | Downstream |
|---|---|---|
| `implements` | the requirement | the code |
| `tests` | the requirement | the test |
| `refines` | the refined requirement or principle | the refining requirement |
| `relies-on` | the foreign requirement | the relying requirement |
| `explains`, between a doc section and code | the doc section | the code |
| `explains`, between a doc section and a requirement | the requirement | the doc section |

### Default rules {#REQ-RUL-003}

| Relation | Watches | Level |
|---|---|---|
| `implements` | upstream | `suspect` |
| `implements` | downstream | `warn` |
| `tests` | both | `suspect` |
| `refines` | upstream | `suspect` |
| `explains` | upstream | `suspect` |
| `relies-on` | upstream | `suspect` |

### One hop {#REQ-RUL-004}

A link becomes suspect only when an end it watches changes. A suspect link does not make other links suspect.

### Every result can be explained {#REQ-RUL-005}

`cairn explain` names, for a suspect or warned link, the rule that fired and the end that changed.

## Link-set events

### Changes to links are events {#REQ-LST-001}

Cairn compares the tracked links in the repository with those in `cairn.lock` and reports each difference as an event
pending review: **added**, **removed** or **relation changed**.

### Moved links {#REQ-LST-002}

A removed link and an added link with the same upstream node and relation, in the same change, are reported as one
**moved** event.

### A withdrawal is reviewed once {#REQ-LST-003}

When a requirement is withdrawn ([[REQ-FMT-013]]) and `cairn.lock` does not yet record its withdrawal, cairn reports
one **withdrawn** item for it, with its reason and the links to it that had been reviewed. It is reviewed directly,
without a clearance. Accepting it records the withdrawal in `cairn.lock`, with the reviewer, and forgets those links.

### Withdrawn requirements are not reviewed {#REQ-LST-004}

Links to or from a withdrawn requirement are not tracked for review: they are never reported as added, suspect,
warned or removed, and once its withdrawal is accepted the requirement has no review items at all.

## Clearance and review

### Clearing {#REQ-CLR-001}

A suspect link, or a link-set event other than an added link, is cleared with a kind (`updated`, `no-impact` or
`deferred`, or, for a removed, moved or relation changed link only, `intended`), a reason, the node whose change caused
it, and the git identity of the person responsible for the clearance.

### Who did the clearing {#REQ-CLR-008}
refines: [[REQ-CLR-001]]

When the clearing is done by someone other than the person whose git identity is recorded, such as a coding agent
working in their checkout, the clearance also records that actor's name, and cairn shows both: "cleared by Claude Code
for Erik Lampe". The actor is given with `cairn clear --by`, or by the `CAIRN_ACTOR` environment variable.

### Clearing a whole cause {#REQ-CLR-009}
refines: [[REQ-CLR-001]]

`cairn clear --cause <id>` clears, with one kind and reason, every link under that cause that needs a clearance or
whose clearance is stale. Links under the cause that are ready for review, deferred, or need no clearance are left as
they are.

### Reasons are not empty {#REQ-CLR-002}

Cairn rejects a clearance whose reason is empty or a single word.

### Deferred links stay suspect {#REQ-CLR-003}

A link cleared as `deferred` is still reported as suspect, with its clearance shown.

### Review {#REQ-CLR-004}

A cleared link is reviewed by a person, recorded with their git identity, a verdict (`accept` or `reject`) and a
note. The note is optional when accepting; a rejection without a note is refused. An added link and a link with only
warnings are reviewed directly, without a clearance: there is no change to explain, only a link to check. Accepting
records the current fingerprints and snapshots. Rejecting returns the link to suspect with the note.

### Accepting a whole cause {#REQ-CLR-010}
refines: [[REQ-CLR-004]]

`cairn accept --cause <id>` accepts every link under that cause that is ready for review. Links under the cause that
need a clearance, are stale or are deferred are left as they are.

### The reviewer sees what changed {#REQ-CLR-005}

For a cleared link, cairn shows the difference between the snapshot of the changed end at its last review and its
current text.

### A clearance of an older version is stale {#REQ-CLR-007}

A clearance records the fingerprint of its cause when it was made. If the cause's fingerprint has changed since, the
clearance is stale: the link is reported as suspect again, with the stale clearance shown, and cannot be reviewed until
it is cleared again.

### Clearances are grouped by cause {#REQ-CLR-006}

Cairn presents pending clearances grouped by the node whose change caused them, showing that node's difference once.
