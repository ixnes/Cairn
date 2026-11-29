"""Requirement tests for sources: where requirements come from, and what `cairn.toml` declares about each source.

Each test is laid out the way a tester would carry it out, as setup, steps and expected results
([[testing#requirement-tests]]). Where a test is about `cairn.toml`, the file it uses is written out above it.
"""

from pathlib import Path

from support import CONFIG, cairn, make_repository, write_files

# A spec page with one requirement, as the usual `cairn.toml` (`CONFIG`) expects it, in `docs/spec`.
SPEC = """\
# Accuracy

### Tolerance rule {#REQ-ACC-001}

Apply the larger tolerance.
"""


# Which config is used, and what a source is.


def test_cairn_uses_the_nearest_config_above_the_folder_it_runs_in(tmp_path: Path) -> None:
    """Run in a folder inside a repository, cairn uses the `cairn.toml` of the nearest folder above it.

    Tests [[REQ-SRC-001]].
    """
    # Setup: a folder with a `cairn.toml` that is not valid, and inside it a repository with a `cairn.toml` of its own.
    write_files(tmp_path, {"cairn.toml": "this is not a config\n"})
    repository = tmp_path / "project"
    make_repository(repository, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC})

    # Step: in the repository's `docs/spec` folder, run `cairn show REQ-ACC-001`.
    result = cairn(repository / "docs" / "spec", "show", "REQ-ACC-001")

    # Expected: the requirement is shown, so cairn used the repository's own `cairn.toml`, not the one further up.
    assert "REQ-ACC-001  (requirement in source spec)" in result.output
    assert result.exit_code == 0


NOTES = """\
# Notes

### Open point {#REQ-ACC-002}

Not decided yet.
"""


def test_a_heading_with_an_id_is_a_requirement_only_in_a_declared_source(tmp_path: Path) -> None:
    """A heading with an ID is a requirement when its file is in a declared source, and a doc section anywhere else.

    Tests [[REQ-SRC-001]].
    """
    # Setup: a repository where `docs/spec` is a source, with a heading that has an ID in `docs/spec/accuracy.md`
    # and one of the same shape in `docs/notes.md`, which is in no source.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/notes.md": NOTES})

    # Step: run `cairn show REQ-ACC-001`.
    in_the_source = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is shown as a requirement of the source.
    assert "REQ-ACC-001  (requirement in source spec)" in in_the_source.output

    # Step: run `cairn show notes#REQ-ACC-002`.
    outside_it = cairn(tmp_path, "show", "notes#REQ-ACC-002")

    # Expected: it is shown as a section of the notes page, not as a requirement.
    assert "notes#REQ-ACC-002  (section)" in outside_it.output


# A source's id.


