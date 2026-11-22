# Trace: a hover

What happens, hop by hop, when you rest the mouse on `[[REQ-EDT-007]]` in a Python docstring in VS Code.

## 0. Before: the server is running {#before}

When the workspace opened, the extension (`editors/vscode/src/extension.ts`) started `uv run cairn lsp` in the
workspace folder and connected a language client to it over stdin and stdout. The server
([[src/cairn/lsp.py::create_server]]) read the config and built the graph on `initialized`, and rebuilds it on every
open, change, save and close, using the editor's unsaved text for open files ([[design/editor#rebuilding]]).

## 1. VS Code asks {#request}

VS Code sends `textDocument/hover` with the file's URI and the cursor's line and character, counting from 0.

## 2. The server finds the link {#link}

The `hover` handler in [[src/cairn/lsp.py::create_server]] calls `_target_under_cursor`: it turns the URI into a
repository path (`_repository_path`), takes the line's current text from the editor's copy of the document, and calls
[[src/cairn/navigation.py::link_target_at]]. That finds the link whose columns cover the cursor
([[src/cairn/navigation.py::link_at]], which runs [[src/cairn/links.py::find_links]] on the line) and resolves its
target with [[src/cairn/graph.py::Graph.resolve]], the same resolver `cairn check` used. A broken link, or no link
under the cursor, answers nothing.

## 3. The server builds the text {#text}

[[src/cairn/navigation.py::hover_text]] writes Markdown: the target's ID and kind, its title, its text cut at 800
characters, and its links labelled from the target's side as `cairn show` labels them ([[design/editor#definition]]).

## 4. The answer {#answer}

The handler answers with the Markdown and a range that covers the whole `[[...]]`, so VS Code highlights the whole
link, not the word under the mouse. VS Code shows it in a hover box.
