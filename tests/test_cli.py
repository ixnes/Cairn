"""Tests for the command line, on real repositories."""

import subprocess
from pathlib import Path

import pytest

from cairn.cli import EXIT_OK, EXIT_PROBLEMS, main

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def make_repository(root: Path, files: dict[str, str]) -> None:
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")


CONFIG = """\
docs_root = "docs"

[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_check_fails_on_a_broken_link(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Tests [[REQ-LNK-004]]."""
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/a.md": "### A {#REQ-A-001}\n\nSee [[REQ-A-002]].\n"})

    exit_code = main(["--root", str(tmp_path), "check"])

    assert exit_code == EXIT_PROBLEMS
    assert "docs/spec/a.md:3: error: link target 'REQ-A-002' does not exist" in capsys.readouterr().out


def test_show_describes_a_node_and_its_links(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Tests [[REQ-LNK-005]]."""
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
    """Cairn's own spec, docs, code and tests are linked and pass `cairn check`. Tests [[REQ-USE-004]]."""
    exit_code = main(["--root", str(REPOSITORY_ROOT), "check"])

    output = capsys.readouterr().out
    assert exit_code == EXIT_OK, output
    assert "0 errors" in output
