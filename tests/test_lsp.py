"""End-to-end tests for `cairn lsp`, the language server, driven the way an editor drives it."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from lsp_client import LspClient
from support import CONFIG, make_repository

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""

DESIGN = """\
# Design

## Tolerances {#tolerances}
explains: [[REQ-ACC-001]]

See [[REQ-ACC-001]] and [[REQ-ACC-009]].
Typing [[REQ-AC
"""

NOTES = """\
# Notes

See [[REQ-ACC-002]].
"""


@pytest.fixture(scope="module")
def repository(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("repository")
    files = {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/design.md": DESIGN, "docs/notes.md": NOTES}
    make_repository(root, files)
    return root


# What VS Code says it supports for go to definition: answers that name the range of the link as well as its target.
VS_CODE_CAPABILITIES: dict[str, object] = {"textDocument": {"definition": {"linkSupport": True}}}


@pytest.fixture(scope="module")
def client(repository: Path) -> Iterator[LspClient]:
    server = start(repository, VS_CODE_CAPABILITIES)
    yield server
    server.close()


def start(repository: Path, capabilities: dict[str, object]) -> LspClient:
    server = LspClient(repository)
    server.request("initialize", {"processId": None, "rootUri": repository.as_uri(), "capabilities": capabilities})
    server.notify("initialized", {})
    open_document(server, repository / "docs/design.md", DESIGN)
    return server


def open_document(client: LspClient, path: Path, text: str) -> None:
    item = {"uri": path.as_uri(), "languageId": "markdown", "version": 1, "text": text}
    client.notify("textDocument/didOpen", {"textDocument": item})


def at(path: Path, line: int, character: int) -> dict[str, object]:
    return {"textDocument": {"uri": path.as_uri()}, "position": {"line": line, "character": character}}


def test_a_broken_link_in_an_open_file_is_a_diagnostic_on_the_link_itself(client: LspClient, repository: Path) -> None:
    """A broken link in an open file is reported as an error that covers the link, not the rest of its line.

    Tests [[REQ-EDT-001]].
    """
    line = DESIGN.splitlines()[5]
    link_start = line.index("[[REQ-ACC-009]]")

    diagnostics = client.latest_diagnostics((repository / "docs/design.md").as_uri())

    (diagnostic,) = diagnostics
    covered = diagnostic["range"]
    assert (covered["start"]["line"], covered["end"]["line"], diagnostic["severity"]) == (5, 5, 1)
    assert (covered["start"]["character"], covered["end"]["character"]) == (link_start, len(line) - 1)
    assert "'REQ-ACC-009' does not exist" in diagnostic["message"]


def test_go_to_definition_opens_the_line_the_target_is_defined_on(client: LspClient, repository: Path) -> None:
    """Go to definition on a link opens the file and line where its target is defined.

    Tests [[REQ-EDT-001]] and [[REQ-EDT-002]].
    """
    (result,) = client.request("textDocument/definition", at(repository / "docs/design.md", 5, 8))

    assert result["targetUri"].lower() == (repository / "docs/spec/accuracy.md").as_uri().lower()
    assert result["targetRange"]["start"]["line"] == 2


def test_go_to_definition_names_the_whole_link_so_the_editor_underlines_all_of_it(
    client: LspClient, repository: Path
) -> None:
    """Go to definition anywhere on a link names the whole link, brackets included, as where it starts from.

    Without this, an editor underlines only the word under the mouse: `REQ`, `ACC` or `001`.

    Tests [[REQ-EDT-001]].
    """
    line = DESIGN.splitlines()[5]
    link_start = line.index("[[REQ-ACC-001]]")
    link_end = link_start + len("[[REQ-ACC-001]]")

    for column in (link_start + 2, line.index("001")):
        (result,) = client.request("textDocument/definition", at(repository / "docs/design.md", 5, column))
        origin = result["originSelectionRange"]
        assert (origin["start"]["character"], origin["end"]["character"]) == (link_start, link_end)


def test_go_to_definition_answers_with_a_location_when_the_editor_cannot_take_a_range(repository: Path) -> None:
    """An editor that does not support location links still gets the target's file and line.

    Tests [[REQ-EDT-001]].
    """
    server = start(repository, capabilities={})
    try:
        result = server.request("textDocument/definition", at(repository / "docs/design.md", 5, 8))
    finally:
        server.close()

    assert result["uri"].lower() == (repository / "docs/spec/accuracy.md").as_uri().lower()
    assert result["range"]["start"]["line"] == 2


def test_hover_on_a_link_shows_its_target(client: LspClient, repository: Path) -> None:
    """Hover on a link shows the target's ID, title and text, and covers the whole link.

    Tests [[REQ-EDT-001]].
    """
    line = DESIGN.splitlines()[5]

    result = client.request("textDocument/hover", at(repository / "docs/design.md", 5, 8))

    text = result["contents"]["value"]
    assert text.startswith("**REQ-ACC-001**")
    assert "Apply the larger tolerance." in text
    covered = (result["range"]["start"]["character"], result["range"]["end"]["character"])
    assert covered == (line.index("[["), line.index("]]") + 2)


def test_find_references_on_a_heading_lists_the_links_to_it(client: LspClient, repository: Path) -> None:
    """Find references on a requirement's heading lists every place that links to it.

    Tests [[REQ-EDT-001]].
    """
    params = at(repository / "docs/spec/accuracy.md", 2, 5) | {"context": {"includeDeclaration": False}}

    result = client.request("textDocument/references", params)

    assert sorted(location["range"]["start"]["line"] for location in result) == [3, 5]


def test_completion_after_double_brackets_offers_matching_ids(client: LspClient, repository: Path) -> None:
    """Completion after `[[` offers the IDs that start with what has been typed.

    Tests [[REQ-EDT-007]].
    """
    line = DESIGN.splitlines()[6]

    result = client.request("textDocument/completion", at(repository / "docs/design.md", 6, len(line)))

    assert [item["label"] for item in result] == ["REQ-ACC-001"]


def test_diagnostics_follow_unsaved_edits(client: LspClient, repository: Path) -> None:
    """Fixing a broken link in an open file clears its diagnostic before the file is saved.

    Tests [[REQ-EDT-001]].
    """
    notes = repository / "docs/notes.md"
    published_before_opening = client.times_published(notes.as_uri())
    open_document(client, notes, NOTES)
    assert len(client.latest_diagnostics(notes.as_uri(), newer_than=published_before_opening)) == 1
    published_before_the_edit = client.times_published(notes.as_uri())

    fixed = NOTES.replace("REQ-ACC-002", "REQ-ACC-001")
    change = {"textDocument": {"uri": notes.as_uri(), "version": 2}, "contentChanges": [{"text": fixed}]}
    client.notify("textDocument/didChange", change)

    assert client.latest_diagnostics(notes.as_uri(), newer_than=published_before_the_edit) == []
