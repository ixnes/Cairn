"""End-to-end tests for the review panel's requests to `cairn lsp`, made the way the VS Code extension makes them."""

import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from cairn.lock import read_lock
from cairn.model import Relation
from lsp_client import LspClient
from support import CONFIG, make_repository, write_files

SPEC = "# Accuracy\n\n### Tolerance rule {#REQ-ACC-001}\n\nApply the larger tolerance.\n"
CODE = 'def within(value):\n    """Check one point against [[REQ-ACC-001]]."""\n    return value\n'
LINK = {"first": "src/acc.py::within", "second": "REQ-ACC-001", "relation": "implements"}


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/acc.py": CODE})
    for key, value in (("user.name", "Reviewer"), ("user.email", "reviewer@example.invalid")):
        subprocess.run(["git", "config", key, value], cwd=tmp_path, check=True)
    return tmp_path


@pytest.fixture
def client(repository: Path) -> Iterator[LspClient]:
    server = LspClient(repository)
    server.request("initialize", {"processId": None, "rootUri": repository.as_uri(), "capabilities": {}})
    server.notify("initialized", {})
    yield server
    server.close()


def test_the_panel_lists_each_waiting_link_with_its_cause_and_ends(client: LspClient) -> None:
    """The panel's list names each waiting link's kind, state, cause, and where both of its ends are written.

    Tests [[REQ-EDT-003]].
    """
    (item,) = client.request("cairn/reviewItems", {})

    assert (item["kind"], item["state"], item["cause"], item["causeTitle"]) == (
        "added",
        "ready for review",
        "REQ-ACC-001",
        "Tolerance rule",
    )
    assert (item["upstream"]["path"], item["upstream"]["line"]) == ("docs/spec/accuracy.md", 3)
    assert (item["downstream"]["path"], item["downstream"]["line"]) == ("src/acc.py", 1)


def test_accepting_from_the_panel_records_the_review(client: LspClient) -> None:
    """Accepting a link from the panel records it as reviewed, so it no longer waits.

    Tests [[REQ-EDT-003]] and [[REQ-CLR-004]].
    """
    answer = client.request("cairn/accept", LINK)

    assert answer == {"message": "Accepted src/acc.py::within implements REQ-ACC-001."}
    assert client.request("cairn/reviewItems", {}) == []


