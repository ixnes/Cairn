# Testing

How cairn's tests are laid out and how to review them. The reasons are in [[approach#tests]] and
[[decisions#tests-as-intent]].

Note: The tests written in slice 1 predate these rules and are being reworked to them ([[plan#tests-as-claims]]).

## Reviewing the tests {#review}

Do not start from the test files. Start from a requirement: `uv run cairn show REQ-LNK-007` lists the tests linked to
it, and, once [[REQ-QRY-016]] is built, their claims. It also lists the design section that explains the
requirement: read that first, so you know the story of the code the tests call. Then:

1. Read the claims. Together they should say exactly how the requirement behaves. A missing case is a missing sentence.
2. Open each test you have not seen before and check that its body enforces its claim, and nothing weaker.
3. Read the code that implements the requirement against the claims, as [[approach#review-intent]] describes. A case
   the code handles that no claim states, or one it should handle and does not, becomes a new claim.

## Writing a claim {#claims}

A test's claim is the first paragraph of its docstring: everything before the first blank line ([[REQ-QRY-018]]). It
states one detail of behavior, in the project's vocabulary, so that it makes sense without the test body; one sentence
is usual. The requirements it tests follow, after a blank line, so they are not part of the claim.

```python
def test_a_design_line_that_links_a_requirement_is_an_error() -> None:
    """A `Design:` line that links a requirement is an error, because only a doc can explain.

    Tests [[REQ-LNK-007]].
    """
```

Not a claim: `"""Tests [[REQ-LNK-005]]."""`, which says what is tested but not what must be true, and
`"""Check the explains branch."""`, which describes the code rather than the behavior.

The test's name says the same thing as the claim, shorter. One test makes one claim; a test that checks several
behaviors is split.

A test that no requirement asks for, such as a unit test of a helper, is marked internal in place of the requirement
links, with the reason ([[REQ-LNK-015]]). It still makes a claim.

```python
def test_slugs_drop_backticks_and_emphasis() -> None:
    """Backticks and `*` are dropped before a heading is slugged.

    Internal: pins down a step of slugify that MkDocs compatibility depends on but no requirement states.
    """
```

## The layers {#layers}

| Layer | What goes in, what is checked | Files |
|---|---|---|
| End-to-end | A real git repository on disk; the `cairn` command, its output and exit code | `tests/test_cli.py`, `tests/test_repository.py` |
| Graph | Several files' contents, written in the test; the link graph, its links and findings | `tests/test_graph.py`, `tests/test_show.py` |
| Reader | One file or config; the nodes, links and findings read from it | `tests/test_markdown.py`, `tests/test_python_adapter.py`, `tests/test_links.py`, `tests/test_config.py` |
| Self-check | Cairn's own repository; `cairn check` passes ([[REQ-USE-004]]) | `tests/test_cli.py` |

End-to-end claims are the closest to the requirements and are read first in a review. Graph and reader claims pin down
the detail. A behavior is tested at the lowest layer that can show it, and at the end-to-end layer when a user would
notice it.

## Measuring coverage {#coverage}

`uv run pytest --cov=cairn --cov-branch` reports line and branch coverage. Coverage finds code no test runs; it does
not say whether the claims are the right ones. That is what the review above is for.
