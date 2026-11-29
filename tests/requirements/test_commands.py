"""Requirement tests for how every command behaves on the command line.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]).
"""

from pathlib import Path

import pytest

from support import CONFIG, cairn, commit_all, make_repository, write_files

SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""


def test_without_a_config_cairn_says_so_and_does_not_run(tmp_path: Path) -> None:
    """With no `cairn.toml` in the folder or above it, cairn says so on standard error and exits with code 2.

    Tests [[REQ-CMD-001]].
    """
    # Setup: an empty folder, with no `cairn.toml` in it or in any folder above it.

    # Step: in that folder, run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says on standard error that it found no `cairn.toml`, prints nothing else, and exits with code 2.
    assert "cairn: no cairn.toml found in" in result.error
    assert result.output == ""
    assert result.exit_code == 2


def test_a_config_that_is_not_valid_toml_stops_cairn(tmp_path: Path) -> None:
    """A `cairn.toml` that is not valid TOML stops cairn, which names the file on standard error and exits with code 2.

    Tests [[REQ-CMD-001]].
    """
    # Setup: a repository whose `cairn.toml` holds one line, an opening `[[source]` that is never closed.
    make_repository(tmp_path, {"cairn.toml": "[[source]\n", "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says on standard error that `cairn.toml` is not valid TOML, and exits with code 2.
    assert "cairn.toml is not valid TOML" in result.error
    assert result.output == ""
    assert result.exit_code == 2


A_MODE_CAIRN_REFUSES = """\
[[source]]
id = "spec"
path = "docs/spec"
mode = "locked"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_a_config_that_declares_something_cairn_refuses_stops_every_command(tmp_path: Path) -> None:
    """A `cairn.toml` that cairn refuses stops a command other than `check` in the same way, naming what is at fault.

    Tests [[REQ-CMD-001]].
    """
    # Setup: a repository whose `cairn.toml` declares a source with the mode `locked`, which cairn does not accept.
    make_repository(tmp_path, {"cairn.toml": A_MODE_CAIRN_REFUSES, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn status`.
    result = cairn(tmp_path, "status")

    # Expected: cairn names the source and its mode on standard error, prints nothing else, and exits with code 2.
    assert "cairn: source 'spec' has mode 'locked'" in result.error
    assert result.output == ""
    assert result.exit_code == 2


def test_without_git_cairn_says_git_is_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """On a machine where git cannot be run, cairn says git is missing on standard error and exits with code 2.

    Tests [[REQ-CMD-001]].
    """
    # Setup: a repository, and then a `PATH` with nothing on it, so that `git` cannot be found.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})
    monkeypatch.setenv("PATH", "")

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says on standard error that git is not installed or not on the PATH, and exits with code 2.
    assert "cairn: git is not installed or not on the PATH" in result.error
    assert result.output == ""
    assert result.exit_code == 2


def test_outside_a_git_repository_cairn_says_it_cannot_list_the_files(tmp_path: Path) -> None:
    """In a folder that is not in a git repository, cairn says it cannot list the files and exits with code 2.

    Tests [[REQ-CMD-001]].
    """
    # Setup: a folder with a `cairn.toml` and a spec page, in which `git init` was never run.
    write_files(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says on standard error that it cannot list the files, with git's reason, and exits with code 2.
    assert "cairn: cannot list files in" in result.error
    assert "not a git repository" in result.error
    assert result.exit_code == 2


def test_a_lock_file_that_cannot_be_read_stops_the_command(tmp_path: Path) -> None:
    """With a `cairn.lock` that is not valid TOML, a command that needs it says so and exits with code 2.

    Tests [[REQ-CMD-001]].
    """
    # Setup: a repository whose `cairn.lock` holds one line, an opening `[[link]` that is never closed.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "cairn.lock": "[[link]\n"})

    # Step: run `cairn status`.
    result = cairn(tmp_path, "status")

    # Expected: cairn says on standard error that `cairn.lock` is not valid TOML, and exits with code 2.
    assert "cairn.lock is not valid TOML" in result.error
    assert result.output == ""
    assert result.exit_code == 2


def test_diff_with_a_revision_git_does_not_know_cannot_run(tmp_path: Path) -> None:
    """`cairn diff` with a revision git does not know says so, with git's reason, and exits with code 2.

    Tests [[REQ-CMD-001]].
    """
    # Setup: a repository with one commit, and no branch or tag called `no-such-branch`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})
    commit_all(tmp_path, "first")

    # Step: run `cairn diff no-such-branch`.
    result = cairn(tmp_path, "diff", "no-such-branch")

    # Expected: cairn passes on git's complaint about the revision on standard error, and exits with code 2.
    assert "cairn: git worktree failed" in result.error
    assert "no-such-branch" in result.error
    assert result.exit_code == 2


A_LINK_TO_NOTHING = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance. See [[REQ-ACC-002]].
"""


def test_a_run_that_completes_and_finds_errors_exits_with_code_1_not_2(tmp_path: Path) -> None:
    """A run that completes and finds errors exits with code 1, so code 2 always means cairn could not run.

    Tests [[REQ-CMD-001]].
    """
    # Setup: a repository whose spec page links a requirement that does not exist.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": A_LINK_TO_NOTHING})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: the broken link is reported on standard output, nothing is on standard error, and the exit code is 1.
    assert "docs/spec/accuracy.md:5: error: link target 'REQ-ACC-002' does not exist" in result.output
    assert result.error == ""
    assert result.exit_code == 1


def test_a_command_line_cairn_cannot_understand_is_refused_with_exit_code_2(tmp_path: Path) -> None:
    """A command line cairn cannot understand is refused on standard error with exit code 2, before anything runs.

    Tests [[REQ-CMD-001]].
    """
    # Setup: a repository with a requirement.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn frobnicate`, a command cairn does not have.
    unknown_command = cairn(tmp_path, "frobnicate")

    # Expected: an error on standard error says `frobnicate` is not one of the commands; nothing else is printed, and
    # the exit code is 2.
    assert "cairn: error: argument command: invalid choice: 'frobnicate'" in unknown_command.error
    assert unknown_command.output == ""
    assert unknown_command.exit_code == 2

    # Step: run `cairn show`, without the ID that `show` needs.
    missing_argument = cairn(tmp_path, "show")

    # Expected: an error on standard error says the ID is required, and the exit code is 2.
    assert "cairn show: error: the following arguments are required: id" in missing_argument.error
    assert missing_argument.exit_code == 2

    # Step: run `cairn clear REQ-ACC-001 README.md --kind whatever --reason "two words"`, with a kind `clear` does
    # not take.
    wrong_value = cairn(tmp_path, "clear", "REQ-ACC-001", "README.md", "--kind", "whatever", "--reason", "two words")

    # Expected: an error on standard error says `whatever` is not one of the kinds, and the exit code is 2.
    assert "cairn clear: error: argument --kind: invalid choice: 'whatever'" in wrong_value.error
    assert wrong_value.exit_code == 2
