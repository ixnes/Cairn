# cairn

Cairn links requirement items, documentation, code and tests in a repository. It reports links that may no longer hold,
so docs cannot silently drift from code, and it lets coding agents follow the links to the intent behind the code
instead of grepping and reading unrelated files.

It is a development aid: its outputs are records of developer review, not quality records
([docs/spec/use.md](docs/spec/use.md)).

**Status:** slice 0. The spec and design are written; nothing is implemented yet. See [docs/plan.md](docs/plan.md).

## Where to start

- [docs/spec/index.md](docs/spec/index.md): what cairn does
- [docs/decisions.md](docs/decisions.md): why
- [docs/architecture.md](docs/architecture.md): the parts
- [docs/plan.md](docs/plan.md): the build order

## Development

```
uv sync
uv run pytest
```
