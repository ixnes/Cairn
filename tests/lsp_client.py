"""An editor, as far as `cairn lsp` can tell.

`Editor` is what a person does in an editor that runs cairn's language server: open a file, put the cursor on a link,
ask where it leads. Each gesture is said in the editor's words (a path from the repository's root, a line counted
from 1, the text the cursor is on) and sent as the request an editor sends. Each answer comes back in the same words.
Requirement tests get an `Editor` from the `open_editor` fixture ([[testing#requirement-tests]]).

`LspClient` is the wire under it: JSON-RPC over the server's stdin and stdout, with `Content-Length` headers.
"""

from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse
from urllib.request import url2pathname

from support import write_files

TIMEOUT_SECONDS = 20

# What VS Code says it supports, of the things cairn's server asks about: go to definition answers that also name the
# range of the link they start from.
VS_CODE: dict[str, Any] = {"textDocument": {"definition": {"linkSupport": True}}}

# How the protocol numbers the severity of a diagnostic.
SEVERITIES = {1: "error", 2: "warning"}


@dataclass(frozen=True)
class Destination:
    """Where go to definition leads.

    Attributes:
        path: The file, from the repository's root.
        line: The line in it, counted from 1.
        underlined: The text the server named as the link the jump starts from, which the editor underlines. None
            when the server named none, which is its answer to an editor that cannot take one.
    """

    path: str
    line: int
    underlined: str | None


@dataclass(frozen=True)
class Hover:
    """What a hover shows.

    Attributes:
        text: Its text, as Markdown.
        covers: The text in the file that the hover belongs to.
    """

    text: str
    covers: str


@dataclass(frozen=True, order=True)
class Place:
    """One result of find references: a file, from the repository's root, and a line in it, counted from 1."""

    path: str
    line: int


@dataclass(frozen=True)
class Offer:
    """One entry of a completion list: the ID it would write, and the title shown beside it."""

    id: str
    title: str


@dataclass(frozen=True)
class Problem:
    """One diagnostic, as an editor lists it among a file's problems.

    Attributes:
        line: The line it starts on, counted from 1.
        underlined: The text in the file that it covers.
        severity: `error` or `warning`.
        message: What it says.
    """

    line: int
    underlined: str
    severity: str
    message: str


