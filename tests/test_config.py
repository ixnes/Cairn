"""Tests for reading `cairn.toml`."""

from pathlib import Path

import pytest

from cairn.config import ConfigError, SourceMode, load_config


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
