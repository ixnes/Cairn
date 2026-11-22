"""A minimal LSP client for testing `cairn lsp` the way an editor talks to it: JSON-RPC over the server's stdin and
stdout, with `Content-Length` headers."""

from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

TIMEOUT_SECONDS = 20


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

    def latest_diagnostics(self, uri: str, newer_than: int = 0) -> list[dict[str, Any]]:
        """Wait until the server has published diagnostics for a file more than `newer_than` times, then return the
        latest ones it published."""
        while True:
            published = self._published_diagnostics(uri)
            if len(published) > newer_than and self._incoming.empty():
                return published[-1]
            self._handle(self._incoming.get(timeout=TIMEOUT_SECONDS))

    def times_published(self, uri: str) -> int:
        """Return how many times the server has published diagnostics for a file so far."""
        return len(self._published_diagnostics(uri))

    def _published_diagnostics(self, uri: str) -> list[list[dict[str, Any]]]:
        return [
            notification["params"]["diagnostics"]
            for notification in self.notifications
            if notification["method"] == "textDocument/publishDiagnostics"
            and notification["params"]["uri"].lower() == uri.lower()
        ]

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