class Editor:
    """An editor with a repository open in it, which has started `cairn lsp` there.

    Files are named by their path from the repository's root, and lines are counted from 1, as an editor shows them.
    A cursor is named by the text it is on, so that a step reads "on `[[REQ-A-001]]` in line 6" and nobody counts
    columns: the text must be in that line exactly once, and the cursor is on its first character.
    """

    def __init__(self, folder: Path, capabilities: dict[str, Any]) -> None:
        """Start `cairn lsp` in the folder and greet it as an editor does, saying what the editor supports."""
        self.folder = folder
        self._client = LspClient(folder)
        self._open_files: dict[str, str] = {}
        self._versions: dict[str, int] = {}
        greeting = {"processId": None, "rootUri": folder.as_uri(), "capabilities": capabilities}
        self._client.request("initialize", greeting)
        self._client.notify("initialized", {})

    def open(self, path: str) -> None:
        """Open a file in the editor, with the text it has on disk."""
        assert path not in self._open_files, f"{path} is open already"
        text = (self.folder / path).read_text(encoding="utf-8")
        language = "markdown" if path.endswith(".md") else "python"
        document = {"uri": self._uri(path), "languageId": language, "version": 1, "text": text}
        self._client.notify("textDocument/didOpen", {"textDocument": document})
        self._open_files[path] = text
        self._versions[path] = 1

    def edit(self, path: str, text: str) -> None:
        """Change the text of an open file to `text` in the editor, without saving it."""
        assert path in self._open_files, f"{path} is not open in the editor"
        assert text != self._open_files[path], f"the edit to {path} changes nothing"
        self._versions[path] += 1
        document = {"uri": self._uri(path), "version": self._versions[path]}
        self._client.notify("textDocument/didChange", {"textDocument": document, "contentChanges": [{"text": text}]})
        self._open_files[path] = text

    def save(self, path: str, text: str) -> None:
        """Give a file the text `text` in the editor and save it.

        A file that is not open yet is opened first, and a file that does not exist yet is made. The file is written
        to disk, and the server is told it was saved, as an editor tells it.
        """
        if path not in self._open_files and (self.folder / path).exists():
            self.open(path)
        if path in self._open_files:
            self.edit(path, text)
        write_files(self.folder, {path: text})
        if path not in self._open_files:
            self.open(path)
        self._client.notify("textDocument/didSave", {"textDocument": {"uri": self._uri(path)}})

    def go_to_definition(self, path: str, line: int, on: str) -> Destination:
        """Ask where the link under the cursor leads, as Ctrl+click or F12 does."""
        answer = self._client.request("textDocument/definition", self._cursor(path, line, on))
        assert answer is not None, f"go to definition on {on!r} in line {line} of {path} leads nowhere"
        if isinstance(answer, list):
            (link,) = answer
            target_line = link["targetRange"]["start"]["line"] + 1
            underlined = self._covered(path, link["originSelectionRange"])
            return Destination(self._path(link["targetUri"]), target_line, underlined)
        return Destination(self._path(answer["uri"]), answer["range"]["start"]["line"] + 1, None)

    def hover(self, path: str, line: int, on: str) -> Hover:
        """Ask what hovering over the text under the cursor shows."""
        answer = self._client.request("textDocument/hover", self._cursor(path, line, on))
        assert answer is not None, f"hovering over {on!r} in line {line} of {path} shows nothing"
        return Hover(answer["contents"]["value"], self._covered(path, answer["range"]))

    def find_references(self, path: str, line: int, on: str) -> list[Place]:
        """Ask for every place that links to what the cursor is on, sorted by file and line."""
        params = self._cursor(path, line, on) | {"context": {"includeDeclaration": False}}
        answer = self._client.request("textDocument/references", params)
        return sorted(Place(self._path(found["uri"]), found["range"]["start"]["line"] + 1) for found in answer)

    def complete(self, path: str, line: int, after: str) -> list[Offer]:
        """Ask what the editor offers to complete, with the cursor right after the text `after` in a line."""
        cursor = self._cursor(path, line, after)
        cursor["position"]["character"] += len(after)
        answer = self._client.request("textDocument/completion", cursor)
        return [Offer(item["label"], item["detail"]) for item in answer]

    def problems(self, path: str) -> list[Problem]:
        """Return the problems the editor lists for a file now: the diagnostics the server last published for it."""
        self._wait_for_the_server()
        published = [
            notification["params"]["diagnostics"]
            for notification in self._client.notifications
            if notification["method"] == "textDocument/publishDiagnostics"
            and self._path(notification["params"]["uri"]) == path
        ]
        if not published:
            return []
        return [
            Problem(
                diagnostic["range"]["start"]["line"] + 1,
                self._covered(path, diagnostic["range"]),
                SEVERITIES[diagnostic["severity"]],
                diagnostic["message"],
            )
            for diagnostic in published[-1]
        ]

    def request(self, method: str, params: dict[str, Any]) -> Any:
        """Send one of cairn's own requests, as the VS Code extension's review panel does, and return the answer."""
        return self._client.request(method, params)

    def close(self) -> None:
        """Close the editor, which shuts the server down."""
        self._client.close()

    def _cursor(self, path: str, line: int, on: str) -> dict[str, Any]:
        """Return a request's parameters for a cursor on the first character of the text `on` in a line of a file."""
        assert path in self._open_files, f"{path} is not open in the editor"
        text_of_line = self._open_files[path].splitlines()[line - 1]
        assert text_of_line.count(on) == 1, f"{on!r} is not exactly once in line {line} of {path}: {text_of_line!r}"
        position = {"line": line - 1, "character": text_of_line.index(on)}
        return {"textDocument": {"uri": self._uri(path)}, "position": position}

    def _covered(self, path: str, covered: dict[str, Any]) -> str:
        """Return the text of a file that a range of the protocol covers: the editor's text if the file is open."""
        text = self._open_files.get(path)
        if text is None:
            text = (self.folder / path).read_text(encoding="utf-8")
        lines = text.splitlines(keepends=True)
        start = sum(len(each) for each in lines[: covered["start"]["line"]]) + covered["start"]["character"]
        end = sum(len(each) for each in lines[: covered["end"]["line"]]) + covered["end"]["character"]
        return text[start:end]

    def _wait_for_the_server(self) -> None:
        """Wait until the server has dealt with everything the editor has sent it.

        The server deals with messages in the order they arrive, and publishes diagnostics while it deals with the
        change that caused them. So once it has answered a question asked now, the diagnostics of every earlier
        change have arrived. The question has no effect: the text of a node with no name.
        """
        self._client.request("cairn/nodeText", {"id": ""})

    def _uri(self, path: str) -> str:
        return (self.folder / path).as_uri()

    def _path(self, uri: str) -> str:
        """Return the path from the repository's root that a file URI names, with `/` separators."""
        file_system_path = Path(url2pathname(unquote(urlparse(uri).path)))
        return file_system_path.resolve().relative_to(self.folder.resolve()).as_posix()


