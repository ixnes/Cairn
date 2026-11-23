# Docs restructure and test rework

## Summary

Step 4 of [[plan#order]], before the owner's systematic review. The decisions page is gone: each entry now lives where
a reader looks for it, mostly in the design pages, which now share one shape (the story, how the code meets its
requirements, why it is built this way, traps, testing). New doc layers: `docs/traces/` follows a command through
the code hop by hop, `docs/guide/` says how to use cairn, and `docs/how-to/` gives recipes for common tasks. Ruff now
checks docstrings on public code. Every test now starts with its claim in a paragraph of its own, makes one claim, and
links a requirement or is marked `Internal:`. `cairn check` enforces that ([[REQ-LNK-014]], [[REQ-LNK-015]]), and
`cairn show` prints each linked test's claim ([[REQ-QRY-016]], [[REQ-QRY-018]]).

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

## Verification

- `uv run --no-sync ruff format`, `ruff check`, `mypy` (strict, 39 files): clean.
- `uv run --no-sync pytest`: 165 passed (123 before the branch).
- `uv run --no-sync cairn check`: 0 errors, 0 warnings.
- After withdrawn requirements: ruff format, ruff check and mypy clean; pytest 178 passed; `cairn check` 0 errors,
  0 warnings; `cairn status` shows the five withdrawals, [[REQ-USE-004]] folding its two reviewed links. The extension
  compiles and packages; it was not tried in VS Code.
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
