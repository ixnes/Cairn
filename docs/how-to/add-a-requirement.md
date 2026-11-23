# Add a requirement

From an idea to a requirement that is built, tested and explained. What makes a requirement good is in
[[guide/requirements]].

1. **Propose it.** A new or changed requirement is an intent change: the owner decides ([[approach#layers]]). Write
   the statement and say which design section will explain it before writing any code.
2. **Write it** in the spec page of its area (`docs/spec/`), as a heading with the next free ID in that area:

   ```markdown
   ### Link completion {#REQ-EDT-007}

   While a link is being typed, after `[[`, the language server offers the IDs that begin with what has been typed.
   ```

   If it narrows a broader requirement, add `refines: [[REQ-...]]` directly under the heading. Never reuse an ID; a
   withdrawn requirement keeps its heading, ID and statement, with a `withdrawn:` field
   ([[guide/requirements#withdrawing]]).
3. **Explain it.** Add its ID to the `explains:` line of the design section that says how the code meets it, or write
   that section ([[guide/links#docs]]).
4. **Implement it.** Link it from the docstring of the code that implements it.
5. **Test it.** Write one test per claim, each docstring starting with the claim and then `Tests [[REQ-...]]`
   ([[testing#claims]]). If it cannot be tested in this repository, say how it is tested with a `tested-by:` field
   ([[approach#limits]]).
6. **Check it.** `uv run cairn check` reports no errors; `uv run cairn show REQ-...` lists the design section, the code
   and the claims, and the claims together say exactly how the requirement behaves.
7. **Record it** under *Intent changes* on the branch's change page (`docs/changes/`).
