"""Cairn's language server: the link graph in any editor that speaks LSP.

The server rebuilds the link graph whenever an open file changes, using the editor's unsaved text for open files and
the disk for the rest, and publishes `cairn check`'s findings as diagnostics. It answers go to definition, hover, find
references and completion with [[src/cairn/navigation.py]], and holds no link logic of its own. Start it with
`cairn lsp`; it talks over stdin and stdout.

Positions are sent as columns of Python characters. LSP counts UTF-16 code units, so a column after a character outside
the Basic Multilingual Plane (most emoji) is off by one; cairn's own files have none.

Design: [[design/editor]]
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lsprotocol import types
from pygls.lsp.server import LanguageServer
from pygls.uris import from_fs_path, to_fs_path

from cairn import navigation, review_requests
from cairn.config import Config, ConfigError, find_root, load_config
from cairn.graph import Graph, build_graph
from cairn.links import FoundLink
from cairn.lock import LockError
from cairn.model import Finding, Location, Node, Severity
from cairn.repository import RepositoryError, list_files, read_files
from cairn.tracking import TrackingError

SERVER_NAME = "cairn"
SERVER_VERSION = "0.1.0"


@dataclass
class _State:
    """What the server knows about the repository it serves.

    Attributes:
        config: The repository's config, or None until the server has started or if it could not be read.
        paths: The repository's files, as git lists them. Refreshed when a file is saved.
        graph: The link graph, rebuilt whenever an open file changes.
        published: The files that diagnostics were last published for, so that fixed ones can be cleared.
    """

    config: Config | None = None
    paths: list[str] = field(default_factory=list)
    graph: Graph = field(default_factory=Graph)
    published: set[str] = field(default_factory=set)


def serve() -> None:
    """Run the language server over stdin and stdout until the editor shuts it down."""
    create_server().start_io()


def create_server() -> LanguageServer:
    """Return a language server with cairn's features registered on it.

    Implements [[REQ-EDT-001]]: any editor with an LSP client gets the features from this server.
    """
    server = LanguageServer(SERVER_NAME, SERVER_VERSION)
    state = _State()

    @server.feature(types.INITIALIZED)
    def initialized(ls: LanguageServer, params: types.InitializedParams) -> None:
        root_path = ls.workspace.root_path
        if root_path is None:
            _show_error(ls, "cairn: no workspace folder is open")
            return
        try:
            state.config = load_config(find_root(Path(root_path)))
        except ConfigError as error:
            _show_error(ls, f"cairn: {error}")
            return
        _rebuild(ls, state, refresh_paths=True)

    @server.feature(types.TEXT_DOCUMENT_DID_OPEN)
    def did_open(ls: LanguageServer, params: types.DidOpenTextDocumentParams) -> None:
        _rebuild(ls, state, refresh_paths=False)

    @server.feature(types.TEXT_DOCUMENT_DID_CHANGE)
    def did_change(ls: LanguageServer, params: types.DidChangeTextDocumentParams) -> None:
        _rebuild(ls, state, refresh_paths=False)

    @server.feature(types.TEXT_DOCUMENT_DID_SAVE)
    def did_save(ls: LanguageServer, params: types.DidSaveTextDocumentParams) -> None:
        _rebuild(ls, state, refresh_paths=True)

    @server.feature(types.TEXT_DOCUMENT_DID_CLOSE)
    def did_close(ls: LanguageServer, params: types.DidCloseTextDocumentParams) -> None:
        _rebuild(ls, state, refresh_paths=False)

    @server.feature(types.TEXT_DOCUMENT_DEFINITION)
    def definition(
        ls: LanguageServer, params: types.DefinitionParams
    ) -> list[types.LocationLink] | types.Location | None:
        """Answer go to definition on a link with the place its target is defined ([[REQ-EDT-008]])."""
        linked = _target_under_cursor(ls, state, params.text_document.uri, params.position)
        if linked is None or state.config is None:
            return None
        target = _lsp_location(state.config, linked.node.location)
        if not _client_supports_location_links(ls):
            return target
        # Naming the whole link as the origin makes the editor underline all of `[[REQ-LNK-009]]`, not only the word
        # under the mouse.
        return [
            types.LocationLink(
                target_uri=target.uri,
                target_range=target.range,
                target_selection_range=target.range,
                origin_selection_range=_link_range(params.position.line, linked.link),
            )
        ]

    @server.feature(types.TEXT_DOCUMENT_HOVER)
    def hover(ls: LanguageServer, params: types.HoverParams) -> types.Hover | None:
        """Answer a hover over a link with a description of its target ([[REQ-EDT-009]])."""
        linked = _target_under_cursor(ls, state, params.text_document.uri, params.position)
        if linked is None:
            return None
        text = navigation.hover_text(state.graph, linked.node)
        return types.Hover(
            contents=types.MarkupContent(kind=types.MarkupKind.Markdown, value=text),
            range=_link_range(params.position.line, linked.link),
        )

    @server.feature(types.TEXT_DOCUMENT_REFERENCES)
    def references(ls: LanguageServer, params: types.ReferenceParams) -> list[types.Location]:
        """Answer find references on a link, or on a node, with every place that links to the node ([[REQ-EDT-010]])."""
        if state.config is None:
            return []
        linked = _target_under_cursor(ls, state, params.text_document.uri, params.position)
        node = linked.node if linked is not None else None
        if node is None:
            node = _node_under_cursor(state, params.text_document.uri, params.position)
        if node is None:
            return []
        locations = navigation.references_to(state.graph, node.id)
        if params.context.include_declaration:
            locations.insert(0, node.location)
        return [_lsp_location(state.config, location) for location in locations]

    @server.feature(types.TEXT_DOCUMENT_COMPLETION, types.CompletionOptions(trigger_characters=["["]))
    def completion(ls: LanguageServer, params: types.CompletionParams) -> list[types.CompletionItem]:
        """Offer the IDs that complete a link being typed, each with its title ([[REQ-EDT-007]])."""
        line_text = _line_text(ls, params.text_document.uri, params.position.line)
        cursor = params.position
        items = []
        for offered in navigation.completions(state.graph, line_text, cursor.character):
            replaced = types.Range(start=types.Position(cursor.line, offered.start), end=cursor)
            items.append(
                types.CompletionItem(
                    label=offered.node_id,
                    detail=offered.title,
                    kind=types.CompletionItemKind.Reference,
                    text_edit=types.TextEdit(range=replaced, new_text=offered.node_id),
                )
            )
        return items

    _register_review_requests(server, state)
    return server


def _register_review_requests(server: LanguageServer, state: _State) -> None:
    """Register the review panel's requests ([[REQ-EDT-003]]). A request that fails answers with `{"error": ...}`."""

    @server.feature(review_requests.REVIEW_ITEMS)
    def review_items(ls: LanguageServer, params: Any) -> list[dict[str, Any]]:
        """Answer the panel's list from the repository as it is on disk now.

        Files change outside the editor (an agent's edits, a new file, a checkout), and the server hears only of the
        editor's own saves, so the graph is rebuilt with the files listed afresh before every list ([[REQ-EDT-003]]).
        """
        if state.config is None:
            return []
        _rebuild(ls, state, refresh_paths=True)
        return review_requests.review_items(state.config, state.graph)

    @server.feature(review_requests.LINK_DETAIL)
    def link_detail(ls: LanguageServer, params: Any) -> dict[str, Any]:
        if state.config is None:
            return {"error": "cairn has no config for this workspace"}
        try:
            return review_requests.link_detail(
                state.config,
                state.graph,
                review_requests.param(params, "first"),
                review_requests.param(params, "second"),
                review_requests.param(params, "relation"),
            )
        except (TrackingError, LockError) as error:
            return {"error": str(error)}

    @server.feature(review_requests.SNAPSHOT_TEXT)
    def snapshot_text(ls: LanguageServer, params: Any) -> str | None:
        if state.config is None:
            return None
        return review_requests.snapshot_text(state.config, review_requests.param(params, "fingerprint"))

    @server.feature(review_requests.NODE_TEXT)
    def node_text(ls: LanguageServer, params: Any) -> str | None:
        return review_requests.node_text(state.graph, review_requests.param(params, "id"))

    @server.feature(review_requests.ACCEPT)
    def accept(ls: LanguageServer, params: Any) -> dict[str, str]:
        return _answer(
            state,
            lambda config: review_requests.accept_link(
                config,
                state.graph,
                review_requests.param(params, "first"),
                review_requests.param(params, "second"),
                review_requests.param(params, "relation"),
                review_requests.param(params, "note") or "",
            ),
        )

    @server.feature(review_requests.ACCEPT_CAUSE)
    def accept_cause(ls: LanguageServer, params: Any) -> dict[str, str]:
        cause = review_requests.param(params, "cause")
        return _answer(state, lambda config: review_requests.accept_cause(config, state.graph, cause))

    @server.feature(review_requests.REJECT)
    def reject(ls: LanguageServer, params: Any) -> dict[str, str]:
        return _answer(
            state,
            lambda config: review_requests.reject_link(
                config,
                state.graph,
                review_requests.param(params, "first"),
                review_requests.param(params, "second"),
                review_requests.param(params, "relation"),
                review_requests.param(params, "note") or "",
            ),
        )


