# Slice 1: links that resolve

## Summary

Cairn can now read a repository's Markdown and Python, build the link graph, and check it. `cairn check` reports broken
links (with suggestions), IDs used twice, requirement IDs that do not match their source, unknown fields and relations,
and relations that cannot hold. `cairn show <id>` describes one node and its links. Cairn's own spec, docs, code and
tests are linked, and its own repository passes `cairn check` with no errors and no warnings, which a test enforces
([[REQ-USE-004]]). Ruff and strict mypy are set up for [[style]].

## Intent changes

1. **[[REQ-LNK-002]], target kinds.** The spec said a code node is `path::qualname`. It now also says a module is
   `path` alone, recognized by an extension a language adapter reads (`.py`). Without this, a module could not be a
   link target, since a bare path would be read as a doc page. Why: modules are anchors ([[REQ-ANC-001]]) and need IDs.
2. **[[REQ-LNK-007]], inferred relations.** The spec said any link attached to a code anchor is `implements` (or
   `tests`). It now says that only holds when the link points at a requirement; a code anchor's link to a doc page or to
   other code is a reference. It also says a field-line or `Design:` link whose relation cannot hold is an error. Why:
   code docstrings mention docs and other code in passing, and under the old rule every such mention was an `implements`
   link that could never be valid.
