"""Tests for the command line, on real repositories."""

from pathlib import Path

import pytest

from cairn.cli import EXIT_CANNOT_RUN, EXIT_OK, EXIT_PROBLEMS, main
from support import CONFIG, make_repository

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def test_check_fails_on_a_broken_link(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`cairn check` reports a link whose target does not exist, with its file and line, and exits with 1.

    Tests [[REQ-LNK-004]].
    """
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/a.md": "### A {#REQ-A-001}\n\nSee [[REQ-A-002]].\n"})

    exit_code = main(["--root", str(tmp_path), "check"])

    assert exit_code == EXIT_PROBLEMS
    assert "docs/spec/a.md:3: error: link target 'REQ-A-002' does not exist" in capsys.readouterr().out


def test_show_describes_a_node_and_its_links(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`cairn show` prints a requirement's statement and the code that implements it, with where the link is written.

    Tests [[REQ-LNK-005]].
    """
    make_repository(
        tmp_path,
        {
            "cairn.toml": CONFIG,
            "docs/spec/a.md": "### A {#REQ-A-001}\n\nDo the thing.\n",
            "src/thing.py": '"""Does the thing: [[REQ-A-001]]."""\n',
        },
    )

    exit_code = main(["--root", str(tmp_path), "show", "REQ-A-001"])

    output = capsys.readouterr().out
    assert exit_code == EXIT_OK
    assert "Do the thing." in output
    assert "implemented by src/thing.py  (written at src/thing.py:1)" in output


def test_cairn_passes_its_own_check(capsys: pytest.CaptureFixture[str]) -> None:
    """Cairn's own spec, docs, code and tests are linked and pass `cairn check` with no errors.

    Internal: keeps cairn's own repository honest, so a doc or code change that breaks a link fails the tests. It is a
    practice of how cairn is built, not a requirement of what it does.
    """
    exit_code = main(["--root", str(REPOSITORY_ROOT), "check"])

    output = capsys.readouterr().out
    assert exit_code == EXIT_OK, output
    assert "0 errors" in output


def test_show_with_an_unknown_id_suggests_close_ones(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`cairn show` given an ID that does not exist suggests the closest existing IDs and exits with 1.

    Tests [[REQ-LNK-004]].
    """
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/a.md": "### A {#REQ-A-001}\n\nDo the thing.\n"})

    exit_code = main(["--root", str(tmp_path), "show", "REQ-A-01"])

    assert exit_code == EXIT_PROBLEMS
    assert "cairn: no node with ID 'REQ-A-01'; did you mean 'REQ-A-001'?" in capsys.readouterr().err


def test_cairn_cannot_run_outside_a_git_repository(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Outside a git repository, cairn says it cannot list the files and exits with code 2.

    Internal: the exit code and the need for git are pinned by this test only; they become a requirement if something
    comes to rely on them (open question 4 on [[changes/approach]]).
    """
    (tmp_path / "docs" / "spec").mkdir(parents=True)
    (tmp_path / "cairn.toml").write_text(CONFIG, encoding="utf-8")

    exit_code = main(["--root", str(tmp_path), "check"])

    assert exit_code == EXIT_CANNOT_RUN
    assert "cairn: cannot list files in" in capsys.readouterr().err


def test_cairn_cannot_run_without_a_config(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """With no `cairn.toml` in the folder or above it, cairn says so and exits with code 2.

    Tests [[REQ-SRC-001]].
    """
    exit_code = main(["--root", str(tmp_path), "check"])

    assert exit_code == EXIT_CANNOT_RUN
    assert "no cairn.toml found" in capsys.readouterr().err


def test_a_file_that_is_not_utf8_is_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A file that is not UTF-8 is reported as an error, and the rest of the repository is still checked.

    Internal: what cairn does with a file it cannot decode is decided by no requirement; this pins down that one bad
    file does not hide the findings in the others.
    """
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/a.md": "### A {#REQ-A-001}\n\nSee [[REQ-A-002]].\n"})
    (tmp_path / "docs" / "latin1.md").write_bytes("Größe".encode("latin-1"))

    exit_code = main(["--root", str(tmp_path), "check"])

    output = capsys.readouterr().out
    assert exit_code == EXIT_PROBLEMS
    assert "docs/latin1.md:1: error: file is not valid UTF-8" in output
    assert "docs/spec/a.md:3: error: link target 'REQ-A-002' does not exist" in output


def test_a_test_that_links_nothing_fails_the_check(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`cairn check` fails on a test that neither links a requirement nor is marked internal, naming the test.

    Tests [[REQ-LNK-014]].
    """
    test_file = 'def test_it():\n    """It works."""\n'
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/a.md": "# A\n", "tests/test_it.py": test_file})

    exit_code = main(["--root", str(tmp_path), "check"])

    assert exit_code == EXIT_PROBLEMS
    assert "tests/test_it.py:1: error: test 'tests/test_it.py::test_it' links no requirement" in capsys.readouterr().out


def test_show_lists_the_claim_of_each_linked_test(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """`cairn show` on a requirement prints, under each test linked to it, the test's claim.

    Tests [[REQ-QRY-016]].
    """
    test_file = 'def test_it():\n    """The thing is done.\n\n    Tests [[REQ-A-001]].\n    """\n'
    make_repository(
        tmp_path,
        {"cairn.toml": CONFIG, "docs/spec/a.md": "### A {#REQ-A-001}\n\nDo it.\n", "tests/test_it.py": test_file},
    )

    main(["--root", str(tmp_path), "show", "REQ-A-001"])

    lines = capsys.readouterr().out.splitlines()
    tested_by = lines.index("  tested by tests/test_it.py::test_it  (written at tests/test_it.py:4)")
    assert lines[tested_by + 1] == "      claim: The thing is done."
