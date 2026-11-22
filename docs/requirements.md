# Writing requirements

How to write a requirement that is easy to review, test and change. The format (a heading with an ID, field lines, a
statement, notes) is in [[spec/format]]; this page is about what goes in it.

## Where a requirement sits {#layers}

A requirement is one layer of intent ([[approach#tests]]):

- A **principle** is intent no test can show: what the software is for, what it must never be
  ([[approach#principles]]).
- A **requirement** is one behavior someone can observe, pinned down by a handful of test claims.
- A **claim** is one case of that behavior, stated by one test ([[testing#claims]]).

Most of the rules below come down to keeping a requirement between the other two: narrow enough to test, broad enough
that it is worth reviewing on its own.

## One behavior you could review on its own {#one-behavior}

The test: could a reviewer reasonably accept one part of it and push back on another? If so, it is two requirements.
"Hover shows a link's target" and "diagnostics follow unsaved edits" are reviewed separately in practice, so they are
written separately, even though the same server does both.

## What someone observes, not how it is built {#observable}

State what a user, a caller or the repository sees: "Find references lists every place that links to a node." How the
code achieves it ("the server keeps the graph in memory and rebuilds it on change") belongs in the part's design page
([[architecture#parts]]), which explains the requirement.

## A handful of claims {#size}

As a rough guide, a requirement that one to six test claims pin down is about the right size. Many more, or tests in
several files, usually means it holds several behaviors. A requirement that only restates one test's claim is too small:
make it a claim under a broader requirement.

## Built in one slice {#one-slice}

If the plan has to say "part of this requirement now, the rest later", split it, so each part can be built, tested and
reviewed when it is done.

## Structure goes in refinement {#refinement}

When a behavior is broad, keep it as a short umbrella requirement and refine it into narrow ones with `refines:`
([[REQ-LNK-005]]). A parent counts as covered when every requirement refining it is covered ([[REQ-QRY-017]]), so the
umbrella does not need tests of its own. A long statement with a list in it is usually an umbrella and its refinements
written as one.

## Signs a requirement is too big {#smells}

- "And" joining two behaviors, in the title or the statement.
- A bulleted list or a table in the statement.
- "For example", "such as" or "etc." doing the work of saying what is required.
- Several design sections each explaining part of it.
- Many tests, or tests spread over several files.
- The plan building it in more than one slice.

None of these is wrong on its own; each is a reason to look again.

## A worked example {#example}

[[REQ-EDT-001]] says, in one sentence, that the language server makes links clickable, shows targets on hover, reports
broken and suspect links, shows the requirements and tests above each anchor, goes to a link's target, lists everything
that links to a node, and offers clearing as a code action. It has the most tests of any requirement, and the plan
builds it across two slices. Split, it would read:

- **Language server** (umbrella): cairn's link features are available in any editor with an LSP client.
  - Go to a link's target.
  - Hover shows a link's target.
  - Find references lists what links to a node.
  - Broken links are diagnostics.
  - Suspect links are diagnostics (slice 4).
  - The requirements and tests above each anchor are shown (slice 4).
  - A suspect link can be cleared from the editor (slice 4).

Each refinement then has two to four claims, the design page has one section per refinement, and each slice builds
whole requirements. The split is not made yet; splitting a requirement is an intent change for the owner to accept.

## Wording {#wording}

- Use the project's vocabulary ([[REQ-USE-005]]): *review*, *link graph*, `tests`.
- Write "Cairn reports...", "A link is...": plain present tense, not "shall".
- Put reasons in the design page or a note, not in the statement: the statement is what must be true.
- Prefer a short title that names the behavior ("Link completion") over one that names the part ("Language server").