def _answer(state: _State, action: Callable[[Config], str]) -> dict[str, str]:
    """Run a review action and answer with its message, or with the error that stopped it."""
    if state.config is None:
        return {"error": "cairn has no config for this workspace"}
    try:
        return {"message": action(state.config)}
    except (TrackingError, LockError) as error:
        return {"error": str(error)}


def _rebuild(ls: LanguageServer, state: _State, refresh_paths: bool) -> None:
    """Rebuild the graph from disk and the editor's open files, then publish diagnostics.

    Open files are read as the editor holds them, so diagnostics follow unsaved edits ([[REQ-EDT-011]]).
    """
    if state.config is None:
        return
    try:
        if refresh_paths:
            state.paths = list_files(state.config.root)
    except RepositoryError as error:
        _show_error(ls, f"cairn: {error}")
        return

    open_files = {}
    for uri, document in ls.workspace.text_documents.items():
        path = _repository_path(state.config, uri)
        if path is not None:
            open_files[path] = document.source
    state.graph = build_graph(state.config, read_files(state.config, state.paths, open_files))
    _publish_diagnostics(ls, state)


def _publish_diagnostics(ls: LanguageServer, state: _State) -> None:
    """Send each file's findings to the editor as diagnostics, and clear files whose findings are gone.

    Implements [[REQ-EDT-011]].
    """
    assert state.config is not None
    findings = navigation.findings_by_path(state.graph)
    for path in sorted(set(findings) | state.published):
        diagnostics = []
        for finding in findings.get(path, []):
            assert finding.location is not None
            severity = types.DiagnosticSeverity.Error
            if finding.severity is Severity.WARNING:
                severity = types.DiagnosticSeverity.Warning
            diagnostics.append(
                types.Diagnostic(
                    range=_finding_range(finding),
                    message=finding.message,
                    severity=severity,
                    source=SERVER_NAME,
                )
            )
        uri = from_fs_path(str(state.config.root / path))
        if uri is not None:
            ls.text_document_publish_diagnostics(types.PublishDiagnosticsParams(uri=uri, diagnostics=diagnostics))
    state.published = set(findings)


