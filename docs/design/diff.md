# cairn diff

How `cairn diff <revision>` finds what changed in intent between a git revision and the working tree. Built in slice
1b ([[plan#slice-1b]]) so that changes can be reviewed before suspect tracking existed.

## The story {#story}

`cairn diff main` builds two link graphs, the one for the working tree and the one for `main`, and compares them
([[#compared]]). Building the old graph uses the same code as the current one ([[#worktree]]). The output groups what
changed by kind, then lists tracked links added and removed ([[#output]]). [[traces/diff]] follows it hop by hop.

It is a comparison, not tracking. It says what is different between two states; it does not say what may no longer
hold because something it depends on changed. That is what suspects are for ([[design/tracking]]).

Where to start reading the code: [[src/cairn/diff.py]], three public functions, in the order the command calls them.

## How the code meets its requirements {#how}

### Building the graph at a revision {#worktree}
explains: [[REQ-QRY-020]], [[REQ-QRY-021]]

[[src/cairn/diff.py::graph_at_revision]] asks git for a temporary **worktree**: a second checkout of the repository at
the revision, in a temporary folder, sharing the same history. It reads the config there and builds the graph with the
normal readers ([[design/reading]]), then removes the worktree, even if building failed. If the repository's
`cairn.toml` is in a subfolder, the same subfolder of the worktree is used.

A revision git does not know, or one without a valid `cairn.toml`, stops the command with exit code 2.

### What is compared {#compared}
explains: [[REQ-QRY-020]], [[REQ-QRY-021]]

[[src/cairn/diff.py::compare]] goes through every node ID in either graph. It reports **requirements, pages, doc
sections and tests**, as added, removed or changed. A node has changed when its title, fields, text or notes differ;
the changed lines are kept to show. A test's text is its docstring, which holds its claim ([[testing#claims]]), so
a changed claim is reported. Other code is not compared.

Tracked links are compared by their two ends and relation, the same key the graph merges them by
([[design/graph#merging]]), so a link that only moved is not reported.

### Output {#output}
explains: [[REQ-QRY-020]], [[REQ-QRY-021]]

[[src/cairn/diff.py::format_diff]] prints the groups in order (requirements, pages, doc sections, tests), each node as
`added`, `removed` or `changed` with its title, and under a changed node its changed lines with `-` and `+`. Then
`Tracked links`, each as origin, relation and target. With no changes it prints one line saying so.

## Why it is built this way {#why}

**A worktree, not reading files from git objects.** There is one way of reading files, so the old graph means exactly
what the current one means; reading blobs with `git show` would need a second file lister and reader.

**Content, not fingerprints.** A node counts as changed when its title, fields, text or notes differ, which is more
than its fingerprint covers (a requirement's fingerprint covers its statement only, [[design/tracking#fingerprints]]).
A renamed requirement or a changed note is a change a reviewer wants to see, even though it cannot make a link
suspect. Comparing fingerprints instead would hide those changes.

**Other code is not compared.** `cairn diff` reports intent. What code implements shows up as tracked links added or
removed, and a change to its body shows up as a suspect or warning ([[design/tracking]]).

## Traps {#traps}

- Lines are compared as they are written, so a re-wrapped paragraph shows all its lines as changed even when one word
  moved (open question 2 on [[changes/editor-basics]]).
- A change inside a doc section is listed once for every section that holds it, with the same lines each time. A
  section's body runs to the next heading of the same or a higher level ([[REQ-FMT-007]]), so the section a page's own
  heading makes holds every other section of the page (open question 28 on [[changes/docs-and-tests]]).
- The worktree is removed in a `finally`; a crash of the Python process itself can still leave one behind, which
  `git worktree prune` removes.

## Testing {#testing}

`tests/parts/test_diff.py` compares graphs built from small files; its tests of what counts as a change are design
tests of [[#compared]], and the rest are internal ([[testing#kinds]]).

The requirement tests are in `tests/requirements/test_diff_command.py`. Each commits a scratch repository, makes one
change and reads what `cairn diff` prints, so every one of them goes through a worktree. They cover requirements and
tests that are added, removed or changed, pages that are added or removed, a doc section whose text changed, links
that are added, removed or only written in another place, the code and the test bodies that are not compared, and a
revision other than the last commit. A revision git does not know is in `tests/requirements/test_commands.py`. No
test pins that a changed title, field or note is listed ([[#why]]): open question 4 on [[changes/docs-and-tests]]
asks whether it should be.
