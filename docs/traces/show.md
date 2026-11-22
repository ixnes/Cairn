# Trace: cairn show

What happens, hop by hop, when you run `uv run cairn show REQ-LNK-007`.

## 1. The graph {#graph}

[[src/cairn/cli.py::main]] loads the config and builds the graph exactly as `cairn check` does, hops 1 to 5 of
[[traces/check]]. Findings are not printed.

## 2. Looking up the node {#lookup}

[[src/cairn/cli.py::_show]] looks the ID up in `graph.nodes`. If it is not there, it prints up to three close IDs
(Python's `difflib`) and exits with code 1.

## 3. Describing it {#describe}

[[src/cairn/show.py::describe]] builds the text:

1. The ID and its kind in words ([[src/cairn/show.py::kind_label]]): `requirement in source spec`, `test`, `section`.
2. Where it is, its title, its fields, its text and its notes.
3. Its tracked links ([[src/cairn/graph.py::Graph.links_of]]), each read from this node's side. For each link,
   [[src/cairn/show.py::subject_of]] works out which end acts (the code implements, the test tests, the refining
   requirement refines, the doc explains), and the link gets an active label ("implements") or a passive one
   ("implemented by"), with every place it is written ([[design/graph#commands]]).
4. Under each linked test, the test's claim, or "(no claim)" ([[design/python#claims]]).
5. The references that point at the node ([[src/cairn/graph.py::Graph.references_to]]).

## 4. Printing {#print}

`_show` prints the text and exits with 0. Links are sorted by their text, which for a requirement puts "explained by" first, then
"implemented by", "refined by" and "tested by": the design section to read first, then the code, then the claims.
