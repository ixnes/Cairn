"""Requirement tests for the review panel: the requests the VS Code extension's panel makes to `cairn lsp`.

The panel is TypeScript that lays out what the server answers. Each test opens a scratch repository in an editor
(`open_editor`, which starts a real `cairn lsp` there) and sends the requests the panel sends: for its list, for the
page of one link, and to accept or reject.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). The files written into the scratch repositories are the constants below.
"""

import tomllib
from pathlib import Path

from lsp_client import OpenEditor
from support import CONFIG, cairn, make_repository, read_file, set_git_identity, write_files

# A spec page. The requirement's heading is on line 3.
SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""

# A function, defined on line 1, that implements the requirement.
CODE = '''\
def within(value):
    """Check one point against [[REQ-ACC-001]]."""
    return value
'''

# A second function that implements the same requirement, for a file of its own.
ANOTHER_FUNCTION = '''\
def also(value):
    """Also check it against [[REQ-ACC-001]]."""
    return value
'''

FILES = {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/acc.py": CODE}

# How the panel names the link between the function and the requirement in its requests.
THE_LINK = {"first": "src/acc.py::within", "second": "REQ-ACC-001", "relation": "implements"}


# The list.


def test_the_panel_lists_each_waiting_link_with_its_cause_and_ends(tmp_path: Path, open_editor: OpenEditor) -> None:
    """The panel's list names each waiting link's kind, state, cause, and where both of its ends are written.

    Tests [[REQ-EDT-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. The link has not been reviewed. The
    # repository is open in an editor.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)

    # Step: ask for the panel's list.
    (item,) = editor.request("cairn/reviewItems", {})

    # Expected: one link, added and ready for review. Its cause is the requirement, given with its title. Its upstream
    # end is the requirement, on line 3 of the spec page, and its downstream end is the function, on line 1 of its
    # file.
    assert (item["kind"], item["state"]) == ("added", "ready for review")
    assert (item["cause"], item["causeTitle"]) == ("REQ-ACC-001", "Tolerance rule")
    assert item["upstream"] == {"id": "REQ-ACC-001", "path": "docs/spec/accuracy.md", "line": 3}
    assert item["downstream"] == {"id": "src/acc.py::within", "path": "src/acc.py", "line": 1}


# A second spec page, with one requirement, and the code that implements it.
A_SECOND_SPEC_PAGE = """\
# Command line

### When it cannot run {#REQ-CMD-001}

Say why.
"""

ITS_CODE = '''\
def main():
    """Run it, as [[REQ-CMD-001]] says."""
'''


def test_the_panel_lists_links_in_a_file_written_outside_the_editor(tmp_path: Path, open_editor: OpenEditor) -> None:
    """A requirement in a new file written to disk, with no word from the editor, shows in the panel's next list.

    Tests [[REQ-EDT-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is. The
    # repository is open in an editor, and the link has been accepted from the panel, so nothing waits.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)
    editor.request("cairn/accept", THE_LINK)

    # Step: outside the editor, write two new files: a spec page with the requirement `REQ-CMD-001`, and a module
    # with a function that links it. Then ask for the panel's list.
    write_files(tmp_path, {"docs/spec/commands.md": A_SECOND_SPEC_PAGE, "src/cli.py": ITS_CODE})
    (item,) = editor.request("cairn/reviewItems", {})

    # Expected: the new link is listed as added, under the new requirement.
    assert (item["kind"], item["cause"], item["downstream"]["id"]) == ("added", "REQ-CMD-001", "src/cli.py::main")


def test_the_panel_shows_a_clearance_with_its_reason_and_who_made_it(tmp_path: Path, open_editor: OpenEditor) -> None:
    """A link cleared from the command line is listed as ready for review, with the clearance's kind, reason and maker.

    Tests [[REQ-EDT-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is. The
    # repository is open in an editor, and the link has been accepted from the panel. Then, in the editor, `larger`
    # was changed to `smaller` in the requirement's statement and the page was saved, so the link is suspect.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)
    editor.request("cairn/accept", THE_LINK)
    editor.save("docs/spec/accuracy.md", SPEC.replace("larger", "smaller"))

    # Step: on the command line, run `cairn clear src/acc.py::within REQ-ACC-001 --kind no-impact --reason "the
    # tolerance is applied by the caller"`. Then ask for the panel's list.
    cairn(
        tmp_path,
        "clear",
        "src/acc.py::within",
        "REQ-ACC-001",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )
    (item,) = editor.request("cairn/reviewItems", {})

    # Expected: the link is suspect and ready for review, and it carries its clearance: the kind, the reason, and who
    # cleared it.
    assert (item["kind"], item["state"]) == ("suspect", "ready for review")
    clearance = item["clearance"]
    assert (clearance["kind"], clearance["reason"]) == ("no-impact", "the tolerance is applied by the caller")
    assert clearance["clearedBy"] == "Reviewer <reviewer@example.invalid>"


def test_the_panel_shows_a_withdrawal_and_accepts_it_by_the_requirement_alone(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """A withdrawal shows in the panel with its reason and the links it forgets, and is accepted by its ID alone.

    Tests [[REQ-EDT-003]] and [[REQ-LST-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is. The
    # repository is open in an editor, and the link has been accepted from the panel.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)
    editor.request("cairn/accept", THE_LINK)

    # Step: in the editor, write the field `withdrawn: merged into another rule` under the requirement's heading, and
    # save the page. Then ask for the panel's list.
    withdrawn = SPEC.replace("{#REQ-ACC-001}\n", "{#REQ-ACC-001}\nwithdrawn: merged into another rule\n")
    editor.save("docs/spec/accuracy.md", withdrawn)
    (item,) = editor.request("cairn/reviewItems", {})

    # Expected: one item, the withdrawal, with its reason and the reviewed link it forgets.
    assert (item["kind"], item["cause"], item["reason"]) == ("withdrawn", "REQ-ACC-001", "merged into another rule")
    assert item["withdrawnLinks"] == [
        {"downstream": "src/acc.py::within", "upstream": "REQ-ACC-001", "relation": "implements"}
    ]

    # Step: ask for the withdrawal's page, naming it by the requirement alone.
    page = editor.request("cairn/linkDetail", {"first": "REQ-ACC-001", "second": "", "relation": ""})

    # Expected: the page has one end, the requirement.
    (end,) = page["ends"]
    assert end["id"] == "REQ-ACC-001"

    # Step: accept the withdrawal, again naming it by the requirement alone. Then ask for the panel's list.
    answer = editor.request("cairn/accept", {"first": "REQ-ACC-001", "second": "", "relation": ""})
    items_after = editor.request("cairn/reviewItems", {})

    # Expected: the panel is told the withdrawal was accepted, and nothing waits any more. `cairn.lock` records the
    # withdrawal, with its reason and who reviewed it.
    assert answer == {"message": "Accepted REQ-ACC-001 withdrawn."}
    assert items_after == []
    (withdrawal,) = tomllib.loads(read_file(tmp_path, "cairn.lock"))["withdrawn"]
    assert (withdrawal["requirement"], withdrawal["reason"]) == ("REQ-ACC-001", "merged into another rule")
    assert withdrawal["reviewed_by"] == "Reviewer <reviewer@example.invalid>"


# The page of one link.


def test_a_new_links_page_shows_the_text_of_both_its_ends(tmp_path: Path, open_editor: OpenEditor) -> None:
    """The review page of an added link shows both ends, upstream first, each with what it is, where, and its text.

    Tests [[REQ-EDT-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. The link has not been reviewed. The
    # repository is open in an editor.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)

    # Step: ask for the link's page.
    page = editor.request("cairn/linkDetail", THE_LINK)

    # Expected: two ends. First the upstream one, the requirement: what it is, its title, where it is, and its text.
    # Then the downstream one, the function, with the same. No change is given, since nothing was reviewed before.
    upstream, downstream = page["ends"]
    assert upstream == {
        "id": "REQ-ACC-001",
        "path": "docs/spec/accuracy.md",
        "line": 3,
        "end": "upstream",
        "label": "requirement in source spec",
        "title": "Tolerance rule",
        "text": "### Tolerance rule {#REQ-ACC-001}\n\nApply the larger tolerance.",
        "cut": False,
    }
    assert downstream == {
        "id": "src/acc.py::within",
        "path": "src/acc.py",
        "line": 1,
        "end": "downstream",
        "label": "symbol",
        "title": "within",
        "text": 'def within(value):\n    """Check one point against [[REQ-ACC-001]]."""\n    return value',
        "cut": False,
    }
    assert page["diffs"] == []


def test_a_suspect_links_page_shows_the_change_as_diff_lines(tmp_path: Path, open_editor: OpenEditor) -> None:
    """The review page of a suspect link shows what changed in its cause since the last review, line by line.

    Tests [[REQ-EDT-003]] and [[REQ-CLR-005]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is. The
    # repository is open in an editor, and the link has been accepted from the panel.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)
    editor.request("cairn/accept", THE_LINK)

    # Step: in the editor, change `larger` to `smaller` in the requirement's statement, and save the page. Then ask
    # for the link's page.
    editor.save("docs/spec/accuracy.md", SPEC.replace("larger", "smaller"))
    page = editor.request("cairn/linkDetail", THE_LINK)

    # Expected: the link is suspect and needs a clearance. The page gives the change to the requirement line by line:
    # the two lines that stayed, the line that was removed and the line that was added. It also says why the link
    # waits, naming the rule.
    assert (page["kind"], page["state"]) == ("suspect", "needs clearance")
    (diff,) = page["diffs"]
    assert diff["nodeId"] == "REQ-ACC-001"
    assert diff["lines"] == [
        {"tag": "same", "text": "### Tolerance rule {#REQ-ACC-001}"},
        {"tag": "same", "text": ""},
        {"tag": "removed", "text": "Apply the larger tolerance."},
        {"tag": "added", "text": "Apply the smaller tolerance."},
    ]
    assert "the rule for implements at the upstream end says suspect" in page["explanation"]


def test_the_panel_can_show_the_reviewed_version_next_to_the_current_one(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """After a requirement changes, the panel can fetch its text as reviewed and as it is now, for VS Code's diff.

    Tests [[REQ-EDT-003]] and [[REQ-CLR-005]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is. The
    # repository is open in an editor, and the link has been accepted from the panel.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)
    editor.request("cairn/accept", THE_LINK)

    # Step: in the editor, change `larger` to `smaller` in the requirement's statement, and save the page. Then ask
    # for the panel's list.
    editor.save("docs/spec/accuracy.md", SPEC.replace("larger", "smaller"))
    (item,) = editor.request("cairn/reviewItems", {})

    # Expected: the link is suspect, and the list names what changed: the requirement, at the link's upstream end,
    # with the fingerprint it had when the link was reviewed.
    (change,) = item["changes"]
    assert (item["kind"], change["nodeId"], change["end"]) == ("suspect", "REQ-ACC-001", "upstream")

    # Step: ask for the text kept under that fingerprint, and for the requirement's text now, as the panel does to
    # show the two side by side.
    reviewed = editor.request("cairn/snapshotText", {"fingerprint": change["before"]})
    current = editor.request("cairn/nodeText", {"id": "REQ-ACC-001"})

    # Expected: the requirement as it was reviewed, and as it is now.
    assert reviewed == "### Tolerance rule {#REQ-ACC-001}\n\nApply the larger tolerance."
    assert current == "### Tolerance rule {#REQ-ACC-001}\n\nApply the smaller tolerance."


def test_a_links_page_lists_the_other_links_of_its_cause_so_they_can_be_opened(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """The page of a link lists the other links under the same cause, each with both of its ends.

    Tests [[REQ-EDT-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. The repository is open in an editor.
    make_repository(tmp_path, FILES)
    editor = open_editor(tmp_path)

    # Step: in the editor, make a new file, `src/other.py`, with a second function that links the requirement, and
    # save it. Then ask for the page of the first function's link.
    editor.save("src/other.py", ANOTHER_FUNCTION)
    page = editor.request("cairn/linkDetail", THE_LINK)

    # Expected: the page lists one other link under the same cause: the second function's, with both of its ends.
    (other,) = page["siblings"]
    assert other["relation"] == "implements"
    assert other["downstream"] == {"id": "src/other.py::also", "path": "src/other.py", "line": 1}
    assert other["upstream"] == {"id": "REQ-ACC-001", "path": "docs/spec/accuracy.md", "line": 3}


def test_a_link_that_does_not_wait_has_no_page(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Asking for the page of a link that waits for nobody answers with the reason instead of failing.

    Tests [[REQ-EDT-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is. The
    # repository is open in an editor, and the link has been accepted from the panel, so it does not wait.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)
    editor.request("cairn/accept", THE_LINK)

    # Step: ask for the link's page.
    answer = editor.request("cairn/linkDetail", THE_LINK)

    # Expected: an answer that says nothing waits between the two, and no page.
    assert answer == {"error": "nothing waits for review between 'src/acc.py::within' and 'REQ-ACC-001'"}


# Accepting and rejecting.


def test_accepting_from_the_panel_records_the_review(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Accepting a link from the panel records it as reviewed, so it no longer waits.

    Tests [[REQ-EDT-003]] and [[REQ-CLR-004]].
    """
    # Setup: a repository with a requirement and a function that implements it. The link has not been reviewed. Git
    # knows who the reviewer is, and the repository is open in an editor.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)

    # Step: accept the link from the panel. Then ask for the panel's list.
    answer = editor.request("cairn/accept", THE_LINK)
    items_after = editor.request("cairn/reviewItems", {})

    # Expected: the panel is told what was accepted, and nothing waits any more. `cairn.lock` records the link as
    # reviewed by the person git names.
    assert answer == {"message": "Accepted src/acc.py::within implements REQ-ACC-001."}
    assert items_after == []
    (entry,) = tomllib.loads(read_file(tmp_path, "cairn.lock"))["link"]
    assert (entry["downstream"], entry["upstream"]) == ("src/acc.py::within", "REQ-ACC-001")
    assert entry["reviewed_by"] == "Reviewer <reviewer@example.invalid>"


def test_accepting_a_cause_from_the_panel_accepts_every_ready_link_under_it(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """Accepting a whole cause from the panel accepts every link under it that is ready for review.

    Tests [[REQ-EDT-003]].
    """
    # Setup: a repository with a requirement and two functions that implement it, in two files. Neither link has been
    # reviewed. Git knows who the reviewer is, and the repository is open in an editor.
    make_repository(tmp_path, {**FILES, "src/other.py": ANOTHER_FUNCTION})
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)

    # Step: accept the cause `REQ-ACC-001` from the panel. Then ask for the panel's list.
    answer = editor.request("cairn/acceptCause", {"cause": "REQ-ACC-001"})
    items_after = editor.request("cairn/reviewItems", {})

    # Expected: the panel is told two items were accepted, and nothing waits any more.
    assert answer == {"message": "Accepted 2 items under REQ-ACC-001."}
    assert items_after == []


def test_rejecting_from_the_panel_returns_the_link_to_needing_a_clearance(
    tmp_path: Path, open_editor: OpenEditor
) -> None:
    """Rejecting a clearance from the panel, with a note, returns the link to needing a clearance and keeps the note.

    Tests [[REQ-EDT-003]] and [[REQ-CLR-004]].
    """
    # Setup: a repository with a requirement and a function that implements it. Git knows who the reviewer is. The
    # repository is open in an editor, and the link has been accepted from the panel. Then, in the editor, `larger`
    # was changed to `smaller` in the requirement's statement and the page was saved, and the link was cleared on the
    # command line with `cairn clear src/acc.py::within REQ-ACC-001 --kind no-impact --reason "the tolerance is
    # applied by the caller"`.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)
    editor.request("cairn/accept", THE_LINK)
    editor.save("docs/spec/accuracy.md", SPEC.replace("larger", "smaller"))
    cairn(
        tmp_path,
        "clear",
        "src/acc.py::within",
        "REQ-ACC-001",
        "--kind",
        "no-impact",
        "--reason",
        "the tolerance is applied by the caller",
    )

    # Step: reject the clearance from the panel, with the note `the caller does not apply it`. Then ask for the
    # panel's list.
    answer = editor.request(
        "cairn/reject",
        {
            "first": "src/acc.py::within",
            "second": "REQ-ACC-001",
            "relation": "implements",
            "note": "the caller does not apply it",
        },
    )
    (item,) = editor.request("cairn/reviewItems", {})

    # Expected: the panel is told what was rejected. The link needs a clearance again: its clearance is gone, and the
    # note is shown with who rejected it.
    assert answer == {"message": "Rejected the clearance of src/acc.py::within implements REQ-ACC-001."}
    assert (item["state"], item["clearance"]) == ("needs clearance", None)
    assert item["rejection"].startswith("the caller does not apply it (Reviewer <reviewer@example.invalid>, ")


def test_a_refused_action_answers_with_the_reason(tmp_path: Path, open_editor: OpenEditor) -> None:
    """Rejecting a link that has no clearance answers with an error that says why, instead of failing the request.

    Tests [[REQ-EDT-003]].
    """
    # Setup: a repository with a requirement and a function that implements it. The link is new, so it has no
    # clearance. Git knows who the reviewer is, and the repository is open in an editor.
    make_repository(tmp_path, FILES)
    set_git_identity(tmp_path)
    editor = open_editor(tmp_path)

    # Step: reject the link from the panel, with the note `looks wrong`.
    answer = editor.request(
        "cairn/reject",
        {"first": "src/acc.py::within", "second": "REQ-ACC-001", "relation": "implements", "note": "looks wrong"},
    )

    # Expected: an answer that says the link has no clearance to reject, and what to do instead.
    assert answer == {
        "error": "src/acc.py::within implements REQ-ACC-001 has no clearance to reject; fix the link instead"
    }
