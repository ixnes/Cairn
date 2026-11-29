# Testing

How cairn's tests are written, laid out and reviewed. The reasons are in [[approach#tests]].

## Three kinds of test {#kinds}

A test is one of three kinds ([[approach#kinds]]), told apart by the line under its claim:

| Kind | Runs | Says what it is for | Lives in |
|---|---|---|---|
| Requirement test | Cairn, through the command line or the language server, on a real git repository | `Tests [[REQ-...]]` | `tests/requirements/` |
| Design test | One part, called directly | `Design: [[design/...]]` | `tests/parts/` |
| Internal test | Either | `Internal:` and the reason | with the tests it resembles |

Only a requirement test shows that a requirement holds. A design test checks that a part does what its design section
says. An internal test supports the code. `cairn check` reports a test that is none of the three ([[REQ-LNK-014]]); it
does not check that a test is the kind it says, which is for review.

## Reviewing the tests {#review}

Do not start from the test files. Start from a requirement: `uv run cairn show REQ-LNK-007` lists the tests linked to
it with the claim of each ([[REQ-QRY-016]]). It also lists the design section that explains the
requirement: read that first, so you know the story of the code the tests call. Then:

1. Read the claims. Together they should say exactly how the requirement behaves. A missing case is a missing sentence.
2. Open each test you have not seen before and check that its expected results enforce its claim, and nothing weaker,
   and that it is a requirement test: it runs cairn, and fakes nothing inside it.
3. Read the code that implements the requirement against the claims, as [[approach#review-intent]] describes. A case
   the code handles that no claim states, or one it should handle and does not, becomes a new claim.

A design section is reviewed the same way: `uv run cairn show design/tracking#fingerprints` lists its design tests
with their claims, which together should say what the section says the part does.

## Writing a claim {#claims}

A test's claim is the first paragraph of its docstring: everything before the first blank line ([[REQ-QRY-018]]). It
states one detail of behavior, in the project's vocabulary, so that it makes sense without the test body; one sentence
is usual. What the test is for follows, after a blank line, so it is not part of the claim: the requirements it tests,
the design section it checks, or why it is internal.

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

## Writing a requirement test {#requirement-tests}

A requirement test is evidence that a requirement holds, so it meets all of these:

1. It runs cairn through an interface the spec names: the command line or the language server, and the files cairn
   reads and writes. For the command line, `cairn(folder, "check")` in `tests/support.py` calls `main()` with the
   arguments as typed, which is all the `cairn` executable does; the owner judged that close enough for this project.
   For the editor, the `open_editor` fixture gives the test an `Editor` (`tests/lsp_client.py`), which starts a real
   `cairn lsp` in the repository and talks to it over its protocol, as VS Code does.
2. It runs on a real repository on disk, made with real git (`make_repository`).
3. It fakes nothing inside cairn. It may arrange the world outside: a `PATH` without git, a broken `cairn.lock`.
4. It checks only what could be seen from outside: what was printed, the exit code, files, the server's answers.

It is laid out the way a tester would carry it out, so that it reads as a test protocol and could be rendered into
one that a person performs by hand. The body has three kinds of part, each under a comment:

- `# Setup:` what the tester prepares.
- `# Step:` one thing the tester does.
- `# Expected:` what the tester then sees.

```python
def test_a_source_without_an_id_is_refused(tmp_path: Path) -> None:
    """A source declared without an `id` is refused: cairn does not run, and says which source lacks it.

    Tests [[REQ-SRC-007]].
    """
    # Setup: a repository whose `cairn.toml` declares a source with no `id`.
    make_repository(tmp_path, {"cairn.toml": WITHOUT_AN_ID, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says the source has no `id`, and exits with code 2.
    assert "a [[source]] in cairn.toml has no 'id'" in result.error
    assert result.exit_code == 2
```

The rules of the layout:

- Each comment is a sentence a tester could act on without reading the code under it, and the code under it does
  that and nothing more. A test with several steps repeats `# Step:` and `# Expected:`.
- What the tester needs is written out: the files as text (in the test or in a constant of its file), the command as
  typed, the expected text and exit code as literals. Nothing a tester could not follow by hand: no loops, no
  branches, no expected value worked out by code.
- Only the shared helpers act: `make_repository`, `set_git_identity`, `write_files`, `delete_file`, `commit_all`,
  `cairn`, and the `Editor` that `open_editor` gives; `read_file` reads a file cairn wrote. The world outside cairn
  is arranged in the open, as with `monkeypatch.setenv("PATH", "")` for a machine without git.
- A step in the editor is written as what a person does there: `editor.open("docs/design.md")`, then
  `editor.go_to_definition("docs/design.md", line=6, on="[[REQ-ACC-001]]")`. Lines count from 1, as an editor shows
  them, and the cursor is named by the text it is on, so nobody counts columns. The answer comes back in the same
  words: the file and line a jump leads to, the text a problem is under. The review panel's requests are sent as the
  extension sends them, `editor.request("cairn/accept", ...)`, and their answers are compared as they come.
- A file may give a name to a group of steps that its tests repeat, such as `review_every_link` for three `cairn
  accept` commands. The function only calls the shared helpers, and its docstring says what a tester would do.
- A step that edits a file is written as the change the tester makes, such as `PAGE.replace("March", "April")`, and
  its comment says the same in words.
- The claim reads like the title of a protocol: what is shown, in the user's words.

Cairn has no command that renders a protocol yet ([[plan#deferred]]). Every requirement test is in this layout; they
were written or converted area by area ([[plan#requirement-tests]]).

## Design test or internal test {#design-tests}

A test that calls a part directly is a design test or an internal test.

Write a **design test** when the part is important or complex enough that its behavior should be spelled out, or
critical enough to safeguard. Its claim says one thing its design section says, and it names the section:

```python
def test_changing_whitespace_or_comments_keeps_a_code_fingerprint() -> None:
    """Changing only whitespace or comments, links in comments included, leaves a code node's fingerprint unchanged.

    Design: [[design/tracking#fingerprints]]
    """
```

In cairn, the parts with design tests are the fingerprints, the lock file, the rules, how the state of a link is
worked out, how relations are decided, where links attach in Python, how Markdown is read, and how slugs are made.

Design tests are not asked of every part. A test kept to cover code, or to say where a failure is when a requirement
test fails, is an **internal test**, and says so with its reason ([[REQ-LNK-015]]). It still makes a claim.

```python
def test_slugs_drop_backticks_and_emphasis() -> None:
    """Backticks and `*` are dropped before a heading is slugged.

    Internal: pins down a step of slugify that MkDocs compatibility depends on but no requirement states.
    """
```

A unit test never links a requirement, even when its claim repeats one: it would stand as evidence for something it
does not show.

## Where the tests are {#layout}

| Folder | Holds | Files |
|---|---|---|
| `tests/requirements/` | Requirement tests: a scratch repository, the `cairn` command or the language server, and what they show | `test_commands.py`, `test_sources.py`, `test_format.py`, `test_link_targets.py`, `test_link_relations.py`, `test_show_command.py`, `test_anchors.py`, `test_what_counts_as_a_change.py`, `test_lock_file.py`, `test_rule_table.py`, `test_link_set_events.py`, `test_clearance_and_review.py`, `test_impact_and_status.py`, `test_diff_command.py`, `test_kinds_of_test.py`, `test_lsp.py`, `test_review_panel.py`, all in the layout above |
| `tests/parts/` | Design tests and internal tests of one part: files' contents written in the test, a function called, what it returns | One file per part, such as `test_markdown.py`, `test_graph.py`, `test_tracking.py` |
| `tests/` | The helpers every test shares | `support.py`, `lsp_client.py` (the `Editor`), `conftest.py` (the `open_editor` fixture) |

The self-check, which runs `cairn check` on cairn's own repository, is an internal test in
`tests/requirements/test_cli.py`: a practice of how cairn is built, not a requirement.

## Measuring coverage {#coverage}

`uv run pytest --cov=cairn --cov-branch` reports line and branch coverage. Coverage finds code no test runs; it does
not say whether the claims are the right ones. That is what the review above is for.
