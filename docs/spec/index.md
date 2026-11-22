# Spec

What cairn must do, as a list of requirements. Each requirement is a heading with an ID and a statement. The reasons are
not here; they are in the design docs that `explains:` link to the requirements. How to write a good requirement is in
[[guide/requirements]].

Requirements are grouped by area:

| Page | Area | IDs |
|---|---|---|
| [[spec/use]] | Cairn tracking itself, and its vocabulary; what cairn is for is in [[approach#principles]] | `REQ-USE` |
| [[spec/sources]] | Where requirements come from | `REQ-SRC` |
| [[spec/format]] | How requirements and doc sections are written | `REQ-FMT` |
| [[spec/links]] | Link syntax, node IDs, relations, checking | `REQ-LNK` |
| [[spec/anchors]] | Where links attach in code | `REQ-ANC` |
| [[spec/tracking]] | Fingerprints, the lock file, rules, link-set events, clearance | `REQ-FP`, `REQ-LCK`, `REQ-RUL`, `REQ-LST`, `REQ-CLR` |
| [[spec/queries]] | The query layer for agents and people | `REQ-QRY` |
| [[spec/evals]] | Measuring the query layer | `REQ-EVL` |
| [[spec/editor]] | The language server, the editor client and the docs site | `REQ-EDT` |

Which slice builds which requirements is in [[plan]].

Changing a requirement is an intent change: it is flagged to the owner first and recorded on the branch's change page.
Requirement IDs are never reused; a requirement that is withdrawn keeps its heading with the statement "Withdrawn." and
a note saying why.
