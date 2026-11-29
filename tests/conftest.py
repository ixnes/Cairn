"""Fixtures shared by the tests."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from lsp_client import VS_CODE, Editor, OpenEditor


@pytest.fixture
def open_editor() -> Iterator[OpenEditor]:
    """Give a test the function that opens a repository in an editor, and close those editors when the test ends.

    `open_editor(folder)` starts `cairn lsp` in the folder and greets it as VS Code does. `open_editor(folder,
    capabilities={})` greets it as an editor that supports nothing optional. The editors are closed, and their
    servers shut down, whether the test passes or fails.
    """
    opened: list[Editor] = []

    def open_in(folder: Path, capabilities: dict[str, Any] = VS_CODE) -> Editor:
        editor = Editor(folder, capabilities)
        opened.append(editor)
        return editor

    yield open_in
    for editor in opened:
        editor.close()
