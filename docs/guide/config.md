# cairn.toml

Every repository that uses cairn has a `cairn.toml` at the folder cairn should treat as its root, usually the
repository root. Cairn finds it by walking up from the current folder. The rules are in [[spec/sources]]; how it is
read is in [[design/reading#config]].

## A complete example {#example}

```toml
docs_root = "docs"

[[source]]
id = "spec"
path = "docs/spec"
mode = "editable"
id_pattern = 'REQ-[A-Z]+-\d{3}'

[[rule]]
relation = "implements"
watches = "downstream"
level = "none"
```

## docs_root {#docs-root}

The folder whose Markdown files are pages. A page's ID is its path under this folder without `.md`:
`docs/design/graph.md` is `design/graph`. Markdown elsewhere (`README.md`, `AGENTS.md`) is checked for broken links
but is not a node. Defaults to `docs`.

## Sources {#sources}

Each `[[source]]` declares where requirements come from. Every key is required, and every value is text:

| Key | Meaning |
|---|---|
| `id` | A short name, unique among the sources |
| `path` | A folder or file, relative to the root; it must exist, and must not overlap another source's |
| `mode` | `editable`, or `read-only` for requirements that come from outside and are not edited here |
| `id_pattern` | A regular expression every requirement ID in the source matches in full; use a TOML literal string (`'...'`) so backslashes stay as written |

In a file of a source, a heading with `{#ID}` is a requirement, and its ID must match the pattern.

## Rules {#rules}

Each `[[rule]]` replaces the default rule for one relation and the ends it names. `relation` is `implements`, `tests`,
`refines` or `explains`; `watches` is `upstream`, `downstream` or `both`; `level` is `suspect`, `warn` or `none`. The
defaults, and what upstream means for each relation, are in [[REQ-RUL-003]] and [[design/tracking#rules]]. Most
repositories need none.

## What cairn refuses {#errors}

A missing or unreadable `cairn.toml`, a source missing a key, a source field that is not text, an unknown mode, a
pattern that does not compile, a path that does not exist, two sources with one ID, overlapping sources, or a rule
naming something unknown. Every command then stops with exit code 2 and says what is wrong.
