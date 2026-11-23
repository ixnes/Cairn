"""End-to-end tests for reviewing from the command line, on a real repository."""

import subprocess
from pathlib import Path

import pytest

from cairn.cli import EXIT_OK, EXIT_PROBLEMS, main
from support import CONFIG, make_repository, write_files

SPEC = "# Accuracy\n\n### Tolerance rule {#REQ-ACC-001}\n\nApply the larger tolerance.\n"
CODE = 'def within(value):\n    """Check one point against [[REQ-ACC-001]]."""\n    return value\n'


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "src/acc.py": CODE})
    for key, value in (("user.name", "Reviewer"), ("user.email", "reviewer@example.invalid")):
        subprocess.run(["git", "config", key, value], cwd=tmp_path, check=True)
    return tmp_path


def run(repository: Path, *arguments: str) -> int:
    return main(["--root", str(repository), *arguments])


def test_accepting_a_cause_reviews_every_added_link_under_it(
    repository: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """`cairn accept --cause` reviews every added link under a requirement, after which nothing waits.

    Tests [[REQ-CLR-004]] and [[REQ-CLR-006]].
    """
    assert run(repository, "accept", "--cause", "REQ-ACC-001") == EXIT_OK
    run(repository, "status")

    output = capsys.readouterr().out
    assert "Accepted 1 link." in output
    assert "Every tracked link is reviewed and nothing has changed since." in output
    assert (repository / "cairn.lock").exists()


def test_a_changed_requirement_is_cleared_then_reviewed_with_its_diff(
    repository: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """After a requirement changes, its link must be cleared before review, and review shows the reason and the diff.

    Tests [[REQ-CLR-001]] and [[REQ-CLR-005]].
    """
    run(repository, "accept", "--cause", "REQ-ACC-001")
    write_files(repository, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    capsys.readouterr()

    refused = run(repository, "accept", "REQ-ACC-001", "src/acc.py::within")
    run(
        repository, "clear", "REQ-ACC-001", "src/acc.py::within", "--kind", "updated", "--reason", "now the smaller one"
    )
    run(repository, "review")

    captured = capsys.readouterr()
    assert refused == EXIT_PROBLEMS
    assert "needs clearance" in captured.err
    assert "cleared updated by Reviewer <reviewer@example.invalid>: now the smaller one" in captured.out
    assert "-Apply the larger tolerance." in captured.out
    assert "+Apply the smaller tolerance." in captured.out


def test_clearing_a_cause_clears_every_link_under_it_as_the_actor(
    repository: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """`cairn clear --cause` clears every link under a cause that needs one, recording the actor from `CAIRN_ACTOR`.

    Tests [[REQ-CLR-008]] and [[REQ-CLR-009]].
    """
    write_files(repository, {"src/other.py": 'def also(value):\n    """Also [[REQ-ACC-001]]."""\n'})
    run(repository, "accept", "--cause", "REQ-ACC-001")
    write_files(repository, {"docs/spec/accuracy.md": SPEC.replace("larger", "smaller")})
    monkeypatch.setenv("CAIRN_ACTOR", "Claude Code")
    capsys.readouterr()

    exit_code = run(repository, "clear", "--cause", "REQ-ACC-001", "--kind", "no-impact", "--reason", "wording only")
    run(repository, "review")

    output = capsys.readouterr().out
    assert exit_code == EXIT_OK
    assert output.count("Cleared ") == 2
    assert output.count("cleared no-impact by Claude Code for Reviewer <reviewer@example.invalid>") == 2
