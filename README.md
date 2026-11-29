# cairn

Cairn links requirements, documentation, code and tests in a repository. It reports links that may no longer hold,
so docs cannot silently drift from code, and it lets coding agents follow the links to the intent behind the code
instead of grepping and reading unrelated files.

It is a development aid: its outputs are records of developer review, not quality records
([docs/approach.md](docs/approach.md#not-quality-records)).

**Status:** slice 2a. `cairn check`, `cairn show` and `cairn diff` work for Markdown and Python; `cairn status`,
`cairn clear`, `cairn review` and `cairn accept` track and review every link. A VS Code extension
([editors/vscode](editors/vscode/README.md)) follows links in the editor. See [docs/plan.md](docs/plan.md).

## Where to start

- [docs/approach.md](docs/approach.md): why cairn exists, and how written intent organizes review
- [docs/spec/index.md](docs/spec/index.md): what cairn does
- [docs/architecture.md](docs/architecture.md) and its design pages: how it is built, and why
- [docs/guide/](docs/guide/): how to use it
- [docs/plan.md](docs/plan.md): the build order
- [docs/testing.md](docs/testing.md): how the tests are written and reviewed

## License

Apache License 2.0. See [LICENSE](LICENSE).

## Development

```
uv sync
uv run pytest
uv run cairn check
uv run cairn show REQ-LNK-001
uv run cairn diff main
```