3. **"Requirement", not "item".** The spec, docs and code called requirements *items* since slice 0. The owner found
   the word unintuitive and asked for the rename. Every use of "item" is now "requirement", the `REQ-ITM` area is now
   `REQ-FMT` (after [[spec/format]]), and the node kind is `requirement`. No statement changed meaning. See the reversal
   under [[design/reading#why]].

## Decisions

1. **Files are listed with git** (`git ls-files --cached --others --exclude-standard`), so cairn reads what git tracks
   or would track and skips what `.gitignore` excludes. Cairn therefore needs to run inside a git repository; outside
   one, it exits with code 2 and says so.
2. **Markdown outside the docs root is scanned for links but is not a node.** `AGENTS.md` and `README.md` are checked,
   and their links are references with no origin. They cannot be link targets.
3. **`explains` may link a whole page, not only a section**, so a module can write `Design: `docs/decisions.md``.
   [[REQ-RUL-002]] only names doc sections; the suspects slice should treat a page like a section there.
4. **Only ATX headings (`#`) and the `{#id}` form of attributes are read.** Setext headings and `{: #id .class}` are
   not. Both can be added if anyone needs them.
5. **Slugs follow Python-Markdown's table of contents**: link syntax, backticks and `*` are dropped, then the usual
   slugify; repeated slugs get `_1`, `_2`. This is an approximation of rendering, not a copy of it, and should be
   checked against MkDocs when the site exists (slice 4).
6. **Python qualified names of nested functions are `outer.inner`**, not Python's `outer.<locals>.inner`.
7. **Of two Python definitions with the same qualified name, only the first is a node.** This is how a property and its
   setter appear. Known limitation: links in the later definition's docstring are not read, and comments in it attach
   to the enclosing class. See open question 2.
   **Reversal.** Links were silently dropped, so this was fixed in this slice, as the owner decided. Definitions with
   the same qualified name, such as a property and its setter, `@overload` stubs, or a function defined in both
   branches of an `if`, are now one node. It runs from the start of the first definition to the end of the last, and
   it collects the docstrings and links of all of them. A comment block directly above any of the definitions attaches
   to the node. A method written between two of the definitions is still its own, innermost node.
8. **A trailing comment** (code, then `#` on the same line) attaches to the innermost enclosing symbol, never to the
   definition below it.
9. **A `refines:` or `explains:` field without a link is a warning**, as are unknown fields. Warnings never fail
   `cairn check`; errors do (exit code 1).
10. **`cairn show` reads each link from the node's side**: "implemented by", "tested by", "refined by", "explained by"
    when the node is the requirement or doc being acted on.
11. **The graph answers "which anchors govern this line"** ([[src/cairn/graph.py::Graph.anchors_at]]), so
    [[REQ-ANC-004]] is built and tested in this slice, as the plan says, though no command uses it yet.
12. **Tooling:** Ruff with `E, F, W, I, B, UP, N` and mypy in strict mode. Rules that push toward denser code (such as
    `SIM`) are deliberately not selected ([[style#tooling]]).
13. **New modules** beyond the architecture's plan: `cairn.model` (the shared data types), `cairn.links` (link syntax),
    `cairn.repository` (file listing and dispatch) and `cairn.show`. The architecture table now lists them.
14. **Tests share one helper module**, `tests/support.py`, with a config that needs no files on disk and a function
    that builds a graph from file contents written inline in the test.
15. **Slice 1's row in [[plan]] listed two requirements it cannot build**: [[REQ-SRC-003]] (needs a record of imports,
    which comes with fingerprints) and [[REQ-FMT-009]] (needs the MkDocs plugin). Both were also listed under their
    real slices, 2 and 4. Slice 1's row now lists `REQ-SRC-001`, `002`, `004` and `REQ-FMT-001`–`008`. This corrects
    the plan to match what was always intended; no requirement moved.
16. **The error for a field-line or `Design:` link that cannot hold** reads `refines: link cannot link a requirement to
    a page 'design'`, without an article, as the error for an explicit relation does.
17. **Code is not kept ahead of its use.** `Graph.references_from` had no caller and was removed; the query slice adds
    it back if it needs it.

## Changes

- **Config** ([[src/cairn/config.py]]): reads `cairn.toml`, checks modes, ID patterns, paths, duplicate source IDs and
  overlapping sources.
- **Markdown** ([[src/cairn/markdown.py]]): pages, requirements, groups, doc sections with MkDocs anchors, field lines,
  statements and notes, links outside code blocks and spans, field warnings, requirement IDs that do not match their
  source.
- **Python** ([[src/cairn/adapters/python.py]]): modules, classes, functions and methods with qualified names, pytest
  tests, links in docstrings and comments attached by [[REQ-ANC-002]], `Design:` lines. A name defined more than once
  is one node (decision 7).
- **Tests for the gaps a coverage run found:** field-line and `Design:` links that cannot hold, explicit `implements`,
  explicit relations from a file that is not a node, suggestions for code targets, same-page anchors outside a page,
  the warning for a field without a link, links before a page's first heading, every direction `cairn show` reads a
  link in, the config's checks, exit code 2, `show` with an unknown ID, and files that are not UTF-8 or a missing git.
- **Vocabulary:** "item" renamed to "requirement" throughout, and `REQ-ITM` to `REQ-FMT` (intent change 3). Markdown
  paragraphs that the longer word pushed past 120 columns were re-wrapped; no other wording changed.
- **Link graph** ([[src/cairn/graph.py]]): resolving every target kind, suggestions for broken links, inferred and
  explicit relations and their checks, merging a link written at both ends, duplicate IDs.
- **CLI** ([[src/cairn/cli.py]]): `cairn check` and `cairn show <id>`, with `--root`.
- **Linking cairn itself:** every module docstring names the requirements it implements and its design section; every
  test's docstring names the requirements it tests.
- **Docs:** [[REQ-LNK-002]] and [[REQ-LNK-007]] (see Intent changes), [[architecture#parts]], `AGENTS.md` (run
  `cairn check` and the tools before committing), `README.md`.
- **Carried from slice 0:** the decision to drop the external eval corpora ([[design/queries#evals]], decision 19 on
  [[changes/slice-0]]) was made after the slice 0 commit and is committed on this branch.

## Verification

- `uv run ruff format` and `uv run ruff check`: clean.
- `uv run mypy` (strict, `src` and `tests`): no issues in 18 files.
- `uv run pytest`: 33 passed (two of them for decision 7's reversal).
- Coverage, measured with `uv run --with coverage` (not a project dependency): 91% of lines and branches at first.
  After the tests for the gaps: 55 passed, 98%. What is left: the checks in the Python adapter for syntax that
  tree-sitter cannot parse, the `if __name__ == "__main__"` line, and `cairn show` for an `implements` or `tests` link
  written explicitly on the requirement's side. Since then the owner added `pytest-cov` as a dev dependency, so
  `uv run pytest --cov=cairn --cov-branch` measures the same.
- `uv run cairn check` on this repository: 0 errors, 0 warnings (counts at the time of writing: 343 nodes, 140 tracked
  links, 115 references).
- The rename was checked with a word-level diff: every changed word is "item" becoming "requirement", the ID area,
  or an earlier slice 1 edit; the re-wrapped paragraphs changed no words.
- Every slice 1 requirement has an implementing node and a test, checked with a throwaway script over the graph, except
  [[REQ-USE-004]], which is a property of the repository and is tested by the self-check.
- By hand: a scratch page with a mistyped requirement ID, a missing anchor, an invalid explicit relation, an unknown
  field and an ID that does not match its source gave the expected errors and warning, and was deleted.
- Not run: Linux or macOS (developed on Windows only); a repository outside git; a large repository (files are read on
  every run, with no index cache, as planned).

## Open questions

1. Do you accept the two intent changes above?
   **Answered:** accepted by the owner.
2. Property setters (decision 7): leave as a known limitation, or merge a property's later definitions into the first
   node now? **Answered:** fix it now. Done; see the reversal under decision 7.
3. Decision 2: should `AGENTS.md` and `README.md` be nodes that can be linked to, or is "checked, but not targets"
   right? **Answered:** "checked, but not targets" is right; those files are not part of the repository cairn is
   concerned with.
4. Vocabulary: the owner does not want "item" as the name for a requirement; it is not intuitive. "Item" had been used
   since slice 0 in the spec, docs and code. Rename to "requirement" throughout? **Answered:** yes. Done; see intent
   change 3.
