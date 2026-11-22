# Trace: cairn diff

What happens, hop by hop, when you run `uv run cairn diff main`.

## 1. The current graph {#current}

[[src/cairn/cli.py::main]] loads the config and builds the graph of the working tree, hops 1 to 5 of
[[traces/check]].

## 2. The graph at the revision {#old}

[[src/cairn/diff.py::graph_at_revision]] asks git for the folder's prefix within the repository, then runs
`git worktree add --detach` into a new temporary folder, checking out `main` there. It loads the config from the same
prefix of that checkout and builds its graph with the same readers. In a `finally`, it removes the worktree and the
folder. An unknown revision raises `RepositoryError`, and a revision without a valid `cairn.toml` raises
`ConfigError`; either way `main` exits with code 2 ([[design/diff#worktree]]).

## 3. Comparing {#compare}

[[src/cairn/diff.py::compare]] goes through every node ID in either graph, in order. A requirement, page, section or
test present on one side only is added or removed; one whose title, fields, text or notes differ is changed, with the
changed lines from Python's `difflib`. Other code is skipped. Tracked links are compared by their two ends and
relation ([[design/diff#compared]]).

## 4. Printing {#print}

[[src/cairn/diff.py::format_diff]] prints the groups in order (requirements, pages, doc sections, tests), each change
with its title and changed lines, then tracked links added and removed. With nothing changed it prints one line.
`main` exits with 0.
