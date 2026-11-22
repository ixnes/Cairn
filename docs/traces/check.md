# Trace: cairn check

What happens, hop by hop, when you run `uv run cairn check` in a repository. Every other command starts with the
same first five hops. The parts are in [[architecture#parts]]; why each works as it does is in its design page.

## 1. The command line {#cli}

[[src/cairn/cli.py::main]] parses the arguments with `argparse`. For every command but `lsp`, it takes the current
folder (or `--root`) as the place to start and calls [[src/cairn/cli.py::_load]].

## 2. Finding and reading the config {#config}

[[src/cairn/config.py::find_root]] walks up from the start folder to the nearest `cairn.toml`.
[[src/cairn/config.py::load_config]] reads it into a [[src/cairn/config.py::Config]]: the docs root, the sources and
the rules. A problem here raises `ConfigError`; `main` prints it and exits with code 2 ([[design/reading#config]]).

## 3. Listing the files {#listing}

[[src/cairn/repository.py::list_files]] runs `git ls-files --cached --others --exclude-standard` in the root. Outside a
git repository, or without git, it raises `RepositoryError`, and `main` exits with code 2
([[design/reading#listing]]).

## 4. Reading each file {#reading}

[[src/cairn/repository.py::read_files]] sends each `.md` file to [[src/cairn/markdown.py::read_markdown]] and each `.py`
file to [[src/cairn/adapters/python.py::read_python]], and skips the rest. Each returns a
[[src/cairn/model.py::ParsedFile]]: nodes, written links with their context, and findings. A file that is not UTF-8
becomes one error finding ([[design/reading#markdown]], [[design/python#story]]).

## 5. Building the graph {#graph}

[[src/cairn/graph.py::build_graph]] collects every node (an ID used twice is an error), then sends each written link
through `_add_written_link`: resolve the target ([[design/graph#resolving]]), decide the relation
([[design/graph#relations]]), and either merge it into a tracked link ([[design/graph#merging]]) or keep it as a
reference. Each broken link or impossible relation becomes a finding with the link's columns. Last, every test that
neither links a requirement nor is marked internal becomes an error ([[design/graph#tests]]).

## 6. Printing the findings {#print}

Back in `main`, [[src/cairn/cli.py::_check]] sorts the graph's findings by file, line and message, prints each as
`path:line: error: message`, then a summary line (`755 nodes, 349 tracked links, 640 references; 0 errors, 0
warnings`). It returns 1 if there was any error, otherwise 0; warnings never fail the check.

## Where it can stop early {#stops}

| Where | Why | Exit code |
|---|---|---|
| Hop 2 | no `cairn.toml`, or one that cannot work | 2 |
| Hop 3 | not a git repository, or no git | 2 |
| Hop 6 | at least one error finding | 1 |
