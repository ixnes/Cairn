"""Internal tests that run the command line: cairn's check of its own repository, and a file it cannot read.

The requirement tests of the command line are in the other files of this folder, one per area of the spec.
"""

from pathlib import Path

import pytest

from cairn.cli import EXIT_OK, EXIT_PROBLEMS, main
from support import CONFIG, make_repository

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def test_cairn_passes_its_own_check(capsys: pytest.CaptureFixture[str]) -> None:
    """Cairn's own spec, docs, code and tests are linked and pass `cairn check` with no errors.

    Internal: keeps cairn's own repository honest, so a doc or code change that breaks a link fails the tests. It is a
    practice of how cairn is built, not a requirement of what it does.
    """
    exit_code = main(["--root", str(REPOSITORY_ROOT), "check"])

    output = capsys.readouterr().out
    assert exit_code == EXIT_OK, output
    assert "0 errors" in output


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
