"""Tests for reading `cairn.toml`."""

import re
from pathlib import Path

import pytest

from cairn.config import ConfigError, SourceMode, find_root, load_config


def write_config(root: Path, text: str) -> None:
    (root / "cairn.toml").write_text(text, encoding="utf-8")


def test_sources_are_read_from_the_config(tmp_path: Path) -> None:
    """A source has an id, a path, a mode and an ID pattern. Tests [[REQ-SRC-001]] and [[REQ-SRC-002]]."""
    (tmp_path / "requirements").mkdir()
    write_config(
        tmp_path,
        """
docs_root = "docs"

[[source]]
id = "srs"
path = "requirements"
mode = "read-only"
id_pattern = 'SRS-\\d+'
""",
    )

    config = load_config(tmp_path)

    source = config.sources[0]
    assert source.id == "srs"
    assert source.mode is SourceMode.READ_ONLY
    assert source.matches("SRS-104")
    assert not source.matches("SRS-104.r1")
    assert config.source_for("requirements/flow.md") is source


def test_an_unknown_mode_is_an_error(tmp_path: Path) -> None:
    """Only `read-only` and `editable` are modes. Tests [[REQ-SRC-002]]."""
    (tmp_path / "spec").mkdir()
    write_config(tmp_path, '[[source]]\nid = "spec"\npath = "spec"\nmode = "frozen"\nid_pattern = "R-\\\\d+"\n')

    with pytest.raises(ConfigError, match="mode 'frozen'"):
        load_config(tmp_path)


def test_overlapping_sources_are_an_error(tmp_path: Path) -> None:
    """A requirement must belong to exactly one source, so source paths cannot overlap. Tests [[REQ-SRC-004]]."""
    (tmp_path / "spec" / "inner").mkdir(parents=True)
    write_config(
        tmp_path,
        """
[[source]]
id = "outer"
path = "spec"
mode = "editable"
id_pattern = 'A-\\d+'

[[source]]
id = "inner"
path = "spec/inner"
mode = "editable"
id_pattern = 'B-\\d+'
""",
    )

    with pytest.raises(ConfigError, match="overlap"):
        load_config(tmp_path)


SOURCE = """
[[source]]
id = "spec"
path = "spec"
mode = "editable"
id_pattern = 'R-\\d+'
"""


def test_the_root_is_the_nearest_folder_with_a_config(tmp_path: Path) -> None:
    """Tests [[REQ-SRC-001]]."""
    (tmp_path / "docs" / "spec").mkdir(parents=True)
    write_config(tmp_path, "")

    assert find_root(tmp_path / "docs" / "spec") == tmp_path


def test_no_config_above_the_start_is_an_error(tmp_path: Path) -> None:
    """Tests [[REQ-SRC-001]]."""
    with pytest.raises(ConfigError, match="no cairn.toml found"):
        find_root(tmp_path)
    with pytest.raises(ConfigError, match="does not exist"):
        load_config(tmp_path)


def test_a_config_that_is_not_toml_is_an_error(tmp_path: Path) -> None:
    """Tests [[REQ-SRC-001]]."""
    write_config(tmp_path, "[[source]\n")

    with pytest.raises(ConfigError, match="not valid TOML"):
        load_config(tmp_path)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (('mode = "editable"\n', ""), "has no 'mode'"),
        (("'R-\\d+'", "'R-('"), "invalid id_pattern"),
        (('path = "spec"', 'path = "missing"'), "path 'missing', which does not exist"),
    ],
)
def test_a_source_must_be_complete_and_valid(tmp_path: Path, change: tuple[str, str], expected: str) -> None:
    """Every source has an id, a path that exists, a mode and a valid ID pattern. Tests [[REQ-SRC-001]]."""
    (tmp_path / "spec").mkdir()
    old, new = change
    write_config(tmp_path, SOURCE.replace(old, new))

    with pytest.raises(ConfigError, match=re.escape(expected)):
        load_config(tmp_path)


def test_two_sources_with_the_same_id_are_an_error(tmp_path: Path) -> None:
    """Tests [[REQ-SRC-004]]."""
    (tmp_path / "spec").mkdir()
    (tmp_path / "more").mkdir()
    write_config(tmp_path, SOURCE + SOURCE.replace('path = "spec"', 'path = "more"'))

    with pytest.raises(ConfigError, match="more than one source has the id 'spec'"):
        load_config(tmp_path)