def test_the_panel_can_show_the_reviewed_version_next_to_the_current_one(client: LspClient, repository: Path) -> None:
    """After a requirement changes, the panel can fetch its text as reviewed and as it is now, for VS Code's diff.

    Tests [[REQ-EDT-003]] and [[REQ-CLR-005]].
    """
    client.request("cairn/accept", LINK)
    reviewed = read_lock(repository).entries[("src/acc.py::within", "REQ-ACC-001", Relation.IMPLEMENTS)]
    write_files(repository, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    change = {"textDocument": {"uri": (repository / "docs/spec/accuracy.md").as_uri()}}
    client.notify("textDocument/didSave", change)

    before = client.request("cairn/snapshotText", {"fingerprint": reviewed.upstream_fingerprint})
    now = client.request("cairn/nodeText", {"id": "REQ-ACC-001"})

    assert before == "### Tolerance rule {#REQ-ACC-001}\n\nApply the larger tolerance."
    assert now == "### Tolerance rule {#REQ-ACC-001}\n\nApply the smaller tolerance."


def test_a_refused_action_answers_with_the_reason(client: LspClient) -> None:
    """Rejecting a link that has no clearance answers with an error that says why, instead of failing the request.

    Tests [[REQ-EDT-003]].
    """
    answer = client.request("cairn/reject", LINK | {"note": "looks wrong"})

    assert answer == {
        "error": "src/acc.py::within implements REQ-ACC-001 has no clearance to reject; fix the link instead"
    }


def test_a_new_links_page_shows_the_text_of_both_its_ends(client: LspClient) -> None:
    """The review page of an added link shows both ends, upstream first, each with what it is, where, and its text.

    Tests [[REQ-EDT-003]].
    """
    detail = client.request("cairn/linkDetail", LINK)

    upstream, downstream = detail["ends"]
    assert (upstream["id"], upstream["label"], upstream["line"]) == ("REQ-ACC-001", "requirement in source spec", 3)
    assert "Apply the larger tolerance." in upstream["text"]
    assert (downstream["id"], downstream["label"]) == ("src/acc.py::within", "symbol")
    assert downstream["text"].startswith("def within(value):")
    assert detail["diffs"] == []


def test_a_suspect_links_page_shows_the_change_as_diff_lines(client: LspClient, repository: Path) -> None:
    """The review page of a suspect link shows what changed in its cause since the last review, line by line.

    Tests [[REQ-EDT-003]] and [[REQ-CLR-005]].
    """
    client.request("cairn/accept", LINK)
    write_files(repository, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    client.notify("textDocument/didSave", {"textDocument": {"uri": (repository / "docs/spec/accuracy.md").as_uri()}})

    detail = client.request("cairn/linkDetail", LINK)

    (diff,) = detail["diffs"]
    changed = [(line["tag"], line["text"]) for line in diff["lines"] if line["tag"] != "same"]
    assert (detail["kind"], detail["state"]) == ("suspect", "needs clearance")
    assert changed == [("removed", "Apply the larger tolerance."), ("added", "Apply the smaller tolerance.")]
    assert "the rule for implements at the upstream end says suspect" in detail["explanation"]


def test_a_link_that_does_not_wait_has_no_page(client: LspClient) -> None:
    """Asking for the page of a link that waits for nobody answers with the reason instead of failing.

    Tests [[REQ-EDT-003]].
    """
    client.request("cairn/accept", LINK)

    answer = client.request("cairn/linkDetail", LINK)

    assert answer == {"error": "nothing waits for review between 'src/acc.py::within' and 'REQ-ACC-001'"}


def test_a_links_page_lists_the_other_links_of_its_cause_so_they_can_be_opened(
    client: LspClient, repository: Path
) -> None:
    """The page of a link lists the other links under the same cause, each with both of its ends.

    Tests [[REQ-EDT-003]].
    """
    write_files(repository, {"src/other.py": 'def also(value):\n    """Also [[REQ-ACC-001]]."""\n'})
    client.notify("textDocument/didSave", {"textDocument": {"uri": (repository / "src/other.py").as_uri()}})

    detail = client.request("cairn/linkDetail", LINK)

    (sibling,) = detail["siblings"]
    assert (sibling["downstream"]["id"], sibling["upstream"]["id"], sibling["relation"]) == (
        "src/other.py::also",
        "REQ-ACC-001",
        "implements",
    )


def test_the_panel_shows_a_withdrawal_and_accepts_it_by_the_requirement_alone(
    client: LspClient, repository: Path
) -> None:
    """A withdrawal shows in the panel with its reason and the links it forgets, and is accepted by its ID alone.

    Tests [[REQ-EDT-003]] and [[REQ-LST-003]].
    """
    client.request("cairn/accept", LINK)
    withdrawn = SPEC.replace("{#REQ-ACC-001}\n", "{#REQ-ACC-001}\nwithdrawn: merged into another rule\n")
    write_files(repository, {"docs/spec/accuracy.md": withdrawn})
    client.notify("textDocument/didSave", {"textDocument": {"uri": (repository / "docs/spec/accuracy.md").as_uri()}})

    (item,) = client.request("cairn/reviewItems", {})
    page = client.request("cairn/linkDetail", {"first": "REQ-ACC-001", "second": "", "relation": ""})
    answer = client.request("cairn/accept", {"first": "REQ-ACC-001", "second": "", "relation": ""})

    assert (item["kind"], item["cause"], item["reason"]) == ("withdrawn", "REQ-ACC-001", "merged into another rule")
    assert item["withdrawnLinks"] == [
        {"downstream": "src/acc.py::within", "upstream": "REQ-ACC-001", "relation": "implements"}
    ]
    assert [end["id"] for end in page["ends"]] == ["REQ-ACC-001"]
    assert answer == {"message": "Accepted REQ-ACC-001 withdrawn."}
    assert client.request("cairn/reviewItems", {}) == []
    assert "REQ-ACC-001" in read_lock(repository).withdrawn
