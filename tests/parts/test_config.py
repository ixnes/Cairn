"""Tests for reading `cairn.toml`: finding it, and each field of a source."""

from pathlib import Path

import pytest

from cairn.config import Config, ConfigError, SourceMode, find_root, load_config

# A valid source, field by field. A test changes one field, or leaves it out with None.
FIELDS = {"id": "spec", "path": "spec", "mode": "editable", "id_pattern": "R-\\d+"}


def write_config(root: Path, text: str) -> None:
    (root / "cairn.toml").write_text(text, encoding="utf-8")


def source_toml(**changes: str | None) -> str:
    """Return a `[[source]]` table with the given fields changed, and those set to None left out."""
    fields = {**FIELDS, **changes}
    lines = ["[[source]]"]
    for key, value in fields.items():
        if value is not None:
            # A TOML literal string, so a pattern's backslashes stay as written.
            lines.append(f"{key} = '{value}'")
    return "\n".join(lines) + "\n"


def load_source(root: Path, **changes: str | None) -> Config:
    """Write a config with one source, its fields changed as given, and load it. The folder `spec` exists."""
    (root / "spec").mkdir(exist_ok=True)
    write_config(root, source_toml(**changes))
    return load_config(root)


# Finding and reading the file.


def test_the_root_is_the_nearest_folder_with_a_config(tmp_path: Path) -> None:
    """Cairn's root is the nearest folder at or above the start that holds a `cairn.toml`.

    Internal: which `cairn.toml` cairn uses is tested through the command line in `tests/requirements/test_sources.py`;
    this checks `find_root` alone.
    """
    (tmp_path / "docs" / "spec").mkdir(parents=True)
    write_config(tmp_path, "")

    assert find_root(tmp_path / "docs" / "spec") == tmp_path


def test_no_config_above_the_start_is_an_error(tmp_path: Path) -> None:
    """With no `cairn.toml` at or above the start, finding the root fails and says so.

    Internal: what cairn does without a `cairn.toml` is tested through the command line in
    `tests/requirements/test_commands.py`; this checks the error `find_root` raises.
    """
    with pytest.raises(ConfigError, match="no cairn.toml found"):
        find_root(tmp_path)


def test_loading_a_missing_config_is_an_error(tmp_path: Path) -> None:
    """Loading the config from a folder without `cairn.toml` fails and says the file does not exist.

    Internal: the command line finds the config before it loads it, so it never asks for this; pins down what
    `load_config` does when it is called on a folder without one.
    """
    with pytest.raises(ConfigError, match="does not exist"):
        load_config(tmp_path)


def test_a_config_that_is_not_toml_is_an_error(tmp_path: Path) -> None:
    """A `cairn.toml` that is not valid TOML is refused, saying so.

    Internal: tested through the command line in `tests/requirements/test_commands.py`; this checks the error
    `load_config` raises.
    """
    write_config(tmp_path, "[[source]\n")

    with pytest.raises(ConfigError, match="not valid TOML"):
        load_config(tmp_path)


@pytest.mark.parametrize("field", ["id", "path", "mode", "id_pattern"])
def test_a_source_field_that_is_not_text_is_refused(tmp_path: Path, field: str) -> None:
    """A source field written as something other than text, such as a number, is refused, naming the field.

    Internal: no requirement says what happens to a source field that is not text; pins down that it is refused by name,
    rather than failing later in a way that is harder to read.
    """
    (tmp_path / "spec").mkdir()
    text = source_toml().replace(f"{field} = '{FIELDS[field]}'", f"{field} = 5")
    write_config(tmp_path, text)

    with pytest.raises(ConfigError, match=f"has {field} = 5, which is not text"):
        load_config(tmp_path)


# id


def test_a_sources_id_is_read(tmp_path: Path) -> None:
    """A source's `id` is read as written.

    Internal: where a source's `id` shows is tested through the command line in `tests/requirements/test_sources.py`;
    this checks the config `load_config` returns.
    """
    assert load_source(tmp_path, id="srs").sources[0].id == "srs"


def test_a_source_without_an_id_is_refused(tmp_path: Path) -> None:
    """A source with no `id` is refused, naming the missing field.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    with pytest.raises(ConfigError, match="has no 'id'"):
        load_source(tmp_path, id=None)


def test_two_sources_with_the_same_id_are_refused(tmp_path: Path) -> None:
    """Two sources with the same `id` are refused, naming the ID.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    (tmp_path / "spec").mkdir()
    (tmp_path / "more").mkdir()
    write_config(tmp_path, source_toml() + source_toml(path="more"))

    with pytest.raises(ConfigError, match="more than one source has the id 'spec'"):
        load_config(tmp_path)


