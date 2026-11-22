# cairn diff

How `cairn diff <revision>` finds what changed in intent between a git revision and the working tree. Built in slice
1b ([[plan#slice-1b]]) so that changes can be reviewed before suspect tracking exists.

## The story {#story}

`cairn diff main` builds two link graphs, the one for the working tree and the one for `main`, and compares them
([[#compared]]). Building the old graph uses the same code as the current one ([[#worktree]]). The output groups what
changed by kind, then lists tracked links added and removed ([[#output]]).

It is a comparison, not tracking. It says what is different between two states; it does not say what may no longer
hold because something it depends on changed. That is what suspects are for (slice 2).

## Building the graph at a revision {#worktree}
explains: [[REQ-QRY-020]]

[[src/cairn/diff.py::graph_at_revision]] asks git for a temporary **worktree**: a second checkout of the repository at
the revision, in a temporary folder, sharing the same history. It reads the config there and builds the graph with the
normal readers ([[design/reading]]), then removes the worktree, even if building failed. There is one way of reading
files, so the old graph means exactly what the current one means. If the repository's `cairn.toml` is in a subfolder,
the same subfolder of the worktree is used.

A revision git does not know, or one without a valid `cairn.toml`, stops the command with exit code 2.

## What is compared {#compared}
explains: [[REQ-QRY-020]]

[[src/cairn/diff.py::compare]] goes through every node ID in either graph. It reports **requirements, pages, doc
sections and tests**, as added, removed or changed. A node has changed when its title, fields, text or notes differ;
the changed lines are kept to show. A test's text is its docstring, which holds its claim ([[testing#claims]]), so
a changed claim is reported. Other code is not compared: what it implements shows up as tracked links added or
removed, and a change to its body will show up as a suspect once suspects exist.

Tracked links are compared by their two ends and relation, the same key the graph merges them by
([[design/graph#merging]]), so a link that only moved is not reported.

## Output {#output}

[[src/cairn/diff.py::format_diff]] prints the groups in order (requirements, pages, doc sections, tests), each node as
`added`, `removed` or `changed` with its title, and under a changed node its changed lines with `-` and `+`. Then
`Tracked links`, each as origin, relation and target. With no changes it prints one line saying so.

Lines are compared as they are written, so a re-wrapped paragraph shows all its lines as changed even when one word
moved; this is open question 2 on [[changes/editor-basics]].

## Where to start reading the code {#code}

- [[src/cairn/diff.py]]: three public functions, in the order the command calls them.
