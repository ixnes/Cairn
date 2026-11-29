# Code style

## The priority {#priority}

1. **Fulfil the spec.** Code that is easy to read and wrong is still wrong.
2. **Be easy to read.** Second only to the spec, ahead of everything else: brevity, cleverness, generality, and
   performance that nobody has measured a need for.

Code is read far more often than it is written, by people reviewing what an agent wrote and by agents arriving with no
memory of earlier sessions. Every rule below serves the reader who arrives cold. When a rule here would make a piece of
code harder to read, legibility wins and the exception is explained in a comment.

## Shape {#shape}

- **One thing per function.** If its name needs "and", split it. A function a reader cannot hold in their head at once,
  roughly what fits on a screen, is too long.
- **Flat over nested.** Return early for the special cases, then handle the main case at the left margin. More than
  three levels of indentation in a function is a sign to restructure.
- **Straight-line over clever.** A loop with a named variable beats a nested comprehension; an `if` beats a conditional
  expression inside another expression; two plain statements beat one dense one.
- **Explicit over implicit.** Pass what a function needs as arguments. No module-level mutable state, no globals, no
  behavior that depends on import order.
- **One way to do each thing.** Before adding a module, class, option or file format, name the existing one it extends
  or replaces.

## Names {#names}

- Names say what a thing is in the project's own words: the vocabulary of [[spec/index]] and [[architecture#concepts]]
  (*requirement*, *anchor*, *link*, *source*, *fingerprint*), not synonyms.
- Whole words. `fingerprint`, not `fp`; `source_id`, not `sid`. Loop indices and well-known conventions (`i`, `path`)
  are fine.
- Functions are verbs (`resolve_target`), values are nouns (`resolved_links`), booleans read as questions
  (`is_test`, `has_explicit_id`).

## Vocabulary {#vocabulary}

What cairn shows people (command output, messages, the review panel, its docs) uses plain words that do not suggest a
quality process ([[approach#vocabulary]]):

- *review*, not *approval*; *accept*, not *approve*;
- *link graph*, not *traceability*;
- the relation `tests`, not *verifies*; *check*, not *verification*.

Text cairn shows from a requirement, a doc or a read-only source is shown as written, in its own words.

## Types {#types}

- **Type hints on every function signature**, public or private.
- **Named types at the seams.** Data that crosses a module boundary is a dataclass (frozen where possible), an `Enum`
  or a `Protocol`, never a bare `dict` or a tuple whose positions the reader has to remember.
- **No magic.** No metaclasses, no monkey-patching, no `__getattr__` tricks, no dynamic attribute creation. If a reader
  has to run the code to know what it does, rewrite it.

## Comments and docstrings {#comments}

- Docstrings follow `AGENTS.md`: what the function does, its arguments, what it raises and any side effect, with
  `[[links]]` to the requirements it implements.
- Comments say *why*, or what the code cannot say: a constraint, a trap, a reason something that looks wrong is right.
  They never restate the next line, and never explain a change to a reviewer; that belongs on the change page.

## Dependencies {#dependencies}

- The standard library first. A dependency is added when it removes real complexity (tree-sitter, pygls, the MCP SDK),
  not to save a few lines.

## Tests {#tests}

Tests are the most detailed layer of intent ([[approach#tests]]); [[testing]] says how they are laid out.

- **A test's docstring starts with its claim**, in a paragraph of its own: one detail of required behavior, in the
  project's vocabulary, so that it makes sense without the test body. After a blank line, it says what the test is
  for: the requirements it tests, the design section it checks (`Design:`), or `Internal:` and why. See
  [[testing#claims]] and [[testing#kinds]].
- **Only a test that runs cairn links a requirement**, and it is laid out as setup, steps and expected results
  ([[testing#requirement-tests]]).
- **One claim per test**, and the test's name says the same thing as the claim (`test_whitespace_keeps_the_fingerprint`).
  A test that checks several behaviors is split.
- A test reads as a short story: set up, act, check.
- Test data is written out in the test where it fits, so the reader does not have to open a fixture file to understand
  the case.

## Tooling {#tooling}

Formatting and lint rules are enforced by tools, so reviews spend no time on them. Ruff (format and lint) and a type
checker are set up in slice 1. The tools' settings serve this page; where a tool rule fights legibility, the rule is
turned off.