# path


def test_a_file_under_a_folder_path_belongs_to_the_source(tmp_path: Path) -> None:
    """When a source's `path` is a folder, every file under it belongs to the source, and files outside it do not.

    Internal: which files belong to a source is tested through the command line in `tests/requirements/test_sources.py`;
    this checks `Config.source_for` alone.
    """
    config = load_source(tmp_path)

    assert config.source_for("spec/deeper/flow.md") is config.sources[0]
    assert config.source_for("docs/flow.md") is None


def test_a_source_path_can_be_a_single_file(tmp_path: Path) -> None:
    """A source's `path` can name one file, which then belongs to the source.

    Internal: which files belong to a source is tested through the command line in `tests/requirements/test_sources.py`;
    this checks `Config.source_for` alone.
    """
    (tmp_path / "requirements.md").write_text("# Requirements\n", encoding="utf-8")

    config = load_source(tmp_path, path="requirements.md")

    assert config.source_for("requirements.md") is config.sources[0]


def test_a_source_without_a_path_is_refused(tmp_path: Path) -> None:
    """A source with no `path` is refused, naming the missing field.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    with pytest.raises(ConfigError, match="has no 'path'"):
        load_source(tmp_path, path=None)


def test_a_source_whose_path_does_not_exist_is_refused(tmp_path: Path) -> None:
    """A source whose `path` does not exist is refused, naming the path.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    with pytest.raises(ConfigError, match="path 'missing', which does not exist"):
        load_source(tmp_path, path="missing")


def test_overlapping_sources_are_an_error(tmp_path: Path) -> None:
    """Two sources whose paths overlap are refused, so a requirement belongs to exactly one source.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    (tmp_path / "spec" / "inner").mkdir(parents=True)
    write_config(tmp_path, source_toml(id="outer") + source_toml(id="inner", path="spec/inner"))

    with pytest.raises(ConfigError, match="overlap"):
        load_config(tmp_path)


# mode


@pytest.mark.parametrize(("written", "mode"), [("read-only", SourceMode.READ_ONLY), ("editable", SourceMode.EDITABLE)])
def test_both_modes_are_accepted(tmp_path: Path, written: str, mode: SourceMode) -> None:
    """A source's `mode` can be `read-only` or `editable`.

    Internal: tested through the command line in `tests/requirements/test_sources.py`; this checks the mode
    `load_config` returns.
    """
    assert load_source(tmp_path, mode=written).sources[0].mode is mode


def test_a_source_without_a_mode_is_refused(tmp_path: Path) -> None:
    """A source with no `mode` is refused, naming the missing field.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    with pytest.raises(ConfigError, match="has no 'mode'"):
        load_source(tmp_path, mode=None)


def test_an_unknown_mode_is_refused(tmp_path: Path) -> None:
    """A source whose mode is neither `read-only` nor `editable` is refused, naming the mode and the allowed ones.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    with pytest.raises(ConfigError, match="mode 'frozen'; use one of: read-only, editable"):
        load_source(tmp_path, mode="frozen")


# id_pattern


def test_a_requirement_id_must_match_the_pattern_in_full(tmp_path: Path) -> None:
    """A requirement ID matches a source's `id_pattern` only when the whole ID matches, not a prefix of it.

    Internal: matching in full is tested through the command line in `tests/requirements/test_sources.py`; this checks
    `Source.matches` alone.
    """
    source = load_source(tmp_path, id_pattern="SRS-\\d+").sources[0]

    assert source.matches("SRS-104")
    assert not source.matches("SRS-104.r1")


def test_a_source_without_an_id_pattern_is_refused(tmp_path: Path) -> None:
    """A source with no `id_pattern` is refused, naming the missing field.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    with pytest.raises(ConfigError, match="has no 'id_pattern'"):
        load_source(tmp_path, id_pattern=None)


def test_an_id_pattern_that_does_not_compile_is_refused(tmp_path: Path) -> None:
    """A source whose `id_pattern` is not a valid regular expression is refused, saying so.

    Internal: the refusal is tested through the command line in `tests/requirements/test_sources.py`; this checks the
    error `load_config` raises.
    """
    with pytest.raises(ConfigError, match="invalid id_pattern"):
        load_source(tmp_path, id_pattern="R-(")