def _finding_range(finding: Finding) -> types.Range:
    """Return the range a finding covers: the link it is about, or its whole line when it is not about one link.

    Implements the last sentence of [[REQ-EDT-011]].
    """
    assert finding.location is not None
    line = finding.location.line - 1
    if finding.columns is None:
        return types.Range(start=types.Position(line, 0), end=types.Position(line + 1, 0))
    return types.Range(start=types.Position(line, finding.columns.start), end=types.Position(line, finding.columns.end))


def _target_under_cursor(
    ls: LanguageServer, state: _State, uri: str, position: types.Position
) -> navigation.LinkTarget | None:
    if state.config is None:
        return None
    path = _repository_path(state.config, uri)
    if path is None:
        return None
    line_text = _line_text(ls, uri, position.line)
    return navigation.link_target_at(state.graph, path, line_text, position.character)


def _link_range(line: int, link: FoundLink) -> types.Range:
    return types.Range(start=types.Position(line, link.start), end=types.Position(line, link.end))


def _client_supports_location_links(ls: LanguageServer) -> bool:
    text_document = ls.client_capabilities.text_document
    if text_document is None or text_document.definition is None:
        return False
    return bool(text_document.definition.link_support)


def _node_under_cursor(state: _State, uri: str, position: types.Position) -> Node | None:
    if state.config is None:
        return None
    path = _repository_path(state.config, uri)
    if path is None:
        return None
    return navigation.node_at(state.graph, path, position.line)


def _line_text(ls: LanguageServer, uri: str, line: int) -> str:
    lines = ls.workspace.get_text_document(uri).lines
    if line >= len(lines):
        return ""
    return lines[line].rstrip("\r\n")


def _repository_path(config: Config, uri: str) -> str | None:
    """Return a URI's path relative to the repository root, with `/` separators, or None if it is outside it."""
    file_system_path = to_fs_path(uri)
    if file_system_path is None:
        return None
    try:
        return Path(file_system_path).resolve().relative_to(config.root.resolve()).as_posix()
    except ValueError:
        return None


def _lsp_location(config: Config, location: Location) -> types.Location:
    uri = from_fs_path(str(config.root / location.path)) or ""
    line = location.line - 1
    return types.Location(uri=uri, range=types.Range(start=types.Position(line, 0), end=types.Position(line, 0)))


def _show_error(ls: LanguageServer, message: str) -> None:
    ls.window_show_message(types.ShowMessageParams(type=types.MessageType.Error, message=message))
