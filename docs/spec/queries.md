# Queries

## Shape of the query layer

### One command registry {#REQ-QRY-001}

Each query command is defined once, as a typed function with a docstring. The CLI commands, the MCP tools and the
language server's custom requests are generated from those definitions, and the docstrings are their descriptions.

### MCP tools {#REQ-QRY-002}

The MCP server offers `cairn_brief`, `cairn_links`, `cairn_find`, `cairn_impact`, `cairn_status` and `cairn_clear`.
`cairn_clear` is the only one that writes, and every other tool is marked read-only.

### Detail levels {#REQ-QRY-003}

Every query takes a detail level, `concise`, `normal` or `full`, and keeps its output within a size set for that level.

### Output can be followed {#REQ-QRY-004}

Every node in query output is named by its ID, which can be passed to another query unchanged. When output is shortened
to fit its detail level, it says what was left out and gives the command that returns it.

### Errors suggest a fix {#REQ-QRY-005}

A query given an unknown ID suggests the closest existing IDs. A query given a location that is not in any anchor
returns the nearest enclosing ones.

### Empty results say why {#REQ-QRY-006}

When a query finds no links for code, it says so, reports how much of the file or folder is linked at all, and names doc
pages that mention the code without linking it.

### Results are current {#REQ-QRY-007}

Before answering, cairn re-reads every file that has changed since it was last indexed. If it cannot, it says the
result may be stale.

## Commands

### brief {#REQ-QRY-008}

`brief` takes an ID or a `file:line` range and returns what governs it: the requirements it is linked to, with their
statements, the requirements those refine, the doc sections that explain them, the tests linked to them with their last
known result, and any open suspects or warnings.

### links {#REQ-QRY-009}

`links` takes an ID and returns its neighbouring nodes, with the relation and status of each link, optionally filtered
by relation and direction and followed to a given depth.

### find {#REQ-QRY-010}

`find` searches requirement statements, headings and code node names, and returns matching IDs with a short excerpt.

### impact uses the rules {#REQ-QRY-011}

`impact` takes an ID and returns the links that would become suspect or warned if that node changed, by applying the
rules table.

### status {#REQ-QRY-012}

`status` returns suspect and warned links, link-set events, and clearances pending review. At the `full` detail level it
includes, for each, the rule that fired and the difference that caused it.

### guide {#REQ-QRY-013}

`cairn guide` prints instructions for coding agents on using cairn, generated from the command registry.

### show {#REQ-QRY-022}

`show` takes an ID and describes that one node: its kind, its file and line, its title, its fields and its text. It
lists each tracked link of the node, worded from the node's own side (code `implements` a requirement, and the
requirement is `implemented by` the code), with every place the link is written, and it lists each place that refers
to the node. Given an ID that does not exist, it says so on standard error, suggests the closest existing IDs and
exits with code 1.

Note: The last sentence is what [[REQ-QRY-005]] asks of every query. Until slice 3 builds that, `show` is the only
command that does it.

### Linked tests are shown with their claims {#REQ-QRY-016}

Wherever cairn shows a requirement with the tests linked to it (`cairn show`, `brief`, the docs site and the editor), it
shows each test's claim beside the test's ID. It does the same wherever it shows a design section with the tests that
check it ([[REQ-LNK-014]]). Where a test's claim is written is decided by its language adapter, as [[REQ-LNK-009]]
decides what is a test. A linked test with no claim is shown as having none.

### A Python test's claim is its docstring's first paragraph {#REQ-QRY-018}
refines: [[REQ-QRY-016]]

For Python, a test's claim is the first paragraph of its docstring: the text before the first blank line, with its
line breaks joined by spaces. A test with no docstring has no claim.

### Test gaps {#REQ-QRY-017}

`status` lists every requirement that is not covered, except requirements of foreign sources. A requirement is
covered when a test in the repository links to it, when it has a `tested-by:` field ([[REQ-FMT-010]]), or when it is
refined by requirements that are all covered. Covered means there is something to review, not that the testing is
enough; that stays the reviewer's call. Wherever cairn shows a requirement, it shows its `tested-by:`
declaration if it has one.

### Agents are shown principles {#REQ-QRY-019}

`cairn guide` lists every principle with its text. `brief` includes the principles that the requirements it returns
refine, directly or through the requirements they refine.

### diff lists changed nodes {#REQ-QRY-020}

`cairn diff <revision>` lists the requirements, pages, doc sections and tests that were added, removed or changed
between a git revision and the working tree, with the lines of text that changed. A test's text is its docstring. Other
code is not compared.

### diff lists changes to the links {#REQ-QRY-021}

`cairn diff <revision>` lists the tracked links that were added or removed between a git revision and the working
tree. A link is compared by its two ends and its relation, so writing it in another place is not a change.

## Around the queries

### Query log {#REQ-QRY-014}

When enabled in `cairn.toml`, cairn records each query, its arguments and detail level, the size of its output, and the
time, in `.cairn/log/`. It is off by default.

### Agent hooks {#REQ-QRY-015}

Cairn provides hook adapters for coding agents that support them. Before an edit, the hook gives the agent the `brief`
for the lines being edited, at the `concise` level, at most once per anchor per session. Before the agent ends its
turn, the hook reports new suspects and link-set events.
