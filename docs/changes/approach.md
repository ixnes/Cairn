# Approach: review organized by intent

## Summary

Writes down why cairn exists: to make up for the context a person loses when a coding agent writes the code, by writing
that intent down and organizing the review of the code around it. Tests become part of that intent: a test's claim, the
first paragraph of its docstring, is the most detailed layer under a requirement. This branch is docs only. It adds
[[approach]] and [[testing]], two decisions, rules for test claims in [[style]] and `AGENTS.md`, a proposed requirement
for showing claims, and a plan step to rework slice 1's tests. No code or test changes.

It also settles, as principles and proposed requirements, how cairn handles what one repository cannot test, and other
repositories' requirements: limits of testing are declared on the requirement, other components' requirements arrive
as pinned foreign sources that requirements here `relies-on`, and a workspace of several repositories is for
navigation only. None of it constrains how a project organizes repositories, requirements or testing. It is the least
tried part of the design.

## Intent changes

1. **[[approach#review-intent]] (decision 24), new.** The person who delegated the writing is the reader cairn is built
   around, and they review intent, not code. Decided by the owner in conversation.
   **Reversal, after the owner's review of the draft:** not "intent, *not* code". The reviewer still reads the code,
   to explain it, find uncovered cases, catch parallel mechanisms and disagree on engineering grounds. Intent organizes
   the review instead of replacing it. Decision 24 is now "Review is organized by intent", and records the first
   framing as rejected; [[approach#review-intent]], [[testing#review]] and the README were changed to match.
2. **[[approach#tests]] (decision 25), new.** A test's claim is intent: one claim per test, readable without
   the test body, and changing a claim is an intent change. Claims do not get IDs. Decided by the owner in
   conversation.
3. **`AGENTS.md` rule 2 extended:** changing, removing or weakening a test's claim is an intent change, and a failing
   test is never made to pass that way.
4. **[[REQ-QRY-016]], proposed, then accepted by the owner, with its refinement [[REQ-QRY-018]].** Wherever cairn shows
   a requirement with its tests, it shows each test's claim. Written into the spec with a note that it is proposed, so
   the docs that mention it have a link that resolves. See open question 1.
5. **[[approach#beyond]] (decision 26), new.** Cairn offers mechanisms, not a structure: each repository's link
   graph stands on its own, other repositories' requirements arrive as pinned foreign sources, and a workspace is for
   navigation only. Live links and workspace-wide suspicion are rejected. Marked as the least tried part of the design.
   Agreed with the owner in conversation; the relation name `relies-on` is the owner's.
6. **[[approach#limits]] (decision 27), new.** Every requirement is either tested here or says how it is
   tested otherwise (`tested-by:`); one with neither is a gap. Changing a declaration is an intent change. Agreed with
   the owner in conversation.
7. **Proposed, not accepted:** [[REQ-SRC-006]] (foreign sources), [[REQ-LNK-012]] (`relies-on`), [[REQ-FMT-010]]
   (`tested-by:`), [[REQ-FP-005]] (the declaration is fingerprinted, an exception to [[REQ-FP-001]]),
   [[REQ-QRY-017]] (`status` reports gaps) and [[REQ-EDT-006]] (several repositories in one workspace). Each carries a
   note saying which accepted requirements change if it is accepted. See open question 6. **Accepted by the
   owner**, with [[REQ-QRY-017]] changed first (intent change 12).
8. **[[approach#principles]] (decision 28), new.** Intent no test can show becomes a **principle**: a doc section
   marked `kind: principle`, never tested, never a gap, needing no links. A requirement that serves one `refines` it
   and is reviewed when it changes. Changing a principle is an intent change, and `AGENTS.md` rule 2 now says so.
   Principles are not decisions. Agreed with the owner in conversation: the name, the marker and `refines` are the
   owner's choices.
9. **Proposed, then accepted by the owner:** [[REQ-FMT-011]] (principles), [[REQ-LNK-013]] (a requirement can refine a
   principle), [[REQ-LCK-004]] (principles are recorded in the lock file, so a change is reported even when nothing
   links to them) and [[REQ-QRY-019]] (`guide` and `brief` show principles to agents).
10. **Withdrawals, accepted by the owner:** [[REQ-USE-001]], [[REQ-USE-002]] and [[REQ-USE-003]] become the
    principles
    [[approach#what-cairn-is]], [[approach#not-quality-records]] and [[approach#portable]], word for word. Each keeps
    a note until [[REQ-FMT-011]] is accepted, then is withdrawn as [[spec/index]] describes. [[REQ-USE-005]] would
    refine [[approach#not-quality-records]] once [[REQ-LNK-013]] is built. [[REQ-USE-004]] stays: the self-check tests
    it.
11. **Internal tests, proposed, then accepted by the owner:** [[REQ-LNK-014]] (every test links a requirement or is
    marked internal, with a reason; otherwise `cairn check` reports an error) and its Python refinement [[REQ-LNK-015]]
    (an `Internal:` paragraph in the docstring). Decision 25 gains a paragraph saying why; turning a linked test into an
    internal one is an intent change. The owner's idea: tests that no requirement asks for are allowed, but only on
    purpose.
12. **[[REQ-QRY-017]]: tested refinements cover their parent.** A requirement is not a gap when it is refined by
    requirements that are all covered. The owner's reason: some requirements can only be tested through their
    refinements, such as "X exists for every language" with one tested refinement per language, and cairn cannot tell
    whether anything is tested enough, so that is left to review anyway. Decision 27 and [[approach#limits]] say the
    same.

## Decisions

1. **The approach gets its own page** rather than growing decision 1. Decisions record why each choice was made, in
   order; the approach page is the stance a new reader needs first, and links to the decisions behind it. `AGENTS.md`
   and the README list it first.
2. **The claim is the first sentence of the docstring**, not the test's name or a separate field: a sentence can say
   what a name cannot, and it needs no new syntax. The name still says the same thing, shorter.
   **Reversal, after the owner's review:** "first sentence" cannot be parsed reliably (abbreviations, version numbers,
   a sentence that wraps), so it is not something cairn can test. The claim is now the docstring's **first paragraph**,
   the text before the first blank line, which is structural and matches the Python convention of a summary
   paragraph. Where a claim is written is decided by each language adapter, as [[REQ-LNK-009]] decides what is a test,
   because other ecosystems already have a place for it (`it("…")` in JavaScript test frameworks). Changed in
   [[REQ-QRY-016]], [[approach#tests]], [[approach#tests]], [[testing#claims]], [[style#tests]], `AGENTS.md`
   and [[plan#tests-as-claims]].
   **Then, at the owner's request:** the Python rule moved out of [[REQ-QRY-016]] into its own requirement,
   [[REQ-QRY-018]], which `refines` it. [[REQ-QRY-016]] now says only that each language adapter decides where a claim
   is written; the refinement says where for Python. [[testing#claims]] and decision 25 link the refinement.
3. **[[testing]] describes the target**, not the tests as they are; a note on it says slice 1's tests are being
   reworked ([[plan#tests-as-claims]]).
4. **Test layers named as they are today**: end-to-end, graph, reader and the self-check. A behavior is tested at the
   lowest layer that can show it, and at the end-to-end layer when a user would notice it.
5. **Rewording a test's docstring to state what it already enforces is not an intent change.** The claim is new text,
   but the intent was already in the test. A claim that turns out to enforce something nobody decided is flagged.
6. **The shared example repository and case folders are not adopted.** Both were discussed; [[style#tests]] still says
   test data is written out in the test. They can be revisited after the rework.
7. **End-to-end means the outer boundary of this repository** ([[approach#tests]]). Testing that needs more than the
   repository is declared with `tested-by:`, wherever and however it happens.
8. **The proposals are written into the spec with a "Proposed" note** rather than kept only on this page, so the docs
   that mention them have links that resolve. Accepting one means removing its note and making the changes the note
   lists.
9. **Fixed in passing:** "on an requirement" in [[REQ-FMT-002]], a line break the item-to-requirement rename missed.
10. **Cairn's principles live on [[approach]]**, the design doc that says what cairn is for, in their own section after
    the hierarchy they sit on top of. They do not carry `kind: principle` yet, because `kind` is not a known field
    until [[REQ-FMT-011]] is built and marking them now would make `cairn check` warn. Until the withdrawals are
    accepted, the same text is in two places; this is temporary.
11. **[[REQ-LCK-004]] was added because nothing else would notice a change** to a principle that nothing links to: the
    lock file records only tracked links.
12. **Moved in passing:** [[REQ-FMT-010]] (`tested-by:`) was under "Doc sections" in [[spec/format]]; it is a
    requirement field, so it is now under "Requirements".
13. **A test with no requirement and no mark is an error, not a warning**, because the owner wants the mark to be
    required, and warnings never fail `cairn check`. The mark carries a reason for the same reason a clearance does
    ([[REQ-CLR-002]]).
14. **Accepting a proposal applies what its note listed**: [[REQ-LNK-005]] lists five relations, [[REQ-FMT-002]] and
    [[REQ-FMT-008]] gain the keys `relies-on`, `tested-by` and `kind`, [[REQ-FP-001]] names its `tested-by:` exception,
    and the tables in [[REQ-RUL-002]] and [[REQ-RUL-003]] gain `relies-on` and principles. The code does not know the
    new keys yet; [[plan]] schedules them, with the rest, in slice 2.
15. **The withdrawn requirements keep their headings**, with "Withdrawn." and a note pointing to the principle, as
    [[spec/index]] says. Decisions 1, 3 and 6 still `explains:` them; that is left alone, because the decisions page
    is not to be extended (open question 10).
16. **Scheduled in [[plan]]:** slice 2 gets [[REQ-QRY-017]], [[REQ-SRC-006]], [[REQ-LNK-012]], [[REQ-LNK-013]],
    [[REQ-FMT-010]], [[REQ-FMT-011]] and, under `REQ-FP` and `REQ-LCK`, [[REQ-FP-005]] and [[REQ-LCK-004]]; slice 3
    gets [[REQ-QRY-019]]; slice 4 gets [[REQ-EDT-006]]. Slice 1 now lists `REQ-LNK-001`–`011` rather than all of
    `REQ-LNK`, and slice 6 no longer lists the withdrawn [[REQ-USE-003]].
17. **[[REQ-LNK-014]] and [[REQ-LNK-015]] are built with the test rework** ([[plan#tests-as-claims]]), not in a
    slice: the rework is where every test gets linked or marked, and the check keeps it that way afterwards.

## Changes

- New: [[approach]], [[testing]], this page.
- `docs/decisions.md`: decisions 24 to 28.
- [[style#tests]]: claim rules.
- `AGENTS.md`: [[approach]] and [[testing]] in the reading list; the claim rule under rule 2; the test docstring
  convention.
- [[spec/queries]]: [[REQ-QRY-016]] and [[REQ-QRY-018]], accepted; [[REQ-QRY-017]], proposed. Also proposed:
  [[REQ-SRC-006]] in [[spec/sources]], [[REQ-LNK-012]] in [[spec/links]], [[REQ-FMT-010]] in [[spec/format]],
  [[REQ-FP-005]] in [[spec/tracking]], [[REQ-EDT-006]] in [[spec/editor]]. For principles, proposed:
  [[REQ-FMT-011]], [[REQ-LNK-013]], [[REQ-LCK-004]], [[REQ-QRY-019]]; [[spec/use]] marks the proposed withdrawals.
- [[approach]]: a row for what you did not test, and sections [[approach#limits]] and [[approach#beyond]]; a row
  and a section for [[approach#principles]], with cairn's three principles; a principle layer in the hierarchy.
- `AGENTS.md` rule 2: changing a principle is an intent change.
- [[spec/links]]: [[REQ-LNK-014]] and [[REQ-LNK-015]], proposed. Decision 25, [[approach#tests]],
  [[testing#claims]] (with an example) and [[style#tests]]: internal tests.
- [[plan]]: [[plan#tests-as-claims]], before slice 2.
- `README.md` and [[architecture]]: link to [[approach]].
- **Code, after the docs were committed:** [[src/cairn/repository.py]] said it implemented the withdrawn
  [[REQ-USE-003]]; it now refers to the principle [[approach#portable]], which cannot be implemented, only served. An
  audit found nothing else in the code that disagrees with the accepted docs. What remains is scheduled: the new field
  keys and `relies-on` in slice 2; internal marks, claims and [[REQ-LNK-014]] with the test rework, where the three
  tests that link no requirement today are marked internal.

## Verification

- `uv run cairn check`: 0 errors, 0 warnings (390 nodes, 154 tracked links, 340 references, after decisions 26 to 28,
  internal tests and their proposals).
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy`: clean. `uv run pytest`: 55 passed. Run to confirm
  nothing outside the docs changed.
- Not checked: how the new pages render in MkDocs (no site yet, slice 4).

## Open questions

1. Do you accept [[REQ-QRY-016]] and its refinement [[REQ-QRY-018]] as written? If so, the `cairn show` part is built
   with the test rework. **Answered:** accepted by the owner. Their "Proposed" notes were removed, and
   [[plan#tests-as-claims]] now builds the `cairn show` part.
2. [[REQ-USE-001]] says what cairn is, but not who it is for or why. Should it say that cairn exists to make reviewing
   and steering agent-written work practical? That would be an intent change to the first requirement. **Opened up by
   the owner:** most `REQ-USE` requirements are not testable; they are closer to design goals or principles, and
   nothing could implement or test [[REQ-USE-001]]. This needs a discussion of what a requirement is in cairn before
   the wording of [[REQ-USE-001]] is settled. **Answered:** untestable intent moves to design docs as principles
   (intent changes 8 to 10). [[approach#what-cairn-is]] keeps the old wording; who cairn is for is said by the rest of
   [[approach]].
3. Should cairn warn about a test that links no requirement, or one whose docstring has no claim? [[approach#tests]]
   says such a test points at a missing requirement or undecided behavior; a warning would make that visible. It would
   be a new requirement. **Answered for tests without a requirement:** every test links a requirement or is marked
   internal, with a reason, and one that does neither is an error (intent change 11). A test with no claim is still
   only shown as having none ([[REQ-QRY-016]]); whether that should be reported too is left open.
4. Exit codes (2 when cairn cannot run) are pinned only by a test and a change-page decision. Should they become a
   requirement? **Answered:** no. Not every detail needs a requirement; if something comes to rely on the exit codes,
   they become one then. Their tests are marked internal in the rework.
   **Reversed** on [[changes/docs-and-tests]] (intent change 14): reviewing an internal test, the owner found it was
   internal only because no behavior had been decided, and CI does rely on telling a failed run from a clean one.
5. End-to-end tests in real projects usually span several repositories, and cairn works within one. Does
   [[approach#tests]] need a principle now for how intent crosses repositories, so the single-repository design does not
   have to be reworked later? **Answered:** yes, as decisions 26 and 27 and the proposals in intent change 7.
6. Do you accept the proposals in intent change 7? They are unscheduled; [[REQ-FMT-010]], [[REQ-FP-005]] and
   [[REQ-QRY-017]] fit slice 2, where fingerprints and `status` are built. [[REQ-SRC-006]] and [[REQ-LNK-012]] need
   fingerprints too; [[REQ-EDT-006]] needs the language server (slice 4). **Answered:** accepted, and scheduled in
   [[plan]] (decision 16).
7. Is a requirement a gap when it has no tests itself but every requirement that refines it is tested? As written,
   [[REQ-QRY-017]] says yes. The alternative counts tests of refinements, which hides less only if the refinements
   cover the whole parent, and cairn cannot tell. **Answered:** no; tested refinements cover their parent, and
   adequacy is left to review (intent change 12).
8. Can a requirement rely on a requirement that is not foreign, such as one in another source of the same repository?
   As written, [[REQ-LNK-012]] allows only foreign targets. **Answered:** only foreign, for now.
9. Do you accept the principle proposals and withdrawals in intent changes 9 and 10? [[REQ-FMT-011]] and
   [[REQ-LNK-013]] are small changes to code that exists; [[REQ-LCK-004]] needs the lock file (slice 2);
   [[REQ-QRY-019]] needs `guide` and `brief` (slice 3). **Answered:** accepted. Applied, and scheduled with the rest.
10. The decisions page has become part of the approach without being meant to: [[approach]] lists it as what stands
    in for "why it is shaped this way", and every decision here is formal in tone. The owner wants it to stay an
    informal record. Should it? If it stays informal, what takes its place in the approach, if anything?
    **Left open by the owner.** Until it is settled, no more docs point to the decisions page as part of the
    approach, and no new rules depend on it. **Then answered, on the `editor-basics` branch:** design docs in
    `docs/design/` are where how and why each part works lives, and the decisions page is history (intent change 4
    on [[changes/editor-basics]]).