NAMED_SRS = """\
[[source]]
id = "srs"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_a_requirement_is_shown_with_the_id_of_its_source(tmp_path: Path) -> None:
    """Cairn names a requirement's source by the `id` the source declares.

    Tests [[REQ-SRC-007]].
    """
    # Setup: a repository whose `cairn.toml` declares `docs/spec` as the source with the id `srs`.
    make_repository(tmp_path, {"cairn.toml": NAMED_SRS, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn show REQ-ACC-001`.
    result = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: the requirement is shown as one of the source `srs`.
    assert "REQ-ACC-001  (requirement in source srs)" in result.output


WITHOUT_AN_ID = """\
[[source]]
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_a_source_without_an_id_is_refused(tmp_path: Path) -> None:
    """A source declared without an `id` is refused: cairn does not run, and says which key is missing.

    Tests [[REQ-SRC-007]].
    """
    # Setup: a repository whose `cairn.toml` declares a source with no `id`.
    make_repository(tmp_path, {"cairn.toml": WITHOUT_AN_ID, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says the source has no `id`, and exits with code 2.
    assert "a [[source]] in cairn.toml has no 'id'" in result.error
    assert result.exit_code == 2


TWO_SOURCES_WITH_ONE_ID = """\
[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'

[[source]]
id = "spec"
path = "docs/more"
mode = "editable"
id_pattern = 'MORE-\\d{3}'
"""


def test_two_sources_with_the_same_id_are_refused(tmp_path: Path) -> None:
    """Two sources declared with the same `id` are refused: cairn does not run, and names the id.

    Tests [[REQ-SRC-007]].
    """
    # Setup: a repository whose `cairn.toml` declares two sources, both with the id `spec`.
    make_repository(
        tmp_path,
        {"cairn.toml": TWO_SOURCES_WITH_ONE_ID, "docs/spec/accuracy.md": SPEC, "docs/more/extra.md": "# Extra\n"},
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says more than one source has the id `spec`, and exits with code 2.
    assert "more than one source has the id 'spec'" in result.error
    assert result.exit_code == 2


# A source's path.


DEEPER = """\
# Flow

### Flow rule {#REQ-ACC-002}

Check the flow.
"""


def test_every_file_under_a_sources_folder_belongs_to_it(tmp_path: Path) -> None:
    """When a source's `path` is a folder, a requirement in any file under it, however deep, belongs to the source.

    Tests [[REQ-SRC-008]].
    """
    # Setup: a repository where `docs/spec` is a source, with a requirement in `docs/spec/deeper/flow.md`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/deeper/flow.md": DEEPER})

    # Step: run `cairn show REQ-ACC-002`.
    result = cairn(tmp_path, "show", "REQ-ACC-002")

    # Expected: it is shown as a requirement of the source, at its place in the deeper folder.
    assert "REQ-ACC-002  (requirement in source spec)" in result.output
    assert "at docs/spec/deeper/flow.md:3" in result.output


ONE_FILE = """\
[[source]]
id = "spec"
path = "docs/spec/accuracy.md"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_a_sources_path_can_be_a_single_file(tmp_path: Path) -> None:
    """A source's `path` can name one file: its headings are requirements, and those of the file beside it are not.

    Tests [[REQ-SRC-008]].
    """
    # Setup: a repository whose source is the one file `docs/spec/accuracy.md`, with `docs/spec/flow.md` beside it.
    make_repository(tmp_path, {"cairn.toml": ONE_FILE, "docs/spec/accuracy.md": SPEC, "docs/spec/flow.md": DEEPER})

    # Step: run `cairn show REQ-ACC-001`, the heading in the source file.
    in_the_file = cairn(tmp_path, "show", "REQ-ACC-001")

    # Expected: it is shown as a requirement of the source.
    assert "REQ-ACC-001  (requirement in source spec)" in in_the_file.output

    # Step: run `cairn show spec/flow#REQ-ACC-002`, the heading in the file beside it.
    beside_it = cairn(tmp_path, "show", "spec/flow#REQ-ACC-002")

    # Expected: it is shown as a section of its page, not as a requirement.
    assert "spec/flow#REQ-ACC-002  (section)" in beside_it.output


WITHOUT_A_PATH = """\
[[source]]
id = "spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_a_source_without_a_path_is_refused(tmp_path: Path) -> None:
    """A source declared without a `path` is refused: cairn does not run, and says which key is missing.

    Tests [[REQ-SRC-008]].
    """
    # Setup: a repository whose `cairn.toml` declares a source with no `path`.
    make_repository(tmp_path, {"cairn.toml": WITHOUT_A_PATH, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says the source has no `path`, and exits with code 2.
    assert "a [[source]] in cairn.toml has no 'path'" in result.error
    assert result.exit_code == 2


A_PATH_THAT_IS_NOT_THERE = """\
[[source]]
id = "spec"
path = "docs/missing"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_a_source_whose_path_does_not_exist_is_refused(tmp_path: Path) -> None:
    """A source whose `path` does not exist is refused: cairn does not run, and names the source and the path.

    Tests [[REQ-SRC-008]].
    """
    # Setup: a repository whose `cairn.toml` declares a source at `docs/missing`, which is not there.
    make_repository(tmp_path, {"cairn.toml": A_PATH_THAT_IS_NOT_THERE, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says the source's path does not exist, and exits with code 2.
    assert "source 'spec' has path 'docs/missing', which does not exist" in result.error
    assert result.exit_code == 2


# A source's mode.


ONE_SOURCE_OF_EACH_MODE = """\
[[source]]
id = "srs"
path = "docs/srs"
mode = "read-only"
id_pattern = 'SRS-\\d{3}'

[[source]]
id = "dev"
path = "docs/dev"
mode = "editable"
id_pattern = 'DEV-\\d{3}'
"""

SRS = """\
# System requirements

### Alarm {#SRS-001}

The alarm sounds.
"""

DEV = """\
# Development requirements

### Alarm volume {#DEV-001}

The alarm is at least 60 dB.
"""


def test_a_source_can_be_read_only_or_editable(tmp_path: Path) -> None:
    """A source's `mode` can be `read-only` or `editable`: cairn runs with either.

    Tests [[REQ-SRC-002]].
    """
    # Setup: a repository whose `cairn.toml` declares one `read-only` source and one `editable` source.
    make_repository(
        tmp_path, {"cairn.toml": ONE_SOURCE_OF_EACH_MODE, "docs/srs/alarm.md": SRS, "docs/dev/alarm.md": DEV}
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn runs and reports no errors.
    assert "0 errors" in result.output
    assert result.exit_code == 0


WITHOUT_A_MODE = """\
[[source]]
id = "spec"
path = "docs/spec"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_a_source_without_a_mode_is_refused(tmp_path: Path) -> None:
    """A source declared without a `mode` is refused: cairn does not run, and says which key is missing.

    Tests [[REQ-SRC-002]].
    """
    # Setup: a repository whose `cairn.toml` declares a source with no `mode`.
    make_repository(tmp_path, {"cairn.toml": WITHOUT_A_MODE, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says the source has no `mode`, and exits with code 2.
    assert "a [[source]] in cairn.toml has no 'mode'" in result.error
    assert result.exit_code == 2


AN_UNKNOWN_MODE = """\
[[source]]
id = "spec"
path = "docs/spec"
mode = "locked"
id_pattern = 'REQ-[A-Z]+-\\d{3}'
"""


def test_a_source_with_any_other_mode_is_refused(tmp_path: Path) -> None:
    """A source whose `mode` is neither `read-only` nor `editable` is refused, naming the mode and the two allowed.

    Tests [[REQ-SRC-002]].
    """
    # Setup: a repository whose `cairn.toml` declares a source with the mode `locked`.
    make_repository(tmp_path, {"cairn.toml": AN_UNKNOWN_MODE, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn names the mode and the two it accepts, and exits with code 2.
    assert "source 'spec' has mode 'locked'; use one of: read-only, editable" in result.error
    assert result.exit_code == 2


# A source's ID pattern.


THREE_DIGITS = """\
[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-ACC-\\d{3}'
"""

FOUR_DIGITS = """\
# Accuracy

### Tolerance rule {#REQ-ACC-0011}

Apply the larger tolerance.
"""


def test_a_requirement_id_must_match_its_sources_pattern_in_full(tmp_path: Path) -> None:
    """An ID that only starts with something the pattern matches is not accepted: the whole ID must match.

    Tests [[REQ-SRC-010]].
    """
    # Setup: a repository whose source takes IDs of `REQ-ACC-` and three digits, with a heading whose ID has four.
    make_repository(tmp_path, {"cairn.toml": THREE_DIGITS, "docs/spec/accuracy.md": FOUR_DIGITS})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: the heading is reported as not matching its source's pattern, and the exit code is 1.
    assert (
        "docs/spec/accuracy.md:3: error: heading ID 'REQ-ACC-0011' is in source 'spec' but does not match its pattern"
        in result.output
    )
    assert result.exit_code == 1


WITHOUT_AN_ID_PATTERN = """\
[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
"""


def test_a_source_without_an_id_pattern_is_refused(tmp_path: Path) -> None:
    """A source declared without an `id_pattern` is refused: cairn does not run, and says which key is missing.

    Tests [[REQ-SRC-010]].
    """
    # Setup: a repository whose `cairn.toml` declares a source with no `id_pattern`.
    make_repository(tmp_path, {"cairn.toml": WITHOUT_AN_ID_PATTERN, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says the source has no `id_pattern`, and exits with code 2.
    assert "a [[source]] in cairn.toml has no 'id_pattern'" in result.error
    assert result.exit_code == 2


A_PATTERN_THAT_IS_NOT_ONE = """\
[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-(\\d{3}'
"""


def test_a_source_whose_id_pattern_is_not_a_regular_expression_is_refused(tmp_path: Path) -> None:
    """A source whose `id_pattern` is not a valid regular expression is refused, naming the source.

    Tests [[REQ-SRC-010]].
    """
    # Setup: a repository whose source has an `id_pattern` with a bracket that is never closed.
    make_repository(tmp_path, {"cairn.toml": A_PATTERN_THAT_IS_NOT_ONE, "docs/spec/accuracy.md": SPEC})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says the source's `id_pattern` is invalid, and exits with code 2.
    assert "source 'spec' has an invalid id_pattern" in result.error
    assert result.exit_code == 2


# Which source a requirement belongs to.


def test_a_requirement_belongs_to_the_source_whose_path_holds_its_file(tmp_path: Path) -> None:
    """With two sources, each requirement belongs to the source whose path contains the file it is written in.

    Tests [[REQ-SRC-004]].
    """
    # Setup: a repository with the sources `srs` in `docs/srs` and `dev` in `docs/dev`, and a requirement in each.
    make_repository(
        tmp_path, {"cairn.toml": ONE_SOURCE_OF_EACH_MODE, "docs/srs/alarm.md": SRS, "docs/dev/alarm.md": DEV}
    )

    # Step: run `cairn show SRS-001`.
    in_srs = cairn(tmp_path, "show", "SRS-001")

    # Expected: it is shown as a requirement of the source `srs`.
    assert "SRS-001  (requirement in source srs)" in in_srs.output

    # Step: run `cairn show DEV-001`.
    in_dev = cairn(tmp_path, "show", "DEV-001")

    # Expected: it is shown as a requirement of the source `dev`.
    assert "DEV-001  (requirement in source dev)" in in_dev.output


AN_ID_OF_ANOTHER_SHAPE = """\
# Accuracy

### Tolerance rule {#ACC-1}

Apply the larger tolerance.
"""


def test_a_heading_id_that_does_not_match_the_sources_pattern_is_an_error(tmp_path: Path) -> None:
    """A heading in a source file whose ID does not match the source's pattern is reported as an error at the heading.

    Tests [[REQ-SRC-004]].
    """
    # Setup: a repository whose source takes IDs like `REQ-ACC-001`, with a heading in it whose ID is `ACC-1`.
    make_repository(tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": AN_ID_OF_ANOTHER_SHAPE})

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: the error names the heading's ID and the source, at the heading's line, and the exit code is 1.
    assert (
        "docs/spec/accuracy.md:3: error: heading ID 'ACC-1' is in source 'spec' but does not match its pattern"
        in result.output
    )
    assert result.exit_code == 1


THE_SAME_ID_AGAIN = """\
# More

### Tolerance rule, again {#REQ-ACC-001}

Apply the smaller tolerance.
"""


def test_an_id_used_by_two_requirements_is_an_error(tmp_path: Path) -> None:
    """An ID used by a second requirement is reported as an error there, naming where it was first used.

    Tests [[REQ-SRC-004]].
    """
    # Setup: a repository with the ID `REQ-ACC-001` on a heading in `docs/spec/accuracy.md` and again in
    # `docs/spec/more.md`.
    make_repository(
        tmp_path, {"cairn.toml": CONFIG, "docs/spec/accuracy.md": SPEC, "docs/spec/more.md": THE_SAME_ID_AGAIN}
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: the error is at the second heading and names the first, and the exit code is 1.
    assert "docs/spec/more.md:3: error: ID 'REQ-ACC-001' is already used at docs/spec/accuracy.md:3" in result.output
    assert result.exit_code == 1


ONE_SOURCE_INSIDE_ANOTHER = """\
[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\\d{3}'

[[source]]
id = "deeper"
path = "docs/spec/deeper"
mode = "editable"
id_pattern = 'DEEP-\\d{3}'
"""


def test_sources_whose_paths_overlap_are_refused(tmp_path: Path) -> None:
    """Two sources of which one's path is inside the other's are refused: cairn does not run, and names both.

    Tests [[REQ-SRC-004]].
    """
    # Setup: a repository whose `cairn.toml` declares a source at `docs/spec` and another at `docs/spec/deeper`.
    make_repository(
        tmp_path,
        {"cairn.toml": ONE_SOURCE_INSIDE_ANOTHER, "docs/spec/accuracy.md": SPEC, "docs/spec/deeper/flow.md": DEEPER},
    )

    # Step: run `cairn check`.
    result = cairn(tmp_path, "check")

    # Expected: cairn says the two sources overlap, with their paths, and exits with code 2.
    assert "sources 'spec' and 'deeper' overlap: 'docs/spec', 'docs/spec/deeper'" in result.error
    assert result.exit_code == 2
