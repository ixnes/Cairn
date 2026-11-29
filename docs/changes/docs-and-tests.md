# Docs restructure and test rework

## Summary

Step 4 of [[plan#order]], before the owner's systematic review. The decisions page is gone: each entry now lives where
a reader looks for it, mostly in the design pages, which now share one shape (the story, how the code meets its
requirements, why it is built this way, traps, testing). New doc layers: `docs/traces/` follows a command through
the code hop by hop, `docs/guide/` says how to use cairn, and `docs/how-to/` gives recipes for common tasks. Ruff now
checks docstrings on public code. Every test now starts with its claim in a paragraph of its own, makes one claim, and
links a requirement or is marked `Internal:`. `cairn check` enforces that ([[REQ-LNK-014]], [[REQ-LNK-015]]), and
`cairn show` prints each linked test's claim ([[REQ-QRY-016]], [[REQ-QRY-018]]).

Later on the branch, during the owner's review, the rule for tests changed again (intent change 16): only a test that
runs cairn through the command line or the language server links a requirement. A test of one part names the design
section it checks, or is internal.

## Intent changes

1. **[[approach#layers]], new section.** It states what the owner decided before this branch: requirements are the
   primary intent; design docs say how the code meets them and why; a fact may be in both when one links the other;
   change pages are history, and a change-page decision that still holds belongs in a design doc too. The wording is
   the agent's, for the owner to check.
2. **`AGENTS.md` rule 2** now reads "changing a decision (what a design page says and why)", since decisions no
   longer have a page of their own. The reading list drops the decisions page and adds traces, the guide and how-tos.
3. **`explains:` links moved off the decisions page.** Requirements the decisions page explained are now explained by:
   [[approach#tests]] ([[REQ-QRY-016]], [[REQ-QRY-018]], and also [[REQ-LNK-014]], [[REQ-LNK-015]]),
   [[approach#principles]], [[approach#limits]], [[approach#beyond]], [[approach#vocabulary]] ([[REQ-USE-005]]),
   [[architecture#python-core]], [[plan#slices]] ([[REQ-USE-004]]), [[design/reading#why]] ([[REQ-SRC-003]],
   [[REQ-SRC-005]]), [[design/graph#why]] ([[REQ-LNK-003]]), and [[design/queries]] (the query and eval requirements).
   Links to the withdrawn [[REQ-USE-002]] and [[REQ-USE-003]] were dropped; [[architecture#tree-sitter]] links the
   principle [[approach#portable]] instead. Nothing in the requirements themselves changed.
4. **Three tests became internal**, as [[plan#tests-as-claims]] said: no requirement outside git
   (`test_cairn_cannot_run_outside_a_git_repository`), a missing git (`test_cairn_needs_git_on_the_path`) and a
   non-UTF-8 file (`test_a_file_that_is_not_utf8_is_an_error`). None linked a requirement before, so no claim left a
   requirement.
5. **Claims reworded to say what each test already enforces.** No test's check was weakened. Tests that checked
   several behaviors were split: in `tests/test_graph.py` (relation inference into four; explicit relations into
   three; `implements` from code and from a test into two), `tests/test_python_adapter.py` (where links attach into
   four; names defined twice into two; tests in and outside test files into two), `tests/test_markdown.py`
   (statement and notes; slugs and numbered slugs; `explains:` fields and unknown fields), `tests/test_config.py`
   (a source's fields, the full-match pattern, the file's source; finding and loading a missing config),
   `tests/test_show.py` (`refines` and `tests` as active ends) and `tests/test_links.py` (target and relation).
6. **The requirement splits** ([[plan#docs-restructure]]), one at a time, each after the owner's yes.
   - **[[REQ-EDT-001]] split, accepted by the owner.** It is now the umbrella ("cairn's link features are available
     in any editor with an LSP client, through `cairn lsp`"), refined by [[REQ-EDT-008]] (go to target),
     [[REQ-EDT-009]] (hover), [[REQ-EDT-010]] (find references), [[REQ-EDT-011]] (diagnostics on the link, following
     unsaved edits), and, for slice 4, [[REQ-EDT-012]] (suspect diagnostics), [[REQ-EDT-013]] (requirements and
     tests above each anchor) and [[REQ-EDT-014]] (clearing as a code action). The refinements are nested headings
     under [[REQ-EDT-001]] in [[spec/editor]]. Each test and module that linked [[REQ-EDT-001]] now links the
     refinement it tests or implements; [[src/cairn/lsp.py]] keeps [[REQ-EDT-001]] for the server itself. The
     editor design page's sections explain the refinements, and the plan lists the slice 1b and slice 4 parts by ID.
     [[REQ-EDT-001]] is covered through its refinements only once slice 4 tests 012 to 014.
   - **[[REQ-QRY-020]] split in two, as the owner reshaped it.** The agent's draft (an umbrella and three
     refinements: changed requirements and docs, changed claims, changed links) was declined: the owner asked for two
     requirements, one for nodes that changed and one for changes to the link structure, with no umbrella.
     [[REQ-QRY-020]] now says `cairn diff` lists the requirements, pages, doc sections and tests added, removed or
     changed, with the changed lines, a test's text being its docstring, and other code not compared.
     [[REQ-QRY-021]], new, says it lists tracked links added or removed, compared by their two ends and relation, so
     writing a link in another place is not a change. That last sentence was only in [[design/diff#compared]] before;
     the code already behaves that way. The owner's words were "nodes whose fingerprints have changed"; the
     requirement says "changed" because `cairn diff` compares title, fields, text and notes, which is more than a
     fingerprint covers ([[design/diff#why]]). The link test in `tests/test_diff.py` now tests [[REQ-QRY-021]], and the
     "no change" test tests both. A new test claims the moved-link sentence:
     `test_a_link_written_in_another_place_is_not_a_change`.
   - **[[REQ-SRC-001]] split, as the owner reorganized it.** The agent's draft (keep [[REQ-SRC-001]], add one
     requirement for finding and reading the config) was replaced by the owner's: [[REQ-SRC-001]] is an umbrella about
     the file (found as the nearest `cairn.toml` at or above where cairn runs; none, or invalid TOML, stops cairn and
     says why), and one refinement per field of a source says what it accepts and what it refuses:
     [[REQ-SRC-007]] `id`, [[REQ-SRC-008]] `path`, `REQ-SRC-009` `mode`, [[REQ-SRC-010]] `id_pattern`.
     [[REQ-SRC-002]] keeps what the modes mean; [[REQ-SRC-004]] keeps overlapping sources. Two wordings are the
     agent's, matching the code: a source's path is relative to the folder that holds `cairn.toml` (the old text said
     the repository root, which is usually the same folder), and a requirement's ID matching in full moved from
     [[REQ-SRC-001]] to [[REQ-SRC-010]]. `tests/test_config.py` was rewritten field by field: for each field, that a
     valid value is accepted (both modes; a folder or a single file as path), that a missing one is refused, and that
     an invalid one is refused.
     **Then reworked by the owner:** the mode field moved into [[REQ-SRC-002]], which now refines [[REQ-SRC-001]]
     and says only that a source has a `mode`, `read-only` or `editable`, and that one without a mode or with any
     other is refused. `REQ-SRC-009` was removed; it never existed outside this branch, so no ID is lost. Also
     removed from [[REQ-SRC-002]]: that only editable requirements can be changed in the repository, which
     [[REQ-SRC-003]] already says for read-only sources, and that requirements of either mode can be the target of
     any link, which nothing suggested otherwise (the one exception, foreign sources, is in [[REQ-SRC-006]]). The
     agent then re-pointed the links to `REQ-SRC-009` (in [[src/cairn/config.py]], [[design/reading#config]] and
     `tests/test_config.py`) to [[REQ-SRC-002]], and nested it under [[REQ-SRC-001]] between path and ID pattern.
   - **Fixed while testing the split: a source field that is not text crashed cairn.** `id_pattern = 5` raised a
     `TypeError` instead of being refused, and `id = 1` was accepted. [[src/cairn/config.py]] now refuses any source
     field that is not text, naming it; `test_a_source_field_that_is_not_text_is_refused` claims it for all four
     fields. This is the code meeting the new refinements, which say an invalid value is refused.
   - **[[REQ-LNK-007]] split, with the owner's change.** The agent's draft had three refinements (links in code, on
     field lines, on a `Design:` line); the owner asked for `implements` and `tests` to be separate requirements.
     [[REQ-LNK-007]] is now the umbrella: a link without an explicit relation gets one from where it is written, and
     a link anywhere else, including code pointing at anything but a requirement, is a reference. Its refinements are
     [[REQ-LNK-016]] (code that links a requirement implements it), [[REQ-LNK-017]] (a test that links a requirement
     tests it), [[REQ-LNK-018]] (`refines:` and `explains:` lines give their relation, and one that cannot hold is an
     error) and [[REQ-LNK-019]] (a `Design:` line is `explains`, and one that cannot hold is an error). The table and
     the error sentence of the old statement are spread over the four; nothing they say changed. In
     `tests/test_graph.py` the `explains:`/`Design:` test and the cannot-hold test were each split by line, and every
     inference test now links its refinement; the reference test stays on [[REQ-LNK-007]].
7. **Where `implements` links go, changed by the owner after the branch's first commit.** [[guide/links#code]] used
   to say the module docstring lists the requirements the module implements, and a function links one only when it is
   narrower; 93 of 114 `implements` links ended up on modules. It now says to anchor as specifically as possible,
   that several anchors may implement one requirement, and that a module-level link is for what the whole module
   implements. `AGENTS.md` says the same. The wording is the agent's, for the owner to check. The existing links
   are not moved yet.
   **Then moved, at the owner's request.** Every module-level `implements` link but one now sits on the class or
   function that decides the behavior; where several functions each carry part of a requirement, each links it.
   There are 139 `implements` links where there were 114, and one on a module where there were 93. Every requirement
   that had an `implements` link still has one, and none gained its first. Only docstrings and one comment changed.
   Where each link went was the agent's judgement, link by link, and is for the owner to check in the first review.
   - **The one left on a module: [[REQ-RUL-003]] on [[src/cairn/rules.py]].** The default rules are the constant
     `DEFAULT_RULES`, and a constant is not an anchor: a link in a comment above it attaches to the module
     ([[REQ-ANC-002]]). Regions ([[REQ-ANC-003]], slice 6) would give it an anchor.
   - **Links that a dispatcher carries.** [[src/cairn/cli.py::_tracking]] links the five requirements whose commands
     it runs, and [[src/cairn/config.py::_read_source]] the four source fields it checks. Each is one function doing
     several requirements' work; splitting them is a code change, not done here.
   - **Private functions gained docstrings** to carry their links, and the handlers nested in
     [[src/cairn/lsp.py::create_server]] gained one line each.
8. **[[REQ-FMT-012]], new: withdrawn requirements render apart.** Stated by the owner while cleaning up, after
   deleting the withdrawn [[REQ-USE-001]] to [[REQ-USE-003]] broke 12 links from change pages: the Markdown is not
   how requirements are meant to be read, so a withdrawn requirement stays where it is, and the MkDocs plugin sets it
   apart, collapsed at the end of its page, with its anchor still working. Scheduled in slice 4 with the plugin. The
   rule in [[spec/index]] now says why a withdrawn requirement stays in place.
9. **[[REQ-USE-005]], plain vocabulary, withdrawn.** Raised by the owner: it had no tests, and no automated test or
   step in a design verification protocol could check it in a meaningful way; a scan of strings for forbidden words is
   a lint, not verification. Its three parts went where they belong: the words to [[style#vocabulary]] as a writing
   rule, their reason stays in [[approach#vocabulary]], and the relation name `tests` was already fixed by
   [[REQ-LNK-005]]. `AGENTS.md` and [[guide/requirements]] now cite the style rule.
10. **[[guide/requirements#verifiable]], new rule: a requirement must be verifiable** by an automated test or by a step
   a tester can carry out and an auditor can review. The owner's bar, used to withdraw [[REQ-USE-005]], written down
   for whoever proposes the next requirement.
11. **[[REQ-USE-004]], cairn tracks itself, withdrawn.** Raised by the owner during review: it was the only live
   requirement left in its area, and by [[guide/requirements#verifiable]] it describes how this repository is
   developed, not what cairn does for its users. It stays a practice (`AGENTS.md`, [[plan#slices]]); the self-check
   test keeps its claim and is now marked `Internal:`. The owner had already accepted its two links; they show up as
   removed events, as the review should.
12. **Who clears, and how, agreed with the owner** after a clearance by the agent would have been recorded under the
   owner's name. [[REQ-CLR-001]] gains the kind `intended` for links removed, moved or changed on purpose, and says the
   git identity recorded is the person responsible; new [[REQ-CLR-008]]: a clearance records the actor when it is not
   that person (`--by`, `CAIRN_ACTOR`), shown as "Claude Code for Erik Lampe"; new [[REQ-CLR-009]]: `cairn clear
   --cause` clears every link under a cause that needs it. `AGENTS.md` gains rule 7: agents clear what their changes
   disturb, under their own name, and never review. Self-review stays allowed; marking it, and forbidding it for
   teams, are deferred ([[design/tracking#clearance]]).
13. **Withdrawn requirements are marked, reviewed once, then ignored.** Raised by the owner during review: the five
   withdrawn [[spec/use]] requirements kept coming back as review items, and withdrawing one should be brought to the
   reviewer's attention once. New [[REQ-FMT-013]]: a `withdrawn:` field marks a withdrawn requirement, and its heading,
   ID and statement stay. New [[REQ-LST-003]]: one withdrawn item per withdrawal, with the reviewed links it forgets,
   accepted directly and recorded in `cairn.lock`. New [[REQ-LST-004]]: links to or from a withdrawn requirement are
   not tracked for review. New [[REQ-LNK-020]]: a tracked link left to one is a `cairn check` warning.
   [[REQ-FMT-012]] now keys off the field, and [[REQ-FMT-002]] lists `withdrawn` as a known key. [[REQ-USE-001]] to
   [[REQ-USE-005]] now carry the field, and their statements, replaced by "Withdrawn." earlier on this branch, are back
   as they were (from `e12d2f0` for 001 to 003, `ec7256c` for 004 and 005).
14. **[[REQ-CMD-001]], new: when cairn cannot run.** Raised by the owner while reviewing
   `test_cairn_needs_git_on_the_path`, which was internal only because no requirement said what cairn does without
   git. Missing git, no git repository, a missing or invalid `cairn.toml`, an unreadable `cairn.lock` or an unknown
   `diff` revision: cairn says what is wrong on standard error and exits with code 2, which it uses for nothing else.
   One requirement for all of them; the owner said specific cases can be refined out if their tests grow heavy. It
   reverses open question 4 of [[changes/approach]], where exit codes were left to a test. The three tests that were
   internal for this reason now test it, and a new test covers an unreadable `cairn.lock`. Placed in slice 1's row of
   [[plan]], since it was built then. Drafted first as `REQ-QRY-022` in [[spec/queries]]; before it was committed,
   the owner moved it to a new area for the command line, [[spec/commands]], since it is about every command and not
   the query layer, and more will follow. The ID `REQ-QRY-022` was never committed, so it is free.
15. **[[REQ-SRC-001]] and [[REQ-CMD-001]] no longer overlap.** Raised by the owner: both said that a missing or
   invalid `cairn.toml` stops cairn with a message. [[REQ-SRC-001]] now says only where requirements come from and
   which `cairn.toml` is used, and points to [[REQ-CMD-001]] for what happens when there is none or it cannot be used.
   [[REQ-CMD-001]] now lists its cases, the config's among them, and says the message names what is at fault (as
   [[REQ-SRC-001]] did). The refinements of [[REQ-SRC-001]] still say what is refused; [[REQ-CMD-001]] says what
   refusing does. Four tests moved with the claim: three in `tests/test_config.py` (no config above the start, a
   missing config, a config that is not TOML) and `test_cairn_cannot_run_without_a_config` now test [[REQ-CMD-001]];
   the nearest-config test stays with [[REQ-SRC-001]].
16. **Three kinds of test, and only a requirement test links a requirement.** Raised by the owner (open question 8): a
   unit test gives early warning and says where a failure is, but can it show that a requirement holds? Drafted as a
   proposal (`docs/proposals/test-levels.md`, removed now that it is decided) and accepted with these answers:
   - Calling `main()` in the test's own process counts as running cairn. Nothing here is safety-critical enough to
     make that shortcut irresponsible.
   - A design test names its section on a `Design:` line. Design tests are not enforced: they are for a design
     element important or complex enough that its behavior should be made clear, or critical enough to safeguard. A
     test kept for coverage is internal.
   - Cairn does not enforce the split. Keeping the kinds apart is good practice.
   - Do it now, before the review goes further.
   - The names *requirement test* and *design test* stand.
   - Added by the owner: a requirement test is laid out so that it can be rendered easily into a test protocol that
     a person could perform.

   What changed in intent: [[approach#tests]] gains [[approach#kinds]] and no longer says that end-to-end and unit
   tests "differ in level of detail, not in kind". [[REQ-LNK-014]] is reworded: a test links a requirement, names a
   design section or is marked internal (it was the first or the last). [[REQ-LNK-019]] is extended from module
   docstrings to test docstrings. New [[REQ-LNK-021]]: a Python test names its design section on a `Design:` line.
   [[REQ-QRY-016]] is extended: a design section is shown with the claims of the tests that check it. [[testing]] is
   rewritten around the kinds. Its layout for requirement tests ([[testing#requirement-tests]]: `# Setup:`, `# Step:`
   and `# Expected:` parts, with files, commands and expected results written out) is the agent's reading of the
   owner's last point, and is for the owner to check.

   What it did to the tests: of 206 tests, 59 are now requirement tests, 82 design tests and 65 internal. The 143
   tests that called a part directly and linked a requirement no longer link one (163 `tests` links gone): 80 became
   design tests and 63 internal. 29 built requirements have a requirement test, and 48 have none yet
   ([[plan#requirement-tests]]). It also settles intent change 15: the three config tests and the git test moved to
   [[REQ-CMD-001]] there are internal now, and [[REQ-CMD-001]] and the `REQ-SRC` requirements are tested only
   through the command line.
17. **[[REQ-FMT-008]] no longer says a section can explain doc sections.** It read "`explains:` lists the requirements,
   doc sections or code that the section explains". Found while writing the Format requirement tests (open question
   14): cairn refuses a section that explains a section, and [[REQ-RUL-002]] and [[design/graph#relations]] give
   `explains` only between a doc and code or a requirement. The owner called "doc sections" a slip, so the
   requirement now lists requirements and code. No code changed.
18. **[[REQ-QRY-022]], new: `show`.** Drafted by the agent at the owner's request (open question 17), so its wording
   is for the owner to accept in review. `cairn show` was a deliverable of [[plan#slice-1]] that no requirement
   described, though most requirement tests read their results from what it prints. The requirement says what
   `show` prints for a node (its kind, file and line, title, fields and text; each tracked link worded from the
   node's own side, with every place it is written; each place that refers to it) and what it does with an ID that
   does not exist (says so on standard error, suggests the closest IDs, exits with code 1). Three things about it:
   - It is in [[spec/queries]], beside `status`, `impact` and `diff`, which have one requirement per command, and
     not in [[spec/commands]] as the agent first suggested: that page is about what every command shares.
   - It takes the ID `REQ-QRY-022`, which intent change 14 used in a draft and left free.
   - Its last sentence is what [[REQ-QRY-005]] asks of every query. That requirement is built in slice 3, and
     `cairn impact` does not suggest IDs yet, so the test of `show` could not honestly link it. A note on the
     requirement says so; the overlap is to be settled when slice 3 builds [[REQ-QRY-005]].

   The test of `cairn show` with an unknown ID now links [[REQ-QRY-022]] instead of [[REQ-LNK-004]], which is about
   `cairn check` and keeps its four other tests. No code changed but docstrings.
19. **[[REQ-FP-004]] says "whitespace and comments", not "reformatting".** It read "Reformatting code, or adding,
   removing or editing a comment (links included), leaves its fingerprint unchanged", under the title "Formatting
   never changes a fingerprint". The requirement tests found that a formatter also changes tokens (a trailing comma,
   a string's quotes, redundant brackets), and that those change the fingerprint (open question 20). The owner chose
   to reword the requirement to what is built, not to change the fingerprint. It now says that changing only
   whitespace and line breaks, or a comment, leaves the fingerprint unchanged, and a note names the three formatter
   changes that do not. No behavior changed. Ignoring trailing commas and quote style is recorded as deferred
   ([[plan#deferred]]).
20. **[[REQ-CMD-001]] gains a case: a command line that cannot be understood.** The requirement tests found that a
   command cairn does not have, a missing argument or a value an argument does not take ends with exit code 2, which
   the requirement kept for a command that cannot run (open question 24). The owner said to match the usual
   convention, and exit code 2 for such a mistake is the convention, so the behavior stays and the requirement's
   list now names the case. No code changed.
21. **Two behaviors of review are now required** (open question 25, at the owner's word). New [[REQ-CLR-010]],
   refining [[REQ-CLR-004]]: `cairn accept --cause` accepts every link under a cause that is ready for review and
   leaves those that need a clearance, are stale or are deferred. And [[REQ-CLR-004]] no longer calls the note
   optional for both verdicts: it is optional when accepting, and a rejection without one is refused. Both describe
   what cairn already did.
22. **Three claims say more than they did**, in tests rewritten for the layout (decisions 30 and 31). No claim was
   removed and no check weakened; each test now checks what its claim adds. They are flagged here because a claim is
   intent ([[approach#tests]]), and are the owner's to judge in review.
   - The one older test of `cairn diff` claimed "`cairn diff HEAD` reports a requirement edited in the working tree
     since the last commit". The test in its place claims "`cairn diff` lists a requirement whose statement changed
     since the revision, with the old line and the new one".
   - The hover test claimed "the target's ID, title and text". It now claims "the target's ID, kind, title and text
     and the target's links", which is what [[REQ-EDT-009]] says.
   - The completion test's claim gained "each with its title", from [[REQ-EDT-007]].

## Decisions

1. **Where each decision went.** The problem, the approach, tests as intent, principles, declared limits and the
   multi-repository mechanisms went to [[approach]]; the name, the Python core and tree-sitter to [[architecture]];
   slicing, CI and what is deferred to [[plan]] ([[plan#slices]], [[plan#deferred]]); sources, import and the
   requirement format to [[design/reading#why]]; node IDs, link syntax and the two tiers to [[design/graph#why]];
   nested anchors to [[design/python#why]]; fingerprints, link-set events, rules and clearance to
   [[design/tracking#why]]; the query layer and evals to the new [[design/queries]]; the hard cases of anchors to
   [[how-to/add-a-language-adapter#hard-cases]]; legibility stays in [[style#priority]].
2. **Old links re-pointed, history kept.** Every `[[decisions#...]]` link, on old change pages too, now points at the
   entry's new home. A bare link to the page became the plain text `docs/decisions.md`, since the page no longer
   exists. No change-page entry was otherwise edited.
3. **The design pages' shape.** "How the code meets its requirements" holds the old sections as subsections, so every
   explicit anchor other pages link to still resolves. "Where to start reading the code" moved into the story.
   Rejected alternatives from the change pages (the review panel's three shapes, location links, no cache) are in the
   "why" sections.
4. **[[guide/requirements]] is the old `docs/requirements.md`**, moved with `git mv`; its links were re-pointed.
5. **pydocstyle (`D`, Google convention) covers `src/` only.** Tests carry claims, which [[testing#claims]] governs and
   `cairn check` checks; the docstring rules would demand Google sections there. Twenty-one findings were fixed, mostly
   two-line summaries split into a summary and a paragraph.
6. **Claims and internal marks are read by the adapter** ([[design/python#claims]], [[design/python#internal]]): new
   `Node.claim` and `Node.internal_reason`, set only on tests. The mark may be any paragraph after the claim. A mark
   with no reason is an adapter finding.
7. **The unlinked-test check is in the graph** ([[design/graph#tests]]), after links are decided, because only the
   graph knows whether a test's links resolved to requirements.
8. **`cairn show` prints a claim on its own line under the test's link**, indented, as `claim: ...` or `(no claim)`.
9. **The internal tests say why in their reason**, and the two about git point at where that was decided
   ([[changes/slice-1]], decision 1; [[changes/approach]], open question 4).
10. **The three withdrawn requirements were restored, not archived elsewhere.** Options discussed with the owner: an
   archive page, treating change-page links as history (warnings), resolving old links from git history, or rewriting
   them as plain text. The owner chose to keep them in place and solve the clutter in rendering ([[REQ-FMT-012]]),
   which keeps history resolving and IDs reserved with no new mechanism. The owner's removal of the "From slice 1
   onward" note under [[REQ-USE-004]] was kept.
11. **A withdrawal is reviewed directly, without a clearance**, like an added link: it is already an intent change the
   owner decided, so a clearance would only repeat it ([[design/tracking#withdrawn]]).
12. **A withdrawal is named by the requirement alone.** `cairn accept REQ-USE-005`, and in the panel's requests an
   empty second end; `cairn accept --cause` works too, since the cause is the requirement. `cairn explain` and
   `cairn clear` take links only.
13. **The reason is plain text in the field; links to where the intent went stay in the note**, so the field adds no
   links to the graph.
14. **The review panel's list is rebuilt from disk every time.** Found by the owner: [[REQ-CMD-001]], in a file the
   agent created, did not show in the panel. The server listed files only at start and on the editor's saves. Now it
   lists them afresh and rebuilds the graph before every list (about 0.3 s here), and the extension refreshes the list
   half a second after any change on disk, not only to `cairn.lock` ([[design/editor#review-panel]]). Rejected:
   rebuilding only on the client's file events, which would leave the refresh button showing a stale graph.
15. **Which unit tests became design tests** was the agent's judgement, test by test, and is for the owner to check in
   review. Design tests (80, and 2 new): those of fingerprints, the lock file, snapshots, the rules, the states of a
   link, link-set events and withdrawals ([[design/tracking]]); of resolving, relations, merging and which end of a
   link acts ([[design/graph]]); of link syntax, Markdown reading and slugs ([[design/reading]]); of symbols,
   attachment, names defined twice, what is a test, claims and marks ([[design/python]]); and of what `cairn diff`
   compares ([[design/diff#compared]]). Internal (63), in three groups, each saying which in its reason: 37 whose
   behavior a requirement test shows through the command line or the language server (the config, listing files,
   navigation, a few of the graph and of `cairn show`); 23 whose claim is a requirement's but whose requirement test
   is not written yet, which point at [[plan#requirement-tests]]; and 3 that pin down a detail no requirement or
   design section states.
16. **The folders are `tests/requirements/` and `tests/parts/`**, with the shared helpers left in `tests/`. Test files
   keep distinct names across the two (`test_diff.py` and `test_diff_command.py`), because pytest and mypy both take
   a test file's name as its module name.
17. **Requirement tests use one helper and literal values.** `cairn(folder, "check")` in `tests/support.py` runs the
   command and returns its exit code, standard output and standard error. Expected results are written as the
   tester would see them (`2`, not `EXIT_CANNOT_RUN`).
18. **Sources and the command line were done first**, because the owner's review is in the sources: 19 requirement
   tests in `tests/requirements/test_sources.py` and 8 in `tests/requirements/test_commands.py`, one of which runs
   cairn with git taken off the `PATH`. Three older cannot-run tests were replaced by those in `test_commands.py`.
   The 19 unit tests of the config were kept as internal tests rather than deleted (open question 11).
19. **A design test's link is the `explains` link a `Design:` line already gave**, so nothing was built for it but
   reading the line in a test's docstring. `cairn show` needed no change: it already printed a claim under any
   linked test. The cost is that a changed design test is not flagged ([[design/tracking#traps]]).
20. **The panel asks the right question for a design test** ("does the test check what the section says?"), and for
   any doc that explains code, where it used to read backwards ("does the code explain the doc?"). The command line
   still prints such a link as "code explains doc" (open question 12).
21. **Format was the second area.** 23 requirement tests in `tests/requirements/test_format.py`, for [[REQ-FMT-001]] to
   [[REQ-FMT-008]] and [[REQ-FMT-013]] as far as they are built. Most read the format off what `cairn show` prints.
   Three choices in them:
   - That notes are not part of the statement cannot be seen in what `cairn show` prints, which is the same either
     way. So that test reviews a link, edits a note and then the statement, and reads `cairn status` after each.
   - The expected anchors of headings were written from the rule MkDocs follows. MkDocs itself is not run; it is not
     installed until slice 4.
   - The tests cover the field keys that are built: `refines`, `revision`, `tags` and `withdrawn` on a requirement,
     `explains` and `tags` on a doc section. `relies-on`, `tested-by` and `kind` are slice 2c ([[plan]]).

   Two unit tests in `tests/parts/test_markdown.py` waited for these. One now names the requirement test. The other
   pins down a warning for a `refines:` or `explains:` field with no link, which [[design/reading#fields]] describes
   and no requirement asks for (open question 16).
22. **A step that edits a file is written as the edit**, such as `PAGE.replace("March", "April")`, with the same said
   in words in its comment, instead of the whole page written out again. Added to [[testing#requirement-tests]] by
   the agent when the first test needed it; for the owner to check.
23. **Links was the third area.** 33 requirement tests in two files that follow the two halves of [[spec/links]]:
   `tests/requirements/test_link_targets.py` (12: syntax, what a link can name, links that lead nowhere) and
   `tests/requirements/test_link_relations.py` (21: tracked links and references, the relation a link gets from its
   place, written relations, what counts as a test, a link written twice, links to a withdrawn requirement). They
   cover [[REQ-LNK-001]] to [[REQ-LNK-011]] and [[REQ-LNK-016]] to [[REQ-LNK-020]] as far as they are built. What is
   not built is not tested: `relies-on` and refining a principle are slice 2c, and the parameter types
   [[REQ-LNK-003]] asks for when a qualified name is ambiguous are needed by no language cairn reads yet.
   - **The five older tests in `tests/requirements/test_cli.py` are gone from it.** Two were rewritten in the layout
     (a broken link is reported with its file and line; a requirement is shown with its links). Two repeated claims
     that `test_kinds_of_test.py` already makes in the layout and in the wording of intent change 16. The fifth,
     about `cairn show` and an unknown ID, was moved to `test_link_targets.py` as it was (open question 17). The file
     keeps its two internal tests. That fifth test then moved again, to `tests/requirements/test_show_command.py`,
     when `show` got its requirement (intent change 18).
   - **Eleven internal tests of the graph and of `cairn show` have new reasons**: nine no longer wait for a
     requirement test, and two named a test that has moved. Twelve internal tests still wait, in tracking, rules,
     `cairn show` and `cairn diff`.
   - **A suggestion is tested where one target is clearly closest.** For a link to `REQ-ACC-003` the two existing
     IDs are equally close and cairn may list either first, so the test links `REQ-ACC-011` instead.
24. **Anchors was the fourth area, and one of its requirements cannot have a requirement test yet.** Five requirement
   tests in `tests/requirements/test_anchors.py` cover [[REQ-ANC-001]] and [[REQ-ANC-002]]: a link in each kind of
   docstring, in a comment block above a decorated definition, in a comment at the top of the file, in a comment
   inside a nested function, and in a comment after code on a line. Each reads where the link attached from what
   `cairn show` prints for the requirement.
   [[REQ-ANC-004]], which anchors govern a line, is answered by [[src/cairn/graph.py::Graph.anchors_at]], and
   nothing calls that function: no command, and no feature of the editor ([[design/graph#anchors-at]]). So nothing a
   tester can run shows it, and it keeps its design test only (open question 19). Regions ([[REQ-ANC-003]]) are not
   built. No unit test changed: those of anchors were already design tests.
   **Corrected by the owner.** [[REQ-ANC-004]] can be shown today, through tracking. The owner's reading of it: inner
   anchors of the hierarchy do not override outer ones, and the rules of every enclosing anchor's links still apply.
   So a line anchored at three levels to three requirements, under a rule that makes a link suspect when
   implementing code changes, makes all three links suspect when it changes. Tried, and cairn does that; a change in
   a function beside the class leaves the class's and its method's links quiet. Two requirement tests in
   `tests/requirements/test_anchors.py` now show both. The agent had tied the requirement to the one function that
   lists a line's anchors, and stopped when nothing called it. What still shows nowhere is the order, innermost
   first. Asked whether the requirement should say "an inner anchor does not override an outer one", the owner left
   its text as it is.
25. **Fingerprints, the lock file and the rules were the fifth area.** 28 requirement tests in three files:
   `tests/requirements/test_what_counts_as_a_change.py` (9, [[REQ-FP-001]] to [[REQ-FP-004]]),
   `tests/requirements/test_lock_file.py` (6, [[REQ-LCK-001]] to [[REQ-LCK-003]]) and
   `tests/requirements/test_rule_table.py` (13, [[REQ-RUL-001]] to [[REQ-RUL-005]]). Every behavior was tried by hand
   in a scratch repository before its test was written. Choices in them:
   - **A fingerprint is tested by what a user sees of it.** Each test reviews a link, makes one edit and reads
     `cairn status`: nothing waits when the edit is not a change, and the link is suspect or warned when it is.
   - **The lock file and the snapshots are read as files**, with Python's TOML reader. The tests name the keys an
     entry has and compare a snapshot with the text of its node; they pin no fingerprint value.
   - **Which end is upstream is read from `cairn.lock`**, which names both ends of every link.
   - **A test file may name a group of steps it repeats** (`review_every_link`), added to
     [[testing#requirement-tests]]; for the owner to check.
   - **Every edit step was checked to change its file**, by a script that ran each requirement test and compared
     each file before and after: 35 edits, none of them empty. A test that an edit "is not a change" would otherwise
     pass when its edit had failed to apply.

   Not built, so not tested: `tested-by` in a fingerprint ([[REQ-FP-005]]), principles in the lock file
   ([[REQ-LCK-004]]) and the `relies-on` row of [[REQ-RUL-003]], all slice 2c. Not tested because cairn does not do
   it: [[REQ-LCK-003]] says the snapshots are committed, which is for whoever commits. Two internal tests have new
   reasons; ten still wait for a requirement test, in clearance, link-set events and queries. Three things the
   tests found are open questions 20 to 22.
26. **Link-set events and clearance were the sixth area.** 29 requirement tests in two files:
   `tests/requirements/test_link_set_events.py` (10, [[REQ-LST-001]] to [[REQ-LST-004]]) and
   `tests/requirements/test_clearance_and_review.py` (19, [[REQ-CLR-001]] to [[REQ-CLR-009]]). Every behavior was
   tried by hand first. They cover a link that is added, removed or moved; a withdrawal from the command line; the
   kinds of clearance; a reason that is too short; deferred and stale clearances; the actor, given with `--by` or by
   the environment; clearing a whole cause; accepting, with a note, and rejecting; and what `cairn review` shows.
   - **`tests/requirements/test_tracking_cli.py` is gone.** Its three tests predated the layout, and each of their
     claims is made by a test in the new files.
   - **The "relation changed" event is not tested, because it cannot happen** (open question 23).
   - **Five internal tests of the tracking functions have new reasons**; two still wait for a requirement test, of
     `cairn impact` and `cairn status`, in the queries area.
   - **The tests do not pin the words "it is needs clearance"**, which is how cairn refuses to accept a link that
     needs a clearance; they check for "is not ready for review" (open question 26).
27. **The refusal to review a link that is not ready says what the link waits for.** It read "is not ready for
   review: it is needs clearance", the name of a state put into a sentence. Now: "it needs a clearance first", "its
   clearance is stale, so it needs a new one" or "it is deferred" ([[src/cairn/tracking.py::_not_ready]]). The
   owner asked for the fix (open question 26). The requirement tests now check the whole sentence, and one design
   test's pattern followed the words; its claim is unchanged.
28. **The `cairn` helper of the tests reports an argument error as the exit code it is.** `main()` stops by raising
   `SystemExit` when the argument parser refuses the command line; the helper returns that code, as the executable
   would exit with it.
29. **The `explains:` field of [[design/tracking#clearance]] is on one line again.** It had been wrapped over two
   lines when [[REQ-CLR-008]] and [[REQ-CLR-009]] were added, to keep within 120 columns. Only the first line of a
   field is the field, so the second line was prose, and [[REQ-CLR-009]] was referred to by the section, not
   explained by it. Found when [[REQ-CLR-010]], added to that second line, showed no design section. The line is
   now long, as the field of [[design/graph#relations]] is. `cairn check` says nothing about a field wrapped this
   way (open question 27).
30. **Queries were the seventh area.** 22 requirement tests: 7 in the new
   `tests/requirements/test_impact_and_status.py` ([[REQ-QRY-011]], [[REQ-QRY-012]]), 13 in
   `tests/requirements/test_diff_command.py` ([[REQ-QRY-020]], [[REQ-QRY-021]]), and two added to
   `tests/requirements/test_kinds_of_test.py` ([[REQ-QRY-016]], [[REQ-QRY-018]]). Every behavior was tried by hand
   first. They cover `cairn impact` on a requirement, on implementing code, on a node that no rule watches from its
   end, and with a rule from `cairn.toml`; `cairn status` with a suspect, a warned, an added and a removed link in
   their two states, with a cleared link, and with nothing waiting; `cairn diff` for requirements and tests that are
   added, removed or changed, pages that are added or removed, a doc section whose text changed, links that are
   added, removed or only written in another place, code and test bodies that are not compared, and a revision
   other than the last commit; and, in `cairn show`, a linked test with no docstring and a claim written over two
   lines.
   - **`test_diff_command.py` was rewritten, not added to.** It held one test from before the layout, whose claim
     was "`cairn diff HEAD` reports a requirement edited in the working tree since the last commit". The first test
     of the new file makes that claim and checks the whole output, where the old one looked for two lines in it.
   - **Not built, so not tested:** the `full` detail level of [[REQ-QRY-012]], which comes with the detail levels in
     slice 3 ([[plan]]).
   - **Not pinned:** that `cairn diff` lists a changed title, field or note. [[design/diff#why]] says it does, and
     open question 4 asks whether it should. The tests change a statement, a section's text and a claim.
   - **`delete_file` is a new shared helper** in `tests/support.py`, for the step that deletes a page.
   - **The last six internal tests that waited for a requirement test have reasons that name it**, in
     `tests/parts/test_diff.py`, `tests/parts/test_tracking.py` and `tests/parts/test_show.py`. No test points at
     [[plan#requirement-tests]] any more.
   - **Every built requirement but [[REQ-EDT-001]] now has a requirement test**, by a script over the graph: 78
     requirements are linked by code that implements them, and no test outside `tests/requirements/` links a
     requirement. [[REQ-EDT-001]] is tested through its refinements, in the editor's two files, which are the last to
     be converted to the layout.
   - **A trap is added to [[design/diff#traps]]**: a change inside a doc section is listed once for every section
     that holds it. It describes what `cairn diff` has done since slice 1b; whether it is meant is open question 28.
   - Open question 29 is the other thing the area showed.
31. **The editor was the last area: its two files are converted to the layout.**
   `tests/requirements/test_lsp.py` has 11 tests ([[REQ-EDT-007]] to [[REQ-EDT-011]]) and
   `tests/requirements/test_review_panel.py` has 13 ([[REQ-EDT-003]]). Each of the 18 tests they held keeps its
   claim, two of them saying more than before (the hover's, and completion's), and none checks less. Six tests are
   new. Every answer was taken from a real server first.
   - **An `Editor` says the steps in the editor's words.** `tests/lsp_client.py` gained `Editor`, on top of the
     `LspClient` that was there: `open`, `edit` (without saving), `save`, `go_to_definition`, `hover`,
     `find_references`, `complete`, `problems`, and `request` for the panel's own requests. Lines count from 1. The
     cursor is named by the text it is on ("on `[[REQ-ACC-001]]` in line 6"), and the `Editor` refuses a text that
     is not in the line exactly once. An answer comes back as a file and a line, or as the text a range covers, so a
     test says "one error, under `[[REQ-ACC-009]]` and nothing else" where it used to compare columns it had worked
     out. Whether this reads right is open question 31.
   - **`open_editor` is a fixture**, in a new `tests/conftest.py`, so that the server is shut down whether a test
     passes or fails. Each test starts its own server; the eight language-server tests used to share one.
   - **A file's problems are read once the server has caught up.** The `Editor` asks it a question with no effect
     and waits for the answer ([[design/editor#testing]]). The old tests counted how often diagnostics had been
     published for the file.
   - **`Editor.save` does what an editor does**: it opens the file if it is not open, changes its text, writes it and
     says it was saved. The old tests sent only the last message, for a file the editor had never opened.
   - **Six new tests, for words of the requirements that no requirement test showed.** Go to definition on a link to
     code. Find references on a link ([[REQ-EDT-010]] says "on a link, or on a node"). Completion of pages, sections
     and code nodes ([[REQ-EDT-007]]). And for the panel, whose requirement says it shows each clearance's reason and
     "records an accept or reject verdict": a clearance in the list, a rejection, and accepting a whole cause. Those
     three had no test of any kind: `cairn/acceptCause`, `cairn/reject` when it succeeds, and the clearance in the
     list.
   - **What the converted tests check that the old ones did not:** the whole text of a hover, with the target's kind
     and links; the file of each reference, not only its line; the title beside each completion; the whole of each
     end on a link's page; every line of a diff; and `cairn.lock` after accepting.
   - **The tests no longer read cairn's own modules.** `cairn.lock` is read as a file, and the fingerprint of the
     reviewed version is taken from the panel's list, as the extension takes it. Two tests called `read_lock`.
   - **[[REQ-EDT-002]] keeps the one test that links it**, though that test runs the server and not the extension
     (open question 30).
   - With this, every area of [[plan#requirement-tests]] is done.
32. **[[design/tracking]] explains `status`, `impact` and stale clearances** (open question 29, at the owner's
   word). New sections [[design/tracking#status]] and [[design/tracking#impact]] explain [[REQ-QRY-012]] and
   [[REQ-QRY-011]], one section each so that each link is reviewed on its own, and a paragraph in
   [[design/tracking#clearance]] explains [[REQ-CLR-007]]. They describe what cairn does; no code changed. Every
   statement in them was checked against the code or tried in a scratch repository.
   - **The owner's yes was to the sections on `status` and `impact`.** The agent took it to cover the third
     requirement of the same question, [[REQ-CLR-007]], and said so in its reply. The paragraph can be struck.
   - **What the sections record that was written nowhere:** `status` exits with 0 whether or not anything waits, and
     does not print a clearance's kind or reason; `impact` refuses an unknown ID without suggesting close ones, and
     stops on a `cairn.lock` it cannot read although it uses nothing from it.
   - **`impact` names a node's own links only**, which is less than a change to the node disturbs when the node is
     inside others. Tried twice. With a rule that makes code changes suspect, `cairn impact` on a method named one
     link, and changing a line of the method made three suspect: the method's, its class's and its module's. And
     `cairn impact` on a doc section inside another named none, while changing its text made the link of the
     section around it suspect. Recorded in the section and as a trap; whether it is meant is open question 32.
   - **A slip fixed in the lock file's example** ([[design/tracking#lock-file]]). It showed a key
     `cleared_at_fingerprint`, from before the code was written. Cairn writes `cause_fingerprint`, and `cleared_at`
     for the date.
   - **The story** ([[design/tracking#story]]) points at the two sections where it named the two requirements.

## Changes

- Removed: `docs/decisions.md`.
- New: [[design/queries]], [[traces/check]], [[traces/show]], [[traces/diff]], [[traces/hover]], [[traces/review]],
  [[guide/links]], [[guide/config]], [[guide/commands]], [[guide/editor]], [[how-to/add-a-requirement]],
  [[how-to/review-a-branch]], [[how-to/add-a-language-adapter]], this page.
- Moved: `docs/requirements.md` to [[guide/requirements]].
- Reshaped: [[design/reading]], [[design/graph]], [[design/python]], [[design/diff]], [[design/editor]],
  [[design/tracking]].
- [[approach]], [[architecture]] (new sections, layout, the Show row now says slice 3), [[plan]], [[testing]],
  [[style]], [[spec/index]], [[spec/use]] (re-pointed notes), `AGENTS.md`, `README.md`, the older change pages
  (re-pointed links).
- Code: [[src/cairn/adapters/python.py]] (`claim_of`, `internal_reason_of`), [[src/cairn/model.py]] (two node
  fields), [[src/cairn/graph.py]] (unlinked tests), [[src/cairn/show.py]] (claims); docstrings in
  [[src/cairn/lock.py]], [[src/cairn/markdown.py]], [[src/cairn/navigation.py]], [[src/cairn/report.py]],
  [[src/cairn/review_requests.py]], [[src/cairn/rules.py]], [[src/cairn/tracking.py]].
- `pyproject.toml`: ruff `D` with the Google convention, tests excluded.
- Two slips fixed afterwards: [[testing]] linked [[approach#tests]] twice in its first paragraph, and the slice 5 row
  of [[plan]] still listed the review panel, which moved to slice 2b ([[plan#order]]).
- Tests: `tests/test_cli.py`, `tests/test_config.py`, `tests/test_graph.py`, `tests/test_links.py`,
  `tests/test_markdown.py`, `tests/test_python_adapter.py`, `tests/test_repository.py`, `tests/test_show.py`
  reworked; new tests for claims, internal marks, the unlinked-test error and claims in `cairn show`.
- Withdrawn requirements: [[src/cairn/model.py]] (`Node.withdrawn`), [[src/cairn/markdown.py]] (the field),
  [[src/cairn/graph.py]] (the warning), [[src/cairn/lock.py]] (`Withdrawal`, `[[withdrawn]]` entries),
  [[src/cairn/tracking.py]] (the withdrawn item, accepting it, `find_withdrawal`), [[src/cairn/report.py]],
  [[src/cairn/review_requests.py]], [[src/cairn/cli.py]], the VS Code extension (`review.ts`, `detail.ts`; still
  0.2.0); [[spec/use]] migrated; [[design/tracking#withdrawn]], [[design/reading#fields]],
  [[guide/requirements#withdrawing]], [[spec/index]], [[how-to/add-a-requirement]]. Tests in
  `tests/test_markdown.py`, `tests/test_graph.py`, `tests/test_lock.py`, `tests/test_tracking.py`,
  `tests/test_review_panel.py`.
- When cairn cannot run: new [[spec/commands]] ([[REQ-CMD-001]]), [[spec/index]], [[design/graph#commands]] (exit
  codes), [[plan]], the docstrings of [[src/cairn/cli.py::main]] and [[src/cairn/cli.py::_tracking]]; tests in
  `tests/test_repository.py`, `tests/test_cli.py`, `tests/test_diff.py` re-linked, and one new in
  `tests/test_tracking_cli.py`. Then separated from [[REQ-SRC-001]]: [[spec/sources]], [[design/reading#config]],
  the docstrings of [[src/cairn/config.py::find_root]] and [[src/cairn/config.py::load_config]], and four tests
  re-linked in `tests/test_config.py` and `tests/test_cli.py`.
- The panel's list follows the disk: [[src/cairn/lsp.py]] (the list request rebuilds), `editors/vscode/src/extension.ts`
  (a workspace watcher), [[design/editor#review-panel]]; a new test in `tests/test_review_panel.py`, which fails
  without the server change.
- Three kinds of test: [[approach#kinds]], [[testing]] (rewritten), [[spec/links]] ([[REQ-LNK-014]], [[REQ-LNK-019]],
  [[REQ-LNK-021]]), [[spec/queries]] ([[REQ-QRY-016]]), [[plan#requirement-tests]], [[plan#deferred]],
  [[guide/links#tests]], [[guide/requirements]], [[how-to/add-a-requirement]], [[how-to/add-a-language-adapter]],
  [[style#tests]], `AGENTS.md`, [[design/python#design-lines]], [[design/graph#tests]], [[design/tracking#traps]] and
  the testing section of every design page. Code: [[src/cairn/adapters/python.py]] (`Design:` lines in test
  docstrings), [[src/cairn/graph.py]] (the check accepts a named design section), `editors/vscode/src/detail.ts`
  (the question), `pyproject.toml` (where pytest and mypy find the helpers). Tests: every test file moved to
  `tests/requirements/` or `tests/parts/`; 143 tests re-linked; new `tests/requirements/test_sources.py`,
  `test_commands.py` and `test_kinds_of_test.py`; `cairn` and `Result` in `tests/support.py`; two design tests added
  to `tests/parts/test_python_adapter.py`. Removed: `docs/proposals/test-levels.md`.
- Requirement tests of the format: new `tests/requirements/test_format.py` (23 tests); `set_git_identity` in
  `tests/support.py`; two reasons in `tests/parts/test_markdown.py`; [[plan#requirement-tests]], [[testing]] and the
  testing section of [[design/reading]].
- [[spec/format]] ([[REQ-FMT-008]] reworded, intent change 17). Also the relation table of [[guide/links#relations]],
  which still said a `Design:` line is read in a module's docstring only (intent change 16 added tests).
- Requirement tests of links: new `tests/requirements/test_link_targets.py` and `test_link_relations.py` (33 tests);
  five tests removed from `tests/requirements/test_cli.py`; eleven reasons in `tests/parts/test_graph.py` and
  `tests/parts/test_show.py`; [[plan#requirement-tests]], [[testing#layout]] and the testing section of
  [[design/graph]].
- `show` ([[REQ-QRY-022]], intent change 18): [[spec/queries]], [[plan]] (slice 1's row), [[design/graph#commands]];
  the docstrings of [[src/cairn/show.py::describe]], [[src/cairn/show.py::subject_of]] and
  [[src/cairn/cli.py::_show]]; new `tests/requirements/test_show_command.py` (5 tests, one of them moved from
  `test_link_targets.py`); one reason in `tests/parts/test_show.py`.
- Requirement tests of anchors: new `tests/requirements/test_anchors.py` (5 tests); [[plan#requirement-tests]],
  [[testing#layout]], [[design/graph#anchors-at]] and the testing section of [[design/python]]. Then two more tests,
  of [[REQ-ANC-004]], and the same pages corrected (decision 24).
- Requirement tests of fingerprints, the lock file and the rules: new `test_what_counts_as_a_change.py`,
  `test_lock_file.py` and `test_rule_table.py` in `tests/requirements/` (28 tests); `read_file` in
  `tests/support.py`; two reasons in `tests/parts/test_rules.py` and `tests/parts/test_tracking.py`;
  [[plan#requirement-tests]], [[testing#requirement-tests]], [[testing#layout]] and the testing section of
  [[design/tracking]].
- [[REQ-FP-004]] reworded (intent change 19): [[spec/tracking]], [[design/tracking#fingerprints]], [[plan#deferred]],
  the docstring of [[src/cairn/adapters/python.py::_code_content]]; a unit test renamed to
  `test_changing_whitespace_or_comments_keeps_a_code_fingerprint`, and with it the example in
  [[testing#design-tests]] and the one in [[style#tests]].
- Requirement tests of link-set events and clearance: new `test_link_set_events.py` and
  `test_clearance_and_review.py` in `tests/requirements/` (29 tests); `tests/requirements/test_tracking_cli.py`
  removed; five reasons in `tests/parts/test_tracking.py`; [[plan#requirement-tests]], [[testing#layout]] and the
  testing section of [[design/tracking]].
- The owner's answers to open questions 24 to 26 (intent changes 20 and 21, decisions 27 and 28): [[spec/commands]],
  [[spec/tracking]] ([[REQ-CLR-004]] reworded, [[REQ-CLR-010]] new), [[design/tracking#clearance]],
  [[design/graph#commands]], [[guide/commands]]; [[src/cairn/tracking.py]] (the refusal's words), the docstrings of
  [[src/cairn/cli.py::_items_to_accept]] and [[src/cairn/review_requests.py::accept_cause]]; `cairn` in
  `tests/support.py`; three requirement tests added or rewritten in `tests/requirements/test_commands.py` and
  `tests/requirements/test_clearance_and_review.py`.
- Requirement tests of the queries: new `tests/requirements/test_impact_and_status.py` (7 tests);
  `tests/requirements/test_diff_command.py` rewritten in the layout (13 tests, where it had one); two tests added to
  `tests/requirements/test_kinds_of_test.py`; `delete_file` in `tests/support.py`; six reasons in
  `tests/parts/test_diff.py`, `tests/parts/test_tracking.py` and `tests/parts/test_show.py`;
  [[plan#requirement-tests]], [[testing#requirement-tests]], [[testing#layout]], the testing sections of
  [[design/diff]] and [[design/tracking]], and a trap in [[design/diff#traps]].
- Requirement tests of the editor: `tests/requirements/test_lsp.py` (11 tests) and
  `tests/requirements/test_review_panel.py` (13 tests) rewritten in the layout; `Editor` and the values it answers
  with in `tests/lsp_client.py`, where `LspClient` lost the two methods that counted publications; new
  `tests/conftest.py` (the `open_editor` fixture); [[plan#requirement-tests]], [[testing#requirement-tests]],
  [[testing#layout]] and the testing section of [[design/editor]].
- Design sections for `status`, `impact` and stale clearances (decision 32): [[design/tracking]] only. Two new
  sections, a paragraph and one more requirement in the field of [[design/tracking#clearance]], a trap, the story's
  pointers, and the lock file's example.
- License, at the owner's request: Apache License 2.0. New `LICENSE` (the text from apache.org, unchanged), the
  `license` and `license-files` fields in `pyproject.toml`, and a section in `README.md`.

## Verification

- `uv run --no-sync ruff format`, `ruff check`, `mypy` (strict, 39 files): clean.
- `uv run --no-sync pytest`: 165 passed (123 before the branch).
- `uv run --no-sync cairn check`: 0 errors, 0 warnings.
- After withdrawn requirements: ruff format, ruff check and mypy clean; pytest 178 passed; `cairn check` 0 errors,
  0 warnings; `cairn status` shows the five withdrawals, [[REQ-USE-004]] folding its two reviewed links. The extension
  compiles and packages; it was not tried in VS Code.
- After separating [[REQ-SRC-001]] and [[REQ-CMD-001]]: ruff, mypy clean; pytest 180 passed; `cairn check` 0 errors,
  0 warnings. The five links of [[REQ-SRC-001]] it made suspect are cleared by Claude Code, ready for review.
- After the panel fix: pytest 180 passed; the extension compiles and packages, not tried in VS Code.
- After [[REQ-CMD-001]]: ruff format, ruff check and mypy clean; pytest 179 passed; `cairn check` 0 errors,
  0 warnings.
- After the three kinds of test: `uv run --no-sync` ruff format, ruff check and mypy (43 files) clean; pytest 210
  passed; `cairn check` 0 errors, 0 warnings. A script over the graph found no test in `tests/parts/` that links a
  requirement, and counted the kinds (59, 82, 65) and the requirements with and without a requirement test (29, 48).
  The extension compiles and packages; it was not tried in VS Code. An earlier run of this change was cut off after it
  had moved the test files and changed the adapter and the check; this run continued from the working tree, and
  everything in this entry was run at the end. The five reviewed `tests` links of [[REQ-SRC-001]] and [[REQ-SRC-002]]
  that the requirement tests replaced are cleared as intended by Claude Code, ready for review.
- After the requirement tests of the format: `uv run --no-sync` ruff format, ruff check and mypy (44 files) clean;
  pytest 233 passed; `cairn check` 0 errors, 0 warnings. No reviewed link was disturbed.
- After rewording [[REQ-FMT-008]]: the same four checks and `cairn check` again, with the same results. Its links had
  not been reviewed yet, so none became suspect.
- After the requirement tests of links: `uv run --no-sync` ruff format, ruff check and mypy (46 files) clean; pytest
  261 passed; `cairn check` 0 errors, 0 warnings. No reviewed link was disturbed.
- After [[REQ-QRY-022]]: the same four checks clean; pytest 265 passed; `cairn check` 0 errors, 0 warnings;
  `cairn show REQ-QRY-022` lists its design section, the three functions that implement it and its five tests with
  their claims. No reviewed link was disturbed.
- After the requirement tests of anchors: the same four checks clean (mypy 48 files); pytest 270 passed;
  `cairn check` 0 errors, 0 warnings. No reviewed link was disturbed.
- After the two tests of [[REQ-ANC-004]]: the same four checks clean; pytest 272 passed; `cairn check` 0 errors,
  0 warnings. Tried first by hand in a scratch repository: three suspect links after a change inside the method, two
  after a change in the other function, and three warned links under the default rules.
- After the requirement tests of fingerprints, the lock file and the rules: the same four checks clean (mypy 51
  files); pytest 300 passed; `cairn check` 0 errors, 0 warnings. No reviewed link was disturbed.
- After rewording [[REQ-FP-004]]: the same four checks clean; pytest 300 passed; `cairn check` 0 errors, 0 warnings.
  Its links had not been reviewed yet, so none became suspect.
- After the requirement tests of link-set events and clearance: the same four checks clean (mypy 52 files); pytest
  326 passed; `cairn check` 0 errors, 0 warnings. The script that checks every edit step ran again: no edit was
  empty. No reviewed link was disturbed.
- After the owner's answers to open questions 23 to 26: the same four checks clean; pytest 328 passed; `cairn check`
  0 errors, 0 warnings. Eleven ways of rewriting a reviewed link's relation with braces were tried in scratch
  repositories; none gave a relation changed event (open question 23).
- After the requirement tests of the queries: the same four checks clean (mypy 53 files); pytest 349 passed;
  `cairn check` 0 errors, 0 warnings. The script that checks every edit step ran again over 178 requirement tests: 80
  edits, none empty. A script over the graph counted 78 requirements with code that implements them, of which only
  [[REQ-EDT-001]] has no requirement test, and found no test outside `tests/requirements/` that links a requirement.
  `cairn status` lists nothing that needs a clearance: no reviewed link was disturbed.
- After the editor's requirement tests: the same four checks clean (mypy 54 files); pytest 355 passed; `cairn check`
  0 errors, 0 warnings. The five tests that depend on when the server publishes or lists were run four more times
  and passed each time. The script that checks every edit step ran over 202 requirement tests, the editor's
  included: 85 edits, none empty. The script over the graph gave the same counts as before. `cairn status` lists
  nothing that needs a clearance: no reviewed link was disturbed. The VS Code extension was not touched, and was
  not tried.
- After the design sections of decision 32: `uv run --no-sync cairn check` reports 0 errors and 0 warnings, with
  three more tracked links. `cairn show` lists a design section under [[REQ-QRY-011]], [[REQ-QRY-012]] and
  [[REQ-CLR-007]], and the script over the graph finds no built requirement without one. `cairn status` lists the
  three new links as added and nothing that needs a clearance. The test that runs `cairn check` on this repository
  passed. The rest of the tests, ruff and mypy were not rerun: no code and no test changed.
- A script over `tests/test_*.py` found no test whose docstring is missing, starts with `Tests`, or neither links a
  requirement nor says `Internal:`.
- `--no-sync` because plain `uv run` tried to reinstall cairn while `cairn.exe` was locked, probably by a running
  `cairn lsp`. Nothing in the dependencies changed.
- Not checked: how the new pages render in MkDocs (no site yet, slice 4).

## Open questions

1. Is the wording of [[approach#layers]] (intent change 1) what you meant?
2. The split of [[REQ-EDT-001]], proposed with this page: accept it as drafted in [[guide/requirements#example]]?
   **Answered:** yes (intent change 6).
4. [[REQ-QRY-020]] says "changed", where you said "fingerprints have changed". `cairn diff` compares more than a
   fingerprint covers (titles, fields, notes), and the requirement follows the code. Should it compare fingerprints
   instead, so a renamed heading or an edited note is not listed?
5. `docs_root` in `cairn.toml` is in no requirement. Should it get a refinement of [[REQ-SRC-001]] like the source
   fields (what it accepts, that it defaults to `docs`, what is refused)? Today a `docs_root` that does not exist is
   accepted silently.
3. Tests written in slices 1b and 2 already had claims and were not split further. Some check more than one thing
   (`test_hover_shows_the_target_and_its_links_from_its_own_side`, several in `tests/test_tracking.py`). Split them
   now, or during your review?
6. The code knows a requirement field `test`, which no requirement names; [[REQ-FMT-002]] has `tested-by`. Is `test`
   a slip for `tested-by`, to be fixed when slice 2c teaches the code the newer keys?
7. `cairn status` counts a withdrawal as one of the "links" that wait, though it is a requirement. Good enough, or
   should the summary say "items"?
8. Can a unit test show that a requirement holds? Raised by the owner after [[REQ-SRC-001]] and [[REQ-CMD-001]] were
   separated: the tests moved between them call `load_config` and `list_files` directly, never the command line.
   `docs/proposals/test-levels.md` was a draft answer: requirement tests run cairn through its interfaces and link
   requirements; design tests check one part and link its design section; 55 of the 75 tested requirements would then
   show as having no requirement test. Nothing has been changed to follow it. Until it is decided, the library-level
   tests moved to [[REQ-CMD-001]] in intent change 15 stay where they are.
   **Answered:** no, it cannot; the proposal was accepted with changes (intent change 16), and its page removed.
9. Is the layout of a requirement test what you meant by a test that can be rendered into a protocol
   ([[testing#requirement-tests]])? Only the 32 tests in `test_sources.py`, `test_commands.py` and
   `test_kinds_of_test.py` follow it so far, so it is cheap to change now.
   **Answered:** yes; Format was done next in the same layout (decision 21).
10. 80 of the 143 unit tests became design tests (decision 15). Is that the right amount, and are they the right
   ones?
11. The 19 unit tests of the config now repeat what `tests/requirements/test_sources.py` shows through the command
   line. Keep them as internal tests, or delete them? The same question will come up in each area.
12. `cairn status` and `cairn review` print a link from a doc to the code it explains as "code explains doc", which
   reads backwards. It was so before; design tests add 82 such lines. Fix the wording as a change of its own?
13. Rendering requirement tests as a protocol is recorded as deferred ([[plan#deferred]]). Should it become a
   requirement, and in which slice?
14. [[REQ-FMT-008]] says a section's `explains:` line lists "the requirements, doc sections or code" it explains. Cairn
   refuses a section that explains a section (`explains: link cannot link a section to a section`), and both
   [[REQ-RUL-002]] and [[design/graph#relations]] give `explains` only between a doc and code or a requirement. Found
   while writing the Format tests, which test only the requirement and the code. Is "doc sections" a slip in
   [[REQ-FMT-008]], or something to build?
   **Answered:** a slip; the requirement is reworded (intent change 17).
15. The Format tests confirm open question 6: `test:` on a requirement is accepted as a known key, and the warning
   for an unknown key lists it among the known ones. The tests do not pin that list.
16. A `refines:` or `explains:` field with no link in it gets a warning, which [[design/reading#fields]] describes and
   no requirement asks for. Should [[REQ-FMT-002]] say so, or is it a detail to leave to the design page?
17. No requirement describes `cairn show`. [[plan#slice-1]] lists it as a deliverable ("one node and its links"), and
   [[REQ-QRY-016]] mentions it in passing, but what it prints for a node, and what it does with an ID that does not
   exist, are in no requirement. Two things follow. Most requirement tests read their results from what `cairn show`
   prints, so its format is pinned by tests of other requirements. And the test
   `test_show_with_an_unknown_id_suggests_close_ones` links [[REQ-LNK-004]], which is about `cairn check`; the
   nearest requirement in words is [[REQ-QRY-005]], which is about the queries of slice 3. Should `cairn show` get a
   requirement in [[spec/commands]], and that test link it?
   **Answered:** yes. Drafted as [[REQ-QRY-022]], in [[spec/queries]] (intent change 18); the wording waits for the
   owner's review.
18. [[REQ-ANC-002]] says a link that is in no docstring, above no definition and not at the top of the file attaches
   to "the innermost region or symbol that encloses it". It does not say what happens when no symbol encloses it,
   such as a comment between two functions with an empty line after it. Cairn attaches that link to the module,
   which is what [[design/python#attachment]] says and what [[REQ-ANC-004]] suggests. Should rule 3 end with "or the
   module"? No requirement test pins this case yet.
19. [[REQ-ANC-004]] is listed as built in slice 1 ([[plan]]), and the function that answers it is called by nothing.
   Leave it as built, with a design test and no requirement test until `brief` or the editor uses it, or move it in
   the plan to the slice that first makes it visible?
   **Answered:** neither. It is visible now, through tracking, and has two requirement tests (decision 24, as
   corrected by the owner).
20. [[REQ-FP-004]] says that reformatting code leaves its fingerprint unchanged. That holds for whitespace, line
   breaks and comments, which is what the requirement tests show. It does not hold for three other things a
   formatter such as `ruff format` does: adding a trailing comma, changing the quotes of a string, and adding or
   removing redundant brackets. Each changes the tokens, so each changes the fingerprint, and a link from that code
   becomes warned. Should the requirement say "whitespace and comments" instead of "reformatting", or should the
   fingerprint ignore those three as well?
   **Answered:** reword the requirement (intent change 19).
21. A `[[rule]]` for one end of `tests` replaces the default for both ends. The default for `tests` is one row that
   watches both, and a rule replaces every default row that shares an end with it. So `tests`, `downstream`, `none`
   also stops a changed requirement from making its tests' links suspect. [[guide/config#rules]] says a rule
   replaces the default "for one relation and the ends it names", and [[REQ-RUL-001]] says only that `cairn.toml` can
   replace any default rule. Is the behavior meant? The requirement tests do not pin it: they replace one end of
   `implements`, whose two ends are separate rows, and both ends of `tests`.
22. A `[[rule]]` that names a relation, an end or a level cairn does not know stops cairn with exit code 2.
   [[guide/config#errors]] says so, and no requirement does: [[REQ-RUL-001]] does not say what happens to such a
   rule, and the list in [[REQ-CMD-001]] names sources and not rules. Should one of them say it? An internal test
   pins the behavior meanwhile.
23. [[REQ-LST-001]] names three events: added, removed and **relation changed**, and [[REQ-CLR-001]] lets a
   "relation changed link" be cleared as `intended`. No such event can happen today: a link is two nodes and a
   relation, and no two nodes can be joined by two different relations (code and a requirement by `implements` or
   by `tests`, depending on whether the code is a test; a doc and anything by `explains`; two requirements by
   `refines`). When a link's relation would change, one of its ends has changed too, and cairn reports a removed
   link and an added one. Keep the event in the requirements for relations to come, or take it out?
   **The owner asked** whether a relation written in braces makes it reachable. Tried, and it does not. A relation
   in braces must be one that can hold between the two kinds of node ([[REQ-LNK-008]]), and for any two nodes only
   one relation can. Eleven rewrites of reviewed links were tried: code that `implements` marked `{tests}`,
   `{explains}` and `{refines}`; a test marked `{implements}` and `{explains}`; a doc's `explains:` replaced by
   `{refines}`, `{implements}` and `{tests}`; a `refines:` replaced by `{explains}` and `{implements}`; and a
   `refines` link written from its other end. `cairn check` refused the first ten as relations that cannot hold,
   and the reviewed link was then reported as removed. The last gave one removed link and one added, since its ends
   had swapped. The question is still open.
   **Corrected by the agent, after the owner said to take the event out.** The agent had told the owner that
   `relies-on` in slice 2c would not make the event reachable. That was wrong, and [[design/tracking#as-built]] had
   said so all along: "A relation changed event cannot happen yet ... It will matter once `relies-on` exists (slice
   2c)." The case: today a requirement can refine one of a read-only source, which is the example
   [[REQ-SRC-005]] gives. When slice 2c lets that source be declared foreign, `refines` to it becomes an error
   ([[REQ-SRC-006]]) and the dependency is written as `relies-on` ([[REQ-LNK-012]]): the same two requirements,
   the same upstream end, another relation. The agent had raised this question without reading the design page's
   note. Nothing was taken out; the owner's answer was given on wrong information and is asked for again.
   **Answered:** keep it. The event stays in [[REQ-LST-001]] and [[REQ-CLR-001]], and its requirement test is
   written in slice 2c, when a tester can produce it ([[plan#requirement-tests]]).
24. A mistake in the arguments, such as `cairn reject` without `--note` or `cairn clear --kind` with a kind cairn
   does not know, ends with exit code 2: Python's argument parser exits that way. [[REQ-CMD-001]] says cairn uses
   code 2 for nothing but a command that cannot run, and its list of cases does not name the arguments. Add "the
   arguments cannot be understood" to that list, or give such mistakes another code?
   **Answered:** match the usual convention, which is exit code 2; the requirement's list now names the case
   (intent change 20).
25. Two things `cairn` does in review that no requirement says. `cairn accept --cause` accepts every link under a
   cause that is ready; [[REQ-CLR-009]] gives `--cause` to `clear` only. And `cairn reject` needs a note, while
   [[REQ-CLR-004]] calls the note optional for both verdicts. Should the requirements say them?
   **Answered:** yes. New [[REQ-CLR-010]], and [[REQ-CLR-004]] reworded (intent change 21).
26. A link that needs a clearance is refused for review with "is not ready for review: it is needs clearance". The
   state's name is put into a sentence it does not fit. Reword the message?
   **Answered:** yes, fixed (decision 27).
27. A field that is wrapped onto a second line loses the links on that line: they become prose, and so plain
   references, with no warning (decision 29). Should `cairn check` warn when the line right under a `refines:` or
   `explains:` field holds only links, or should a field be allowed to run over several lines?
28. `cairn diff` lists a change inside a doc section once for every section that holds it. A doc section's body runs
   to the next heading of the same or a higher level ([[REQ-FMT-007]]), so the section a page's own heading makes
   holds every other section of the page. One changed line in a `###` section of a design page is listed three times,
   with the same lines each time. [[REQ-QRY-020]] says only that changed doc sections are listed. Is that meant, or
   should a change be listed under the innermost section alone? It is recorded as a trap in [[design/diff#traps]],
   and the requirement tests do not pin it.
29. Three built requirements have no design section that explains them: [[REQ-QRY-011]] (`impact`), [[REQ-QRY-012]]
   (`status`) and [[REQ-CLR-007]] (a stale clearance). [[design/tracking#story]] refers to the first two and
   [[design/tracking#as-built]] names the commands, but no section has any of the three in its `explains:` field, so
   `cairn show` lists no design section under them. Found by the script of decision 30. Should [[design/tracking]]
   get a section on what `status` and `impact` list, and should [[design/tracking#clearance]] explain
   [[REQ-CLR-007]]?
   **Answered:** yes, write it. Done in decision 32: [[design/tracking#status]], [[design/tracking#impact]], and a
   paragraph on stale clearances in [[design/tracking#clearance]].
30. No test runs the VS Code extension. [[REQ-EDT-002]] says the extension starts the language server and passes its
   features on, with no link logic of its own. The one test that links it,
   `test_go_to_definition_opens_the_line_the_target_is_defined_on`, runs the server with what VS Code announces; by
   the rule of intent change 16 it shows [[REQ-EDT-008]] and not [[REQ-EDT-002]]. The link is left as it was. Take
   it off, and give [[REQ-EDT-002]] a `tested-by:` field once slice 2c builds one ([[REQ-FMT-010]]), since trying the
   extension by hand is how it is checked today? The same goes for part of [[REQ-EDT-003]]: its tests show what the
   server gives the panel and that a verdict is recorded; the grouping by cause and the layout are TypeScript
   ([[design/editor#testing]]).
31. Do the editor's requirement tests read as a protocol a tester could follow ([[testing#requirement-tests]])? A
   step is `editor.go_to_definition("docs/design.md", line=6, on="[[REQ-ACC-001]]")`: what a person does, with the
   request it becomes kept in `tests/lsp_client.py`. The panel's steps name cairn's own requests (`cairn/accept`),
   because the panel's buttons are TypeScript that no test presses. The other way would be to write the protocol's
   messages out in every test.
32. `cairn impact` names the links of the node it is given, and a change to a node disturbs more than that when the
   node is inside others. A method's change also changes the fingerprint of its class and of its module, and a doc
   section's that of every section that holds it, so their links become suspect or warned as well
   ([[REQ-ANC-004]], [[design/graph#anchors-at]]). [[REQ-QRY-011]] says `impact` "returns the links that would
   become suspect or warned if that node changed". Both cases were tried in scratch repositories (decision 32).
   Should `impact` also list the links of the anchors and sections around the node, or should the requirement say
   "the node's own links"? The requirement tests of `impact` use nodes with nothing linked around them, so they hold
   either way.
