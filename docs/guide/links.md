# Writing links

How to link requirements, docs, code and tests. The rules are in [[spec/links]] and [[spec/anchors]]; how cairn reads
them is in [[design/reading]] and [[design/graph]].

## The syntax {#syntax}

A link is `[[target]]`, the same in Markdown, docstrings and comments. The target says what it points at by its shape:

| Target | Example | Points at |
|---|---|---|
| A requirement ID | `[[REQ-LNK-007]]` | a requirement |
| A path with `::` | `[[src/cairn/graph.py::Graph.resolve]]` | a class, function or method |
| A path to a code file | `[[src/cairn/graph.py]]` | a module |
| A page, under the docs root, without `.md` | `[[design/graph]]` | a doc page |
| A page and an anchor | `[[design/graph#merging]]` | a doc section |
| An anchor alone | `[[#merging]]` | a section of the same page |

An anchor is the heading's explicit `{#id}` if it has one, otherwise the slug MkDocs would make. Give a section an
explicit ID when other pages link to it, so renaming the heading does not break the links. Link syntax inside
backticks or a code block is an example, not a link.

## What a link means {#relations}

Most links need no relation written; cairn infers it from where the link is:

| Write it | Relation |
|---|---|
| In a docstring or comment of code, pointing at a requirement | `implements` |
| In a test's docstring, pointing at a requirement | `tests` |
| On a `refines:` line under a requirement | `refines` |
| On an `explains:` line under a doc section, or a `Design:` line in the docstring of a module or a test | `explains` |
| Anywhere else | a reference, checked for existence only |

Only tracked links (the four relations) are watched for changes. Write `[[target]]{relation}` only when inference gives
the wrong answer; it should be rare.

## Where to put links in code {#code}

- **Anchor an `implements` link as specifically as you can**: on the function, method or class that decides the
  behavior, not on the module that holds it. A module's fingerprint changes on any edit to its file, so a link on a
  module says little about whether the code behind a requirement changed.
- **Several anchors may implement one requirement.** When two or three functions each carry part of it, link it from
  each; do not fall back to the module to write it once.
- **The module docstring links a requirement only when the whole module implements it** and no narrower anchor
  does. It always ends with a `Design:` line naming its design page or section.
- **Link where a rule is decided**, not everywhere its effects flow: a line is governed by every anchor around it,
  innermost first, so a link on a class covers its methods.
- A comment block directly above a definition belongs to that definition; a comment at the end of a line of code
  belongs to the function around it.

## Tests {#tests}

A test's docstring starts with its **claim**, one sentence on its own, then says what the test is for. A test that
runs cairn the way a user does links the requirements it tests:

```python
def test_a_design_line_that_links_a_requirement_is_an_error() -> None:
    """A `Design:` line that links a requirement is an error, because only a doc can explain.

    Tests [[REQ-LNK-007]].
    """
```

A test that calls one part directly does not link a requirement. It names the design section it checks, on a line
that starts with `Design:`, or it says `Internal:` and why. A test that does none of the three is an error. Which to
write, and when, is in [[testing#kinds]].

```python
def test_a_requirements_fingerprint_covers_its_statement_only() -> None:
    """Changing a requirement's title, fields or notes keeps its fingerprint; changing its statement does not.

    Design: [[design/tracking#fingerprints]]
    """
```

## Docs {#docs}

A design section that explains requirements says so on an `explains:` line directly under its heading:

```markdown
### Merging links written twice {#merging}
explains: [[REQ-LNK-010]]
```

Then `cairn show REQ-LNK-010` lists it first, so a reviewer reads the story before the code and tests.
