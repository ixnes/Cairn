# Slice 0: spec and skeleton

## Summary

Sets up the repository and writes down, before any code, what cairn must do and why: the decisions from the design
conversation, the spec as items in cairn's own format, the architecture, the slice plan, cairn's own `cairn.toml`, and
`AGENTS.md`. The uv project is created with a placeholder entry point. Nothing is implemented.

## Intent changes

None to existing intent; this slice creates it. Every item in [[spec/index]] is new and needs the owner's reading, in
particular [[REQ-USE-002]] (what cairn's outputs are not).

## Decisions

The decisions from the design conversation are in `docs/decisions.md` (1 to 22). These were made while writing this slice
and were not discussed:

1. **Rules use upstream and downstream, not the written source and target** ([[REQ-RUL-002]]). The same relation can
   be written from either end (`Design:` in code, `explains:` in a doc), so a rule keyed on where the link was written
   would behave differently for the same link. Which end is upstream is fixed by the kinds of node it joins. For
   `explains`: a doc section is upstream of code, and an item is upstream of the doc section that explains it.
2. **`explains:` is a doc section field, not an item field** ([[REQ-FMT-002]], [[REQ-FMT-008]]). The first draft put
   `explains: [[decisions#…]]` on spec items, which reads backwards: the decision explains the item. The links were
   moved to the decision headings.
3. **Regions are marked with `§` comments** ([[REQ-ANC-003]]), in any language.
4. **Rules for attaching a link to a symbol** ([[REQ-ANC-002]]): the docstring, or the comment block directly above the
   definition, decorators included; otherwise the module header; otherwise the innermost enclosing anchor.
5. **Python tests are pytest's default** ([[REQ-LNK-009]]): `test*` functions and methods in `test_*.py` or `*_test.py`.
   Other frameworks remain deferred.
6. **An explicit relation that cannot hold is an error** ([[REQ-LNK-008]]), for example an item that `tests` something.
7. **Same-page anchors** are written `[[#anchor]]` ([[REQ-LNK-002]]).
8. **Item IDs are never reused**; a withdrawn item stays with the statement "Withdrawn." ([[spec/index]]).
9. **Spec IDs are `REQ-<AREA>-<NNN>`**, one area per page or part of a page.
10. **The read-only check compares against the last recorded import** ([[REQ-SRC-003]]). How an import is recorded is
    left to the suspects slice.
11. **Slice 1 reads every file on every run**; the index cache waits until queries need the speed ([[plan#slice-1]]).
12. **Links inside Markdown code spans and code blocks are ignored** ([[REQ-LNK-011]]), so docs can show link syntax.
    Found by the hand check in Verification: the only two "broken" links were examples in backticks.
13. **Eval corpora are public open-source projects**: attrs, packaging and pydantic, pinned in `evals/corpora.toml`
    ([[design/queries#evals]]). They replace a private project, so runs are reproducible and nothing private is in
    the repository. Chosen because they are Python, already cross-reference code from their docs, and cover small,
    spec-driven and large.
14. **Evals are deferred** (owner's decision; [[design/queries#evals]], [[plan#evals]]). Reverses part of 13: converting the
    corpora's cross-references would give only doc-to-code references, which cannot test items, `tests` links or
    suspects. A fair eval needs a linking pass, tasks replayed from real history, and three arms. It waits until cairn's
    own repository is a useful first corpus. The query slice keeps the queries, the MCP server and the query log;
    the eval harness moves to a "Later" row. `evals/corpora.toml` now lists candidates, packaging first.
15. **Suspects before queries** (owner's decision, answering open question 4; [[plan#slices]], [[plan]]). Slice 2
    is now suspects and slice 3 queries. The command registry ([[REQ-QRY-001]]) moves into the suspects slice, since
    `status`, `explain`, `clear` and `impact` are its first commands; the MCP server in the query slice exposes them as
    well. References to slice numbers in decisions 10 and 14 above, in [[design/tracking#clearance]] and in `cairn.toml` now
    name the slice instead of its number.
16. **Legible code is second only to the spec** (owner's decision; [[style#priority]]). The rules are in
    [[style]], `AGENTS.md` carries the priority as rule 3, and slice 1 sets up Ruff and a type checker to enforce what
    tools can. The specific rules in [[style]] (shape, names, types, comments, dependencies, tests) are my drafting of
    the priority and need the owner's reading.
17. **The editor inserts region markers** (owner's request; [[REQ-EDT-005]], new item). `§` is on few keyboards, so
    the VS Code extension offers a command and a `region` completion that write both markers. It is built with
    regions, in the breadth slice.
18. **Snapshot walkthrough before slice 2** (owner's request; [[plan#before-slice-2]]). The owner has not yet gone
    through the snapshot design, so the plan stops for it before suspects code is written.
19. **No external corpora** (owner's decision; [[design/queries#evals]], [[plan#evals]]). Reverses 13 and the corpus
    list in 14: `evals/corpora.toml` is removed. Projects that do not use cairn would have to be linked by us first,
    which measures our linking more than cairn. The eval will run on cairn's own repository once it has some size;
    external corpora wait until cairn is adopted in a project.

## Changes

- Repository: `git init`, uv package project `cairn` (Python 3.11+, entry point `cairn` prints that nothing is
  implemented), `.gitignore`.
- Docs: `docs/decisions.md`, [[spec/index]] and nine spec pages, [[architecture]], [[plan]], [[style]], this page.
- Config: `cairn.toml` with one editable source, `spec`.
- `AGENTS.md`, `README.md`.

## Verification

- Nothing to run: there is no code beyond the placeholder entry point.
- `uv sync` and `uv run cairn` work; the entry point prints its placeholder message.
- Links were checked with a throwaway script (not committed): every item ID, page and explicit anchor resolves. The
  two misses were syntax examples in backticks, which led to decision 12. The first run of `cairn check` in slice 1 is
  the real check.
- MkDocs rendering was not tried (no `mkdocs.yml` yet; the plugin is slice 4).

## Open questions

1. Is every spec item a statement you are willing to be held to? Items you disagree with should be changed now, while
   it is cheap.
2. Are decisions 1 to 13 above, made while writing, acceptable?
3. Default rule `implements` / downstream / `warn` ([[REQ-RUL-003]]): keep the warning on code changes, or set it to
   `none` until the warning tier is designed?
4. ~~Slice order~~: answered, suspects come before queries (decision 15).
5. Do the rules in [[style]] match what you mean by legible?
