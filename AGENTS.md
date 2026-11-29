# AGENTS.md

Cairn links requirements, docs, code and tests in a repository, and tells people and coding agents when a link may
no longer hold. This file is for coding agents; read it first.

## Environment

- Python 3.11+, managed with uv. Use `uv sync` to set up, `uv run pytest` to test, `uv add <pkg>` to add a dependency.
  Do not use pip directly.
- Windows is the main development platform. Keep paths and line endings portable.

## Read before changing anything

1. [[approach]]: why cairn exists and how its docs, links and tests are meant to be reviewed.
2. [[spec/index]] (`docs/spec/`): what cairn must do, as requirements with IDs. Before writing or proposing one,
   read [[guide/requirements]].
3. [[architecture]]: the parts and how they talk, with a design page per built part (`docs/design/`) saying how it
   meets its requirements, why it is built that way and what was rejected. Read the design page of a part before
   changing it. To see the parts at work, follow a command through them in `docs/traces/`.
4. [[plan]]: which slice is being built, what is out of scope for it, and what is deferred.
5. [[style]]: how code is written.
6. [[testing]]: how tests are written and laid out.

How to use cairn is in `docs/guide/`, and recipes for common tasks in `docs/how-to/`.

## Rules

1. **The spec is the intent.** Build to it. Code that disagrees with a requirement is a bug in one of the two, and you
   do not settle it silently.
2. **Intent changes are the owner's decision.** Adding, changing or withdrawing a requirement or a principle
   ([[approach#principles]]), changing a decision (what a design page says and why), or relying on an assumption the
   docs do not state, is flagged to the owner before you do it, or in your reply if you could not ask. Never fold it
   into a larger change unmarked.
   Agents may propose requirements; the owner accepts them.
   **A test's claim is intent too** ([[approach#tests]]). Changing or removing what a test claims, or
   weakening its check so it enforces less than it claims, is an intent change. Never make a failing test pass that
   way: fix the code, or flag the claim.
3. **Legible code is second only to the spec.** When a choice is between code that is shorter, cleverer, more
   general or faster (without a measured need) and code that is easier to read, choose easier to read. See [[style]].
4. **Docs change in the same commit as the behavior.** Docstrings, spec links, design pages and docs are updated with
   the code, not later.
5. **Do not claim what you did not run.** Say what you ran and its result, and what you could not run and why.
6. **Keep the change page current.** Each slice or branch has one page in `docs/changes/` with: Summary, Intent changes,
   Decisions, Changes, Verification, Open questions. Entries are never deleted; a reversal is added beside the entry,
   with the reason.
7. **Clear what your changes disturb, under your own name.** Before you say a task is done, run `uv run cairn status`
   and clear every link your changes made suspect or removed, with a reason that says what you checked or changed
   (`cairn clear`, or `--cause` for all of one cause). Set `CAIRN_ACTOR` to your name, or pass `--by`, so the clearance
   says an agent made it for the person whose checkout it is. Never accept or reject: review is the owner's
   ([[design/tracking#clearance]]).

## Conventions

- Links are `[[target]]`: a requirement ID (`[[REQ-LNK-001]]`), a code node (`[[src/cairn/graph.py::Graph]]`) or a doc
  page or section (`[[approach#tests]]`). See [[guide/links]].

- Code links to the requirements it implements in its docstrings, anchored as specifically as possible: on the
  function, method or class that decides the behavior, not on the module. Linking one requirement from several
  anchors is fine; a module-level link is for a requirement the whole module implements ([[guide/links#code]]).
- A test's docstring starts with its claim, in a paragraph of its own, then says what the test is for
  ([[testing#kinds]]): `Tests [[REQ-...]]` on a requirement test, `Design: [[design/...]]` on a design test, or
  `Internal:` and why.
- Only a test that runs cairn through the command line or the language server links a requirement. It goes in
  `tests/requirements/` and is laid out as setup, steps and expected results ([[testing#requirement-tests]]). A test
  that calls a part directly goes in `tests/parts/`; make it a design test only when the part is important, complex
  or critical enough to deserve one ([[testing#design-tests]]).
- Each module's docstring ends with a `Design:` line linking the design page or section that explains it.
- Public modules, classes and functions have Google-style docstrings that say what they do, their arguments, what they
  raise and any side effect.
- Use the plain vocabulary of [[style#vocabulary]]: *review*, not *approval*; *link graph*, not *traceability*;
  `tests`, not *verifies*.
- Run `uv run cairn check` before committing; it must report no errors. Run `uv run cairn show <id>` to see a node and
  its links.
- Before committing, also run `uv run ruff format`, `uv run ruff check`, `uv run mypy` and `uv run pytest`.
