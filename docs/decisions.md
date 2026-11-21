# Decisions

Every decision that shaped cairn, with the reason, in the order made. An entry is never deleted when a later decision
overturns it: the reversal is added to the entry, with its reason. The spec ([[spec/index]]) states what cairn does;
this page says why it is that way.

Decisions 1 to 22 were made in the design conversation that started the project (November 2026), before any code.

## 1. The problem cairn solves {#problem}
explains: [[REQ-USE-001]]

Reading code is the expensive part of changing it. A reader who arrives cold, whether a new colleague, a reviewer or a
coding agent with no memory of earlier sessions, has to rebuild the author's intent. Docs that are written once fall
out of step with the code and are then believed. Cairn keeps requirements, docs, code and tests linked, checks the
links, tells people and agents when a link may no longer hold, and lets agents follow the links instead of grepping and
reading unrelated files.

The approach builds on established documentation conventions (one design doc per part, `[[links]]` checked by a tool,
a change page per branch). Cairn adds a requirements layer above them, suspect links, and a query layer for agents.

## 2. Requirements are the top layer {#requirements-layer}

Requirements sit above architecture and design docs. They state what must be true; design docs say why the parts are
shaped as they are. Explanation does not live in the requirements: a requirement is a statement, and the reasons are in
docs linked to it. See [[#requirement-format]].

## 3. Intended use: a development aid, not a quality record {#intended-use}
explains: [[REQ-USE-002]], [[REQ-USE-005]]

Cairn is meant to be usable in regulated settings, such as medical device software. Its outputs are records of
developer review and are not quality records, and it does not replace code review, design verification or any other
quality process. It is meant to be lightly validated on that basis. The statement is the first requirement
([[REQ-USE-002]]) so that changing it is an intent change, made on purpose and flagged.

Vocabulary follows from this: where it is reasonable, cairn avoids regulated terms. It says *review* rather than
*approval*, *link graph* rather than *traceability*, and the relation is `tests` rather than `verifies`. *Requirement*
stays, because renaming it would confuse more than it helps. See [[REQ-USE-005]].

## 4. Name: cairn {#name}

A cairn is a pile of stones left on a trail by those who passed, marking the way for whoever comes next: docs written by
those who knew, for the reader who arrives cold. Short to type, which matters because agents type it constantly.

`trace` was the working name and was rejected: it is a Python standard library module (shadowing bugs), it sits next to
*traceability*, "traces" commonly names hop-by-hop execution walkthroughs in docs, and it cannot be searched for.

## 5. Python core with uv; three thin frontends {#python-core}
explains: [[REQ-QRY-001]], [[REQ-EDT-001]], [[REQ-EDT-002]]

The core is a Python library: config, sources, parsers, link graph, fingerprints, lock file, rules, queries. Three
frontends wrap it: a CLI (people, scripts, later CI), an MCP server (agents) and a language server (editors, using
pygls). The VS Code extension is a thin TypeScript client of the language server, plus a review panel webview.

**Reversal.** TypeScript was first proposed for the core, so the extension, CLI and MCP server could share one
implementation in-process. Python replaced it because the language server gives the same sharing across a process
boundary, works in other editors too, and the owner reviews Python well and TypeScript poorly: a project about lowering
review effort should not have its core reviewed in a language the reviewer is still learning. Requiring Python on
developer machines is an acceptable cost for a developer tool.

The project uses uv for environments, dependencies and running tools.

## 6. Tree-sitter for code; LSP stays out of the core {#tree-sitter}
explains: [[REQ-USE-003]]

Language support uses tree-sitter (via `py-tree-sitter` and prebuilt grammars), with one adapter per language that
finds comments and docstrings, finds symbols and their qualified names, and produces a normalized body for
fingerprints. A language server per language would be slow and fragile for a CLI an agent calls dozens of times a
session. The first adapter is Python; tree-sitter is used from the start so that the second language does not mean a
rewrite.

## 7. Sources, and refinement as a relation {#sources}
explains: [[REQ-SRC-001]], [[REQ-SRC-002]], [[REQ-SRC-005]]

Requirements come from **sources** declared in `cairn.toml`. A source has a **mode**: `read-only` (requirements that
came from outside, such as a QMS, and are never edited in the repo) or `editable`. A **refinement** is any requirement
that carries a `refines` link to another requirement; it is a relation, not a kind of source.

**Reversal.** At first, refinements and editable sources were the same thing. That fails for repos with no read-only
requirements, such as cairn itself, whose requirements are editable but refine nothing. The two axes were separated.

A source can require that its requirements refine requirements of another source (for a regulated project: every `dev`
requirement refines an `srs` requirement). This is optional configuration, not part of the model.

## 8. Read-only requirements arrive as Markdown; import is out of scope {#import}
explains: [[REQ-SRC-003]]

How requirements get from a QMS or another requirements tool into the repo is out of scope. Cairn assumes an importer
writes Markdown in cairn's requirement format, with a `revision` field, and reads only that. A new revision is the
natural trigger for suspects downstream.

## 9. Requirement format {#requirement-format}
explains: [[REQ-FMT-001]], [[REQ-FMT-003]], [[REQ-FMT-004]]

A requirement is a Markdown heading with an explicit ID (`{#REQ-SUS-001}`, Python-Markdown `attr_list`), optional
`key: value` field lines directly under it, then the statement. A `Note:` paragraph and anything after it up to the next
heading is a note: shown, not part of the statement. Headings without IDs group requirements. Doc sections use the same
heading and field syntax; whether a heading is a requirement depends on whether its file is in a source and its ID
matches the source's pattern.

Requirements are headings rather than list entries because each gets an anchor and a table-of-contents entry for free,
statements sometimes need sub-lists or tables, and one parsing rule covers requirements and doc sections. The raw
Markdown is heavier than a list; the MkDocs plugin renders requirements compactly. If writing requirements as headings
feels heavy in use, a list form can be added later.

**Reversal.** Requirements first had an inline `Rationale:` paragraph, unhashed. It was dropped: explanation inline in
the requirements cuts against "each fact lives in one place". Reasons live in doc sections linked with `explains`. A
short `Note:` stays for annotations that are not explanations ("wording from SRS rev C").

**Reversal: "requirement", not "item".** Until slice 1 these were called *items*, and the spec area was `REQ-ITM`. The
owner found "item" unintuitive, so they are called requirements everywhere: in the spec, the docs, the code and cairn's
output. The area is now `REQ-FMT`, after its page, [[spec/format]]. A refinement is still a requirement, one with a
`refines` link.

## 10. Node IDs {#node-ids}
explains: [[REQ-LNK-002]], [[REQ-LNK-003]]

Requirements: their declared ID. Doc sections: page path and anchor (`design/suspects#propagation`), using an explicit
`{#id}` when there is one. Code and tests: file path and qualified name (`src/cairn/graph.py::Graph.suspects`). Dotted
module paths were rejected because they mean different things in each language; path plus qualified name works
everywhere. The cost is that moving a file breaks its links, which is the point: a loud break instead of a quiet one.

## 11. Link syntax and relations {#links}
explains: [[REQ-LNK-001]], [[REQ-LNK-007]]

A link is `[[target]]`, the same in Markdown, docstrings and comments in every language. The kind of target is clear
from its shape: a requirement ID matches a source's pattern, a code node contains `::`, anything else is a doc page or
section. Compatibility with any earlier link syntax is not a goal.

Tracked links carry one of four relations: `implements`, `tests`, `refines`, `explains`. The relation is inferred from
where the link sits (a link attached to a non-test symbol implements; attached to a test, tests; on a `refines:` line,
refines; on an `explains:` line or a `Design:` line, explains). An explicit `{relation}` after the link overrides
inference and should be rare.

## 12. Two tiers: tracked links and references {#tiers}
explains: [[REQ-LNK-005]], [[REQ-LNK-006]]

Only tracked links are fingerprinted and can become suspect. Any other `[[link]]` is a reference: checked for existence
only. Tracking every passing mention in prose would bury real suspects in noise within a week. A third, weaker tier
("worth a look") may be wanted later; the `warn` rule level ([[#rules]]) covers part of it.

## 13. Anchors are nested {#anchors}
explains: [[REQ-ANC-001]], [[REQ-ANC-004]]

A link in code attaches to an anchor at one of three levels: the module (module docstring or header comment), a symbol
(class, function or method: its docstring or the comment block directly above it), or a region (a span marked with
`§` comments). A line is governed by every anchor that encloses it, innermost
first. A link on a class therefore means the whole class sits under that intent.

Granularity is mainly about navigation (which intents govern the line being edited), not fingerprints, because
suspicion flows downward ([[#rules]]). The guidance is to link where a rule is decided, not everywhere its effects flow.

Judgement calls for hard cases, not yet worked out in detail:

- **Overloads** (C++, Java, C#): the qualified name is followed by the parameter types in parentheses when it would
  otherwise be ambiguous.
- **Declaration and definition** (C, C++): the link goes on the definition; a link on the declaration in a header is
  accepted as the same anchor.
- **Anonymous code** (lambdas, callbacks, closures): use a region.
- **Intent in data files**: YAML, TOML and SQL have comments, so regions work. JSON has none and is not supported in the
  first version.
- **Generated code** is never anchored; link the generator or its input.

## 14. Fingerprints: content only {#fingerprints}
explains: [[REQ-FP-001]], [[REQ-FP-003]], [[REQ-FP-004]]

A requirement's fingerprint covers its statement (not its title, fields or notes). A doc section's covers its body. A
code node's covers its tree-sitter syntax tree with comments removed and whitespace normalized; docstrings are included,
because they are the contract. Formatting changes never change a fingerprint, so they never raise suspects.

## 15. Changes to links are diffed, not fingerprinted {#link-set}
explains: [[REQ-LST-001]]

Removing or changing a tracked link is a meaningful change and must be flagged. Putting links into fingerprints was
considered and rejected: a symbol's fingerprint is what other links watch, so adding a third link to a test would make
its first two suspect. Instead the links found in the repo are compared with the links recorded in the lock file, and
each difference is a named event pending review: **added**, **removed**, **relation changed**, **moved** (a removal and
an addition with the same target and relation on a new anchor). Removal of a `tests` link matters most: it is evidence
disappearing.

Links in comments are parsed; comments are excluded from fingerprints, so writing a link never changes the fingerprint
of the code it sits in.

## 16. Suspicion rules are data; suspicion flows downward {#rules}
explains: [[REQ-RUL-001]], [[REQ-RUL-002]], [[REQ-RUL-003]], [[REQ-RUL-004]]

When a watched end of a tracked link changes, a **rule** decides what happens: `suspect`, `warn` or nothing. The rules
are a short table shipped with cairn and overridable in `cairn.toml`, because this policy is the part most likely to
change as the process develops and the most important to get right; a table of a dozen lines is easy to review and to
change. `cairn explain` names the rule that fired.

The defaults: a change upstream (the intent side) makes the link suspect; a change downstream (code) raises at most a
warning; `tests` links are watched at both ends, because an agent quietly weakening a test is a common failure.
Propagation stops after one hop.

**Reversal.** Suspicion was first proposed from both ends of every link. That would make every edit to a linked
function demand a clearance, and people would learn to clear without reading.

*Made while writing the spec (slice 0):* rules are written in terms of **upstream** and **downstream** rather than the
link's written source and target, because the same relation can be written from either end (`Design:` in code,
`explains:` in a doc). Which end is upstream is fixed by the kinds of node it joins; see [[REQ-RUL-002]].

## 17. Clearance and review {#clearance}
explains: [[REQ-CLR-001]], [[REQ-CLR-005]]

A suspect link, or a link-set event, is resolved by a **clearance**: a kind (`updated`, `no-impact` or `deferred`), a
reason that names something specific, the cause (the node whose change triggered it) and who made it. A person then
**reviews** it: accept, which records the new fingerprints, or reject, which returns the link to suspect with a note.

- The reviewer must see what changed, and a hash cannot show that. Recording the commit of the last review was rejected
  because squash merges (the default on some code hosts) delete those commits. A **snapshot store**
  (`.cairn/snapshots/<fp>`) keeps the normalized text of each reviewed version instead.
- Clearances are grouped by cause, so one requirement change that touches eight links shows its diff once.
- The tool rejects empty or one-word reasons and does not pretend to judge substance.
- Anyone can clear, and the clearing identity is recorded. Review is recorded with the reviewer's git identity: honest,
  not tamper-proof. That is enough for a development aid alongside real code review. The review record is plain data in
  the repo, so the editor panel is the first place to review and a code-host bot could be a later one.
- The lock file holds current state only; history is in git, and the narrative is on the change page.

The detailed design is deferred to the suspects slice.

## 18. The agent query layer {#queries}
explains: [[REQ-QRY-003]], [[REQ-QRY-006]], [[REQ-QRY-015]]

Following current practice for agent tools: a few task-shaped tools rather than one per operation; output in readable
IDs the agent can pass straight back; a `detail` level (`concise`, `normal`, `full`) rather than token budgets, which
models choose poorly; truncation that says how to get the rest; errors that suggest the right ID; results that are
always current; tool descriptions treated as prompts and tested.

Two points specific to cairn:

- **Empty results say why.** If code has no links, an agent will read "nothing returned" as "nothing governs this code".
  Cairn distinguishes "not linked" from "no intent" and points at likely unlinked docs.
- **Pushed context is short.** The pre-edit hook injects context the agent did not ask for, and irrelevant context makes
  agents worse. Pushed context uses the concise level and the innermost anchors only; pulled context can be complete.

MCP exposes six tools (`cairn_brief`, `cairn_links`, `cairn_find`, `cairn_impact`, `cairn_status`, `cairn_clear`). The
CLI keeps finer-grained commands for people and scripts. All are generated from one command registry, whose docstrings
are the tool descriptions and the text of `cairn guide`. Hooks are per-agent adapters on top; MCP, CLI and `cairn guide`
are the portable floor.

**Reversal.** Eleven overlapping commands were first proposed for agents; overlap makes a model hesitate over which tool
to use, so the MCP set was consolidated.

## 19. Measure the query layer {#evals}
explains: [[REQ-EVL-001]], [[REQ-EVL-002]]

Whether `brief` beats grep and file reading is a hypothesis. An eval harness runs realistic tasks with and without cairn
tools and records task success, tool calls, tokens and errors, against a grep-only baseline. It is re-run on each new
model, which is how cairn stays useful as models change. An opt-in query log records what agents call and what they did
next.

Corpora: cairn's own repo (small, so it underestimates the benefit) and three public open-source Python projects,
pinned to commits in `evals/corpora.toml`:

- **attrs**: small and mature, with narrative design docs.
- **packaging**: spec-driven. The PEPs it implements become a read-only source, so the read-only and `refines` paths
  get exercised on real requirements.
- **pydantic**: large, with more docs than an agent can afford to read, which is where the query layer should pay off.

All three already cross-reference code from their docs (Sphinx roles, mkdocstrings autorefs), so converting them to
cairn links is mechanical rather than invented. They are Python because the Python adapter comes first. The harness
copies a corpus to a temporary folder, converts it there, and never modifies the original.

**Reversal.** A private project was first chosen as the larger corpus. Public projects replaced it: anyone can
reproduce a run, and nothing private enters this repository.

**Reversal: evals are deferred, not dropped.** On a closer look, converting the corpora's cross-references only produces
references from docs to code: no requirements, no `implements` or `tests` links, nothing that can become suspect. A fair
eval needs three things that are real work:

- a **linking pass** on a corpus (requirements and links added by an agent and a person), measured as part of the
  result, because that is what adopting cairn on an existing codebase costs;
- **tasks with an answer nobody on the project wrote**, replayed from the corpus's real history (check out the commit
  before a merged fix, give the agent the issue, judge by the fix's own tests), with links made before the tasks are
  chosen so they cannot point at the answers;
- **three arms**: the original repo with search only, the linked repo with search only, and the linked repo with
  cairn's tools. The first comparison measures the links, the second measures the query layer.

The documentation system is worth having even if the query layer turns out to save agents nothing, so the eval waits
until cairn's own repository is large enough to be a useful first corpus. The first public corpus will be packaging's
version module against PEP 440; attrs and pydantic stay as later candidates. The query log ([[REQ-QRY-014]]) stays in
the query slice, so evidence from real use accumulates in the meantime.

**Reversal: no external corpora for now.** The candidate list (`evals/corpora.toml`) was removed by the owner. A
project that does not use cairn has to be linked by us before it can be evaluated, and links we add to someone else's
code measure our linking more than cairn. The eval will run on cairn's own repository once development is far enough
along to give it some size. That is not ideal (the repository is small, and its links were written by the people
building the tool), but it is the only corpus with real links. External corpora wait until cairn is adopted in a
project that links its own code.

## 20. CI is out of scope for now {#ci}

Nothing in the design depends on CI. Review state is plain data so a CI step or a code-host bot can be added later
without redesign.

## 21. The build is sliced, and cairn tracks itself early {#slices}
explains: [[REQ-USE-004]]

Each slice ends in something usable. Cairn tracks its own spec from slice 1. Queries and evals (slice 2) come before
suspects (slice 3) because suspect links are proven ground (Doorstop has done fingerprinted links for years) and the
value of the query layer is the riskiest assumption. See [[plan]].

**Reversal.** Suspects now come second and queries third. The query-first order existed to test the riskiest
assumption early, and with the eval deferred ([[#evals]]) nothing in the query slice tests it. Suspect tracking is the
core of the documentation system, which is worth having whether or not the query layer saves agents tokens. The command
registry ([[REQ-QRY-001]]) moves into the suspects slice, because `status`, `explain`, `clear` and `impact` are its
first commands; the query slice adds the MCP server on top, which then exposes those commands too.

## 22. Deferred {#deferred}

- How tests are linked in frameworks other than pytest (markers, annotations, comments).
- Whether the change page becomes part of cairn or stays a convention it supports. Slices keep one by hand.
- The details of a weaker "worth a look" tier beyond the `warn` rule level.
- The hard cases in [[#anchors]] beyond the judgement calls listed there.
- Import from a QMS or another requirements tool, and CI.

## 23. Legible code comes second only to the spec {#legibility}

Code that is easy to read is the second priority, after fulfilling the spec and ahead of brevity, cleverness,
generality and unmeasured performance. Cairn exists to lower the cost of reading and reviewing code, much of it written
by agents; its own code has to meet the bar it sets for others. The rules that follow from this are in [[style]].
Decided by the owner before any code was written, so it shapes slice 1 from the first line.

## 24. Review is organized by intent {#approach}

Cairn exists to make up for the context a person loses when a coding agent writes the code instead of them: what the
code is for, why it is shaped as it is, which cases were thought through, and whether it still matches what they meant.
Each of these gets something written in its place (requirements, decisions, test claims, links, suspects, change
pages). That written intent organizes the review: the person steering the work starts from what intent changed, checks
that the claims capture it, and reads the code against it through the links. This extends [[#problem]], which names the
cold reader in general; the person who delegated the writing is the reader cairn is built around. The whole stance is
in [[approach]].

Rejected: reviewing intent *instead of* code. The reviewer still has to be able to explain the code, find cases nobody
covered, catch a second mechanism built beside an existing one, and disagree with how something was built when it meets
every requirement. Engineering judgment is not all written down as requirements.

Decided by the owner during slice 1, while looking for a way to see the testing strategy as a whole: the tool supports
the approach, and the approach is the point.

## 25. Tests are the most detailed layer of intent {#tests-as-intent}
explains: [[REQ-QRY-016]], [[REQ-QRY-018]]

A test's claim (in Python, the first paragraph of its docstring) states one detail of required behavior. The claims
under a requirement are that requirement at its highest level of detail, so they are reviewed as intent: one claim per
test, written so it makes sense without the test body, and changing a claim is an intent change. Claims do not become
requirements: they get no IDs, and refinement stays a relation between requirements ([[#sources]]).

Rejected: treating tests only as checks of the code. Reviewers then have to read test code to learn what behavior is
required, which is the barrier this decision removes. Also rejected for now: giving claims IDs of their own, which would
duplicate each test's name and make every claim a link to maintain.

End-to-end and unit tests differ in level of detail, not in kind. See [[approach#tests]] and, for cairn's own tests,
[[testing]].

A test that links no requirement either points at a missing requirement or pins down behavior nobody decided on. Some
tests of that second kind are wanted, such as a unit test of a helper no requirement mentions, so they are allowed, but
only on purpose: such a test is marked **internal**, with a reason, and a test that is neither linked nor marked is an
error ([[REQ-LNK-014]]). Turning a test that linked a requirement into an internal one removes a claim from under that
requirement, so it is an intent change.

## 26. Cairn offers mechanisms, not a structure {#mechanisms}
explains: [[REQ-SRC-006]], [[REQ-LNK-012]], [[REQ-EDT-006]]

Cairn assumes nothing about how a project organizes its requirements, splits its repositories or tests its system. A
system repository with the system requirements and the full end-to-end setup is one good way to work, and nothing in
cairn requires it. What cairn provides are mechanisms that work with any of these:

- **Each repository's link graph is complete on its own.** Its links resolve within it, and its lock file and reviews
  are its own.
- **Other repositories' requirements arrive pinned.** A repository that needs to know how another component behaves,
  such as two services agreeing on the format at their boundary, copies the relevant requirements into a **foreign**
  source at a recorded revision. Foreign requirements are reference only: nothing here implements or tests them. A
  requirement of this repository says it depends on one with `relies-on`: it holds only if the other component
  behaves as the foreign requirement says. Updating the pin is how a change crosses repositories: the requirements that
  rely on what changed become suspect here, and someone reviews them.
- **A workspace is for navigation.** When several cairn repositories are open together, links go across them, but each
  is still checked against its own config, lock file and reviews.

Rejected: live links into another repository (`[[other-repo:REQ-X]]`), which make checking depend on another
repository's current state; and one link graph over a whole workspace with suspicion crossing repositories, which ties
every repository's review to every other's and leaves unclear whose lock file records a review.

**This is the least tried part of the design.** It was worked out in conversation, without a multi-repository project
to test it on, and aims to be light and to constrain nothing. Expect it to change once it is used in earnest.

## 27. Every requirement says how it is tested {#declared-limits}
explains: [[REQ-FMT-010]], [[REQ-FP-005]], [[REQ-QRY-017]]

A repository is not a complete, self-testing artifact. Some requirements can only be tested once the whole system is put
together, some are checked by hand, and some are not tested at all. Cairn makes these limits explicit instead of leaving
them to be discovered. A requirement is either tested by tests in this repository that link to it, or it carries a
`tested-by:` field that says how it is tested otherwise: elsewhere (a link or a URL), by hand (a link to the procedure),
or not at all (and why). A requirement whose refinements are all tested or declared counts as well, because some
requirements can only be tested through their refinements, such as "every language adapter does X" with one tested
refinement per language. A requirement that is none of these is a **gap**, and `status` reports it. Cairn cannot tell
whether anything is tested enough; that is left to review.

A declaration is honest about a limit; a gap is a limit nobody acknowledged. Because a declaration can also be used to
silence a gap, adding or changing one is a change to the requirement, so an intent change, and the declaration is part
of the requirement's fingerprint: changing it makes the requirement's links suspect.

Cairn does not judge where or how the testing happens. A URL to another repository's suite, a manual protocol in a QMS
and "not tested: needs hardware we do not have" are all valid declarations. Part of the same least-tried design as
[[#mechanisms]].

## 28. Principles: intent no test can show {#principles}
explains: [[REQ-FMT-011]], [[REQ-LNK-013]], [[REQ-LCK-004]], [[REQ-QRY-019]]

Some intent cannot be tested: what cairn is for ([[REQ-USE-001]]), that its outputs are not quality records
([[REQ-USE-002]]). Kept as requirements, they could never be implemented or tested, and under [[REQ-QRY-017]] they
would be gaps forever. But they are among the most important things the owner holds, and changing them must be
deliberate. So they become **principles**: doc sections marked `kind: principle`, kept in design docs beside the
explanation that gives them meaning.

A principle is never tested and never a gap. Changing one is an intent change, cairn reports it until it is reviewed,
and agents are shown principles before they work. A principle does not have to be linked to anything; some are broad
ideas about how the software should work. A requirement that exists to serve a principle says so with `refines`, so
that when the principle changes, the requirement is reviewed. This is the same direction as refinement between
requirements: the principle is upstream.

Principles are not decisions. The decisions page stays an informal record of why; a principle is standing intent and
lives in a design doc. Cairn's own principles are in [[approach#principles]].

Rejected: a `kind: goal` for requirements satisfied by refinement. It keeps untestable statements in the spec, where
everything else can be tested, and makes every project sort its requirements that way.
