# AGENTS.md

Cairn links requirement items, docs, code and tests in a repository, and tells people and coding agents when a link may
no longer hold. This file is for coding agents; read it first.

## Environment

- Python 3.11+, managed with uv. Use `uv sync` to set up, `uv run pytest` to test, `uv add <pkg>` to add a dependency.
  Do not use pip directly.
- Windows is the main development platform. Keep paths and line endings portable.

## Read before changing anything

1. [[spec/index]] (`docs/spec/`): what cairn must do, as items with IDs.
2. [[decisions]]: why it is that way, including what was rejected.
3. [[architecture]]: the parts and how they talk.
4. [[plan]]: which slice is being built and what is out of scope for it.
5. [[style]]: how code is written.

## Rules

1. **The spec is the intent.** Build to it. Code that disagrees with an item is a bug in one of the two, and you do not
   settle it silently.
2. **Intent changes are the owner's decision.** Adding, changing or withdrawing a spec item, changing a decision, or
   relying on an assumption the docs do not state, is flagged to the owner before you do it, or in your reply if you
   could not ask. Never fold it into a larger change unmarked. Agents may propose items; the owner accepts them.
3. **Legible code is second only to the spec.** When a choice is between code that is shorter, cleverer, more
   general or faster (without a measured need) and code that is easier to read, choose easier to read. See [[style]].
4. **Docs change in the same commit as the behavior.** Docstrings, spec links and docs are updated with the code, not
   later.
5. **Do not claim what you did not run.** Say what you ran and its result, and what you could not run and why.
6. **Keep the change page current.** Each slice or branch has one page in `docs/changes/` with: Summary, Intent changes,
   Decisions, Changes, Verification, Open questions. Entries are never deleted; a reversal is added beside the entry,
   with the reason.

## Conventions

- Links are `[[target]]`: an item ID (`[[REQ-LNK-001]]`), a code node (`[[src/cairn/graph.py::Graph]]`) or a doc page or
  section (`[[decisions#rules]]`). See [[spec/links]].
- Code links to the items it implements in its docstrings; tests link to the items they test in their docstrings.
- Public modules, classes and functions have Google-style docstrings that say what they do, their arguments, what they
  raise and any side effect.
- Use the plain vocabulary of [[REQ-USE-005]]: *review*, not *approval*; *link graph*, not *traceability*; `tests`, not
  *verifies*.
- Until slice 1 is built, links are not checked by a tool. Check the ones you write by hand.
