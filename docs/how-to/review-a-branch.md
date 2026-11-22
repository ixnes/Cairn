# Review a branch

How to review a branch an agent wrote, starting from what intent changed. Why review goes this way is in
[[approach#review-intent]].

1. **Read the change page** (`docs/changes/<branch>.md`): its summary, then its *Intent changes*. Each is a requirement,
   principle or claim the branch added, changed or withdrew, and each needed your yes.
2. **See what changed in intent:** `uv run cairn diff main` lists requirements, pages, sections and tests added,
   removed or changed, with their changed lines, and tracked links added and removed.
3. **Read the claims under each changed requirement:** `uv run cairn show REQ-...` lists the design section that
   explains it (read it first), the code that implements it, and each test's claim. Together the claims should say
   exactly how the requirement behaves; a missing case is a missing sentence.
4. **Check that each new test enforces its claim**, and nothing weaker.
5. **Read the code against the claims.** Can you explain it? Does it reuse what exists? Which cases did the claims
   miss? A missed case becomes a new claim, and a test.
6. **Review the links.** `uv run cairn status` lists what waits. A suspect link needs a clearance before review, usually
   from the agent (`cairn clear`). In VS Code, press **Review next** in cairn's sidebar and go link by link: each opens
   with its diff or both ends, and the question to answer ([[guide/editor#review]]). On the command line,
   `cairn review` shows the same, grouped by cause, and `cairn accept` or `cairn reject` records your verdict.
7. **Check the change page's *Verification*** says what was run, and run `uv run cairn check` and `uv run pytest`
   yourself.

The lock file and snapshots that review writes are committed with the branch.