# The `open_editor` fixture, as a test names its type: `open_editor(folder)` returns an `Editor`.
OpenEditor = Callable[..., Editor]


class LspClient:
    """Starts `cairn lsp` in a folder and exchanges messages with it.

    Notifications from the server are kept in `notifications`, in the order they arrived. Requests from the server to
    the client, such as registering capabilities, are answered with an empty result.
    """

    def __init__(self, folder: Path) -> None:
        self.process = subprocess.Popen(
            [sys.executable, "-m", "cairn.cli", "lsp"],
            cwd=folder,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.notifications: list[dict[str, Any]] = []
        self._incoming: queue.Queue[dict[str, Any]] = queue.Queue()
        self._next_id = 1
        threading.Thread(target=self._read_messages, daemon=True).start()

    def request(self, method: str, params: dict[str, Any]) -> Any:
        """Send a request and return the result of its response.

        Notifications that arrive before the response are kept in `notifications`.

        Raises:
            RuntimeError: The server answered with an error.
            queue.Empty: No response came within the timeout.
        """
        request_id = self._next_id
        self._next_id += 1
        self._send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params})
        while True:
            message = self._incoming.get(timeout=TIMEOUT_SECONDS)
            if message.get("id") == request_id and "method" not in message:
                if "error" in message:
                    raise RuntimeError(message["error"])
                return message.get("result")
            self._handle(message)

    def notify(self, method: str, params: dict[str, Any]) -> None:
        """Send a notification."""
        self._send({"jsonrpc": "2.0", "method": method, "params": params})

    def close(self) -> None:
        """Shut the server down and wait for it to exit."""
        self.request("shutdown", {})
        self.notify("exit", {})
        self.process.wait(timeout=TIMEOUT_SECONDS)

    def _handle(self, message: dict[str, Any]) -> None:
        if "method" in message and "id" in message:
            self._send({"jsonrpc": "2.0", "id": message["id"], "result": None})
        elif "method" in message:
            self.notifications.append(message)

    def _send(self, message: dict[str, Any]) -> None:
        assert self.process.stdin is not None
        body = json.dumps(message).encode("utf-8")
        self.process.stdin.write(f"Content-Length: {len(body)}\r\n\r\n".encode("ascii") + body)
        self.process.stdin.flush()

    def _read_messages(self) -> None:
        assert self.process.stdout is not None
        stream = self.process.stdout
        while True:
            length = 0
            while True:
                header = stream.readline()
                if header == b"":
                    return
                if header in (b"\r\n", b"\n"):
                    break
                name, _, value = header.decode("ascii").partition(":")
                if name.strip().lower() == "content-length":
                    length = int(value.strip())
            self._incoming.put(json.loads(stream.read(length).decode("utf-8")))
