# Reading a repository

How cairn turns a repository's files into nodes and written links, before anything is resolved. The parts are in
[[architecture#parts]]; what happens to the result is in [[design/graph]].

## The story {#story}

Every command starts the same way. Cairn walks up from the current folder to the nearest `cairn.toml` and reads it
([[#config]]). It asks git for the repository's files ([[#listing]]). It hands each Markdown file to the Markdown reader
([[#markdown]]) and each Python file to the Python adapter ([[design/python]]). Each reader returns a **parsed file**
([[#parsed-file]]): the nodes the file defines, every `[[link]]` written in it with where and how it was written, and
any problems found. Nothing is resolved yet: a reader does not know what other files contain. Building the link graph
from the parsed files is the next step ([[design/graph]]). [[traces/check]] follows one run through all of it.

Readers only read. They never look at another file, so a file's result depends on its text and the config alone. That
is what lets the language server re-read one open file with unsaved text in place of the disk ([[design/editor]]).

Where to start reading the code:

- [[src/cairn/repository.py]]: listing and dispatch, a few dozen lines.
- [[src/cairn/markdown.py::read_markdown]]: the passes below, each a function named for what it does.
- [[src/cairn/model.py]]: the data types every reader returns.

## How the code meets its requirements {#how}

### Config {#config}
explains: [[REQ-SRC-001]], [[REQ-SRC-002]], [[REQ-SRC-004]], [[REQ-SRC-007]], [[REQ-SRC-008]], [[REQ-SRC-010]]

`cairn.toml` names the docs root and declares the **sources**: each has an ID, a path, a mode (`read-only` or
`editable`) and an ID pattern, a regular expression every requirement ID in it must match in full.
[[src/cairn/config.py::load_config]] reads it and refuses a config that cannot work: a missing key, a value that is not
text, an unknown mode, a pattern that does not compile, a path that does not exist, two sources with one ID, or two
sources whose paths overlap (a requirement must belong to exactly one source). Refusing is raising `ConfigError` with
what is wrong; the command line turns that into cairn not running, with code 2 ([[REQ-CMD-001]],
[[design/graph#commands]]), so the config code knows nothing of exit codes.

The resulting [[src/cairn/config.py::Config]] answers the questions the readers and the graph ask:

- `source_for(path)`: which source a file belongs to, if any.
- `page_id_for(path)`: a Markdown file's page ID, its path under the docs root without `.md` (`docs/spec/links.md` is
  `spec/links`). Markdown outside the docs root, such as `AGENTS.md`, has no page ID: its links are checked, but it is
  not a node.
- `looks_like_requirement_id(target)`: whether a link target matches any source's pattern, which is how the graph tells
  a requirement ID from a doc page.

How to write a `cairn.toml` is in [[guide/config]].

### Listing files {#listing}

[[src/cairn/repository.py::list_files]] runs `git ls-files --cached --others --exclude-standard`: every file git tracks
or would track, and nothing `.gitignore` excludes. Cairn therefore needs a git repository, and outside one it stops with
exit code 2.

[[src/cairn/repository.py::read_files]] sends each file to its reader by extension, and skips the rest. A file that is
not UTF-8 becomes an error finding, and the rest of the repository is still read. The language server passes the text
of open files with unsaved changes, which is used in place of the disk.

### Link syntax {#link-syntax}
explains: [[REQ-LNK-001]], [[REQ-LNK-011]]

Every reader finds links the same way, with [[src/cairn/links.py::find_links]], one line at a time. A link is
`[[target]]`, optionally followed directly by `{relation}`. Inline code spans are blanked out first, so a link written
inside backticks as an example is not a link; the Markdown reader also skips whole fenced code blocks. Each found link
records its columns, which the editor uses to highlight it.

### Markdown: pages, requirements and sections {#markdown}
explains: [[REQ-FMT-001]], [[REQ-FMT-005]], [[REQ-FMT-006]], [[REQ-FMT-007]]

[[src/cairn/markdown.py::read_markdown]] reads one file in a few passes:

1. **Mark code blocks.** Lines inside fenced code blocks (with backticks or tildes) are ignored by every later pass.
2. **Find headings.** Only ATX headings (`#` to `######`) are read. A trailing `{#id}` is the heading's explicit ID.
3. **Decide what each heading is.** This depends on where the file is:
   - In a file of a **source**, a heading with an explicit ID is a **requirement**, and its ID must match the source's
     pattern (otherwise it is an error). A heading without an ID only groups requirements and is not a node.
   - In any other page under the docs root, every heading is a **doc section**, with the ID `page#anchor`
     ([[#slugs]]).
   - A page itself is a node too, with its first level-1 heading as its title.
4. **Read each node's fields and body** ([[#fields]]).
5. **Find written links** on every line outside code blocks, each attached to the heading it is under (or the page,
   before the first heading), with its context ([[#parsed-file]]).

A requirement's body stops at the next heading of any level, so a nested requirement is a node of its own and is not
part of its parent's statement. A doc section's body runs to the next heading of the same or a higher level, so it
includes its subsections.

### Field lines, statements and notes {#fields}
explains: [[REQ-FMT-002]], [[REQ-FMT-003]], [[REQ-FMT-004]], [[REQ-FMT-008]], [[REQ-FMT-013]]

Lines of the form `key: value` directly under a heading, up to the first line that is not one, are **fields**. Known
keys on a requirement are `refines`, `revision`, `tags` and `withdrawn`; on a doc section, `explains` and `tags`. A
`withdrawn:` field sets the requirement's `withdrawn` reason (an empty field still withdraws it); the requirement is
read as any other, statement and fingerprint included, and what that means is up to the graph and tracking
([[design/tracking#withdrawn]]). An unknown key is
kept and shown, with a warning that it has no effect, and a `refines:` or `explains:` field with no link in it is a
warning too. Links on a `refines:` or `explains:` line carry that field as their context, which is how the graph knows
they are `refines` or `explains` links ([[design/graph#relations]]).

After the fields, a requirement's **statement** runs up to the first paragraph that starts with `Note:`; from there to
the end of its body are its **notes**, shown with it but not part of the statement. A doc section's body is its text.

The keys the spec added since slice 1 (`relies-on`, `tested-by`, `kind`) are not known to the code yet; they arrive in
slice 2c ([[plan]]).

### Anchors and slugs {#slugs}
explains: [[REQ-FMT-007]]

A doc section's anchor is its explicit ID if it has one. Otherwise it is the **slug** MkDocs would generate for the
heading, so that `[[architecture#the-parts]]` resolves exactly when the link on the rendered site would work.
[[src/cairn/markdown.py::slugify]] copies the rule of Python-Markdown's table of contents: drop link syntax, backticks
and `*`, strip accents, remove punctuation, lowercase, and join words with `-`. A slug already used on the page gets
`_1`, `_2` and so on. The function is cairn's own; no package is involved.

### What a reader returns {#parsed-file}

A [[src/cairn/model.py::ParsedFile]] holds:

- **nodes**: the page, requirements and sections, or the module and its symbols, each with its ID, kind, location, last
  line, title, text, notes and fields;
- **written links**: each `[[link]]` with its target text, its explicit relation if any, the node it is written in
  (its **origin**), its location, and its **context**: prose, a `refines:` or `explains:` field, another field, a code
  anchor, or a `Design:` line;
- **findings**: problems found while reading;
- for a page, its page ID and its anchors (anchor to node ID), which the graph uses to resolve `page#anchor`.

The context is what the graph needs to decide a link's relation without re-reading the file.

## Why it is built this way {#why}
explains: [[REQ-SRC-003]], [[REQ-SRC-005]]

**Files are listed through git**, not by walking folders. That keeps build outputs, virtual environments and editor
folders out without any configuration of cairn's own, which is what lets cairn work in any git repository
([[approach#portable]]).

**Sources have a mode, and refinement is a relation.** A source is `read-only` (requirements that came from outside,
such as a QMS, never edited in the repository) or `editable`. A refinement is any requirement with a `refines` link to
another; it is not a kind of source. At first, refinements and editable sources were the same thing. That fails for a
repository with no read-only requirements, such as cairn itself, whose requirements are editable but refine nothing, so
the two were separated. A source can require that its requirements refine those of another source (for a regulated
project, every `dev` requirement refines an `srs` requirement); that is configuration, not part of the model.

**Read-only requirements arrive as Markdown.** How requirements get from a QMS or another requirements tool into the
repository is out of scope ([[plan#deferred]]). Cairn assumes an importer writes Markdown in cairn's format, with a
`revision` field, and reads only that. A new revision is the natural trigger for suspects downstream.

**A requirement is a heading, not a list entry.** Each gets an anchor and a table-of-contents entry for free, a
statement can hold sub-lists and tables, and one parsing rule covers requirements and doc sections. The raw Markdown is
heavier than a list; the MkDocs plugin will render requirements compactly, and a list form can be added if headings
feel heavy in use.

**Reasons are not in requirements.** Requirements first had an inline `Rationale:` paragraph. It was dropped:
explanation belongs in the design docs, linked with `explains:` ([[approach#layers]]). A short `Note:` stays for
annotations that are not explanations ("wording from SRS rev C").

## Traps {#traps}

- [[src/cairn/markdown.py::slugify]] is a copy of Python-Markdown's rule, not MkDocs itself. It should be checked
  against a real build once the docs site exists (slice 4).
- A requirement's body stops at *any* heading; a doc section's runs to the next heading of the same or higher level.
  Treating them the same way would fold nested requirements into their parent's statement.
- Markdown outside the docs root is read for links but is not a node, so a link written there can only be a reference.

## Testing {#testing}

The readers are tested one file at a time, with the file's text written in the test (`tests/parts/test_markdown.py`,
`tests/parts/test_python_adapter.py`, `tests/parts/test_links.py`). Those on link syntax, on what a heading is, on
fields, statements and notes, and on slugs are design tests of the sections above ([[testing#kinds]]). The tests of
the config and of listing files (`tests/parts/test_config.py`, `tests/parts/test_repository.py`) are internal: what
they pin down is tested through the command line, in `tests/requirements/test_sources.py` and
`tests/requirements/test_commands.py`. The requirement tests of the format are in
`tests/requirements/test_format.py`: they write pages into a scratch repository and read what `cairn show` and `cairn
check` print.
