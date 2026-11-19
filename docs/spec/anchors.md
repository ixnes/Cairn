# Anchors in code

### Three anchor levels {#REQ-ANC-001}

A link in code attaches to an anchor: a **module** (a whole file), a **symbol** (a class, function or method, as the
language adapter reports them) or a **region** (a marked span).

### Attaching a link {#REQ-ANC-002}

A link attaches to:

1. the symbol whose docstring contains it, or whose definition directly follows the comment block that contains it
   (decorators and attributes count as part of the definition);
2. otherwise the module, when it is in the module docstring or in the comments before the first statement;
3. otherwise the innermost region or symbol that encloses it.

### Regions {#REQ-ANC-003}

A region starts at a comment whose text starts with `§` followed by a title, and ends at the next comment whose whole
text is `§`. Links in the start comment attach to the region. Regions can nest, and cannot cross a symbol boundary.

### A line is governed by every enclosing anchor {#REQ-ANC-004}

The anchors that govern a line of code are every region, symbol and module that encloses it, innermost first. Their
links are the intent for that line.
