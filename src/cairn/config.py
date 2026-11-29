"""Reading `cairn.toml`, the configuration at the root of a repository.

The config names the docs root and declares the sources that requirements come from.

Design: [[design/reading#config]]
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path, PurePosixPath

from cairn.rules import DEFAULT_RULES, Rule, RuleError, with_overrides

CONFIG_FILE_NAME = "cairn.toml"


class ConfigError(Exception):
    """The config is missing or cannot be used."""


class SourceMode(StrEnum):
    """Whether requirements in a source may be edited in the repository: the modes of [[REQ-SRC-002]]."""

    READ_ONLY = "read-only"
    EDITABLE = "editable"


@dataclass(frozen=True)
class Source:
    """A folder or file of requirements.

    Attributes:
        id: The source's name.
        path: The folder or file, relative to the repository root, with `/` separators.
        mode: Whether its requirements may be edited in the repository.
        id_pattern: The pattern every requirement ID in the source matches in full.
    """

    id: str
    path: str
    mode: SourceMode
    id_pattern: re.Pattern[str]

    def contains(self, file_path: str) -> bool:
        """Return whether a repository-relative file path is inside this source.

        Every file under a source's path belongs to it ([[REQ-SRC-008]]).
        """
        return _is_within(file_path, self.path)

    def matches(self, requirement_id: str) -> bool:
        """Return whether a requirement ID matches this source's ID pattern in full ([[REQ-SRC-010]])."""
        return self.id_pattern.fullmatch(requirement_id) is not None


@dataclass(frozen=True)
class Config:
    """The configuration of one repository.

    Attributes:
        root: The repository root, where `cairn.toml` is.
        docs_root: The docs folder, relative to the root, with `/` separators.
        sources: The declared sources.
        rules: The rules table: the defaults with any `[[rule]]` overrides applied ([[REQ-RUL-001]]).
    """

    root: Path
    docs_root: str
    sources: tuple[Source, ...]
    rules: tuple[Rule, ...] = DEFAULT_RULES

    def source_for(self, file_path: str) -> Source | None:
        """Return the source a repository-relative file path belongs to, if any ([[REQ-SRC-004]])."""
        for source in self.sources:
            if source.contains(file_path):
                return source
        return None

    def page_id_for(self, file_path: str) -> str | None:
        """Return the page ID of a Markdown file under the docs root, or None for any other file.

        The page ID is the path under the docs root without `.md`: `docs/spec/links.md` is `spec/links`.
        """
        if not file_path.endswith(".md") or not _is_within(file_path, self.docs_root):
            return None
        relative = PurePosixPath(file_path).relative_to(self.docs_root)
        return relative.with_suffix("").as_posix()

    def looks_like_requirement_id(self, target: str) -> bool:
        """Return whether a link target matches any source's ID pattern."""
        return any(source.matches(target) for source in self.sources)


def find_root(start: Path) -> Path:
    """Return the nearest folder at or above `start` that contains `cairn.toml`.

    Implements [[REQ-SRC-001]]: cairn uses the nearest config; and [[REQ-CMD-001]]: when there is none, cairn cannot
    run.

    Raises:
        ConfigError: No folder above `start` has a `cairn.toml`.
    """
    for folder in [start, *start.parents]:
        if (folder / CONFIG_FILE_NAME).is_file():
            return folder
    raise ConfigError(f"no {CONFIG_FILE_NAME} found in {start} or any folder above it")


def load_config(root: Path) -> Config:
    """Read and check `cairn.toml` in the repository root.

    Implements [[REQ-CMD-001]]: a config that is missing, is not valid TOML or cannot be used stops cairn with a
    message saying what is wrong. The checks on each source are in `_read_source`.

    Raises:
        ConfigError: The file is missing, is not valid TOML, or declares something cairn cannot use: an unknown mode,
            an invalid ID pattern, a source path that does not exist, a repeated source ID, or sources that overlap.
    """
    config_path = root / CONFIG_FILE_NAME
    try:
        raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ConfigError(f"{config_path} does not exist") from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{config_path} is not valid TOML: {error}") from error

    docs_root = _normalize_path(raw.get("docs_root", "docs"))
    sources = tuple(_read_source(entry, root) for entry in raw.get("source", []))
    _check_source_ids_unique(sources)
    _check_sources_do_not_overlap(sources)
    try:
        rules = with_overrides(raw.get("rule", []))
    except RuleError as error:
        raise ConfigError(f"{config_path}: {error}") from error
    return Config(root=root, docs_root=docs_root, sources=sources, rules=rules)


def _read_source(entry: dict[str, str], root: Path) -> Source:
    """Return one `[[source]]`, refusing a field that is missing or cannot be used.

    Checks each field as its requirement says: `id` ([[REQ-SRC-007]]), `path` ([[REQ-SRC-008]]), `mode`
    ([[REQ-SRC-002]]) and `id_pattern` ([[REQ-SRC-010]]).
    """
    for key in ("id", "path", "mode", "id_pattern"):
        if key not in entry:
            raise ConfigError(f"a [[source]] in {CONFIG_FILE_NAME} has no {key!r}")
        # TOML can hold numbers, lists and tables too; every source field is text.
        if not isinstance(entry[key], str):
            raise ConfigError(f"a [[source]] in {CONFIG_FILE_NAME} has {key} = {entry[key]!r}, which is not text")

    source_id = entry["id"]
    try:
        mode = SourceMode(entry["mode"])
    except ValueError as error:
        allowed = ", ".join(mode.value for mode in SourceMode)
        raise ConfigError(f"source {source_id!r} has mode {entry['mode']!r}; use one of: {allowed}") from error

    try:
        id_pattern = re.compile(entry["id_pattern"])
    except re.error as error:
        raise ConfigError(f"source {source_id!r} has an invalid id_pattern: {error}") from error

    path = _normalize_path(entry["path"])
    if not (root / path).exists():
        raise ConfigError(f"source {source_id!r} has path {path!r}, which does not exist")

    return Source(id=source_id, path=path, mode=mode, id_pattern=id_pattern)


def _check_source_ids_unique(sources: tuple[Source, ...]) -> None:
    """Refuse two sources with the same `id` ([[REQ-SRC-007]])."""
    seen: set[str] = set()
    for source in sources:
        if source.id in seen:
            raise ConfigError(f"more than one source has the id {source.id!r}")
        seen.add(source.id)


def _check_sources_do_not_overlap(sources: tuple[Source, ...]) -> None:
    """Refuse source paths that overlap, so each file belongs to one source at most ([[REQ-SRC-004]])."""
    for index, first in enumerate(sources):
        for second in sources[index + 1 :]:
            if _is_within(first.path, second.path) or _is_within(second.path, first.path):
                raise ConfigError(f"sources {first.id!r} and {second.id!r} overlap: {first.path!r}, {second.path!r}")


def _normalize_path(path: str) -> str:
    return PurePosixPath(path.replace("\\", "/")).as_posix().rstrip("/")


def _is_within(path: str, folder_or_file: str) -> bool:
    return path == folder_or_file or path.startswith(folder_or_file + "/")
