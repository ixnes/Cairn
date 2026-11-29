# Approach

Why cairn exists and how it expects to be used. Read this first; [[architecture]] says how it is built and
[[spec/index]] says what it must do.

## The problem: context lost to delegation {#problem}

Writing code yourself leaves you with context nobody wrote down: what the code is for, why it is shaped the way it is,
which cases you thought through, where to look when it breaks, and a feel for whether it still does what you meant.
When a coding agent writes the code, you do not get that context, and reading the code afterwards rebuilds only part of
it, slowly.

Cairn's approach is a way to make up for that loss. Each piece of an author's unwritten context gets something written
in its place, the pieces are linked, and cairn tells you when a link may no longer hold. The written intent then
organizes the review of the code; it does not replace it. The tool supports the approach; the approach is the point.

The same holds for any reader who arrives cold: a new colleague, a reviewer, or a coding agent with no memory of earlier
sessions. Docs written once fall out of step with the code and are then believed; linked docs that cairn checks do not
drift silently, and agents can follow the links instead of grepping and reading unrelated files. The person who
delegated the writing is the reader cairn is built around.

Cairn builds on established documentation conventions: one design doc per part, `[[links]]` checked by a tool, a change
page per branch. It adds a requirements layer above them, suspect links, and a query layer for agents.

## What stands in for the author's context {#stand-ins}

| What writing the code gave you | What stands in for it |
|---|---|
| What it is for, and what it must never be | Principles ([[#principles]]) |
| What it is supposed to do | Requirements ([[spec/index]]) |
| How it works, and why it is shaped this way | Design docs, one per part ([[architecture#parts]]) |
| What was tried and dropped | The rejected alternatives in each design doc, and the reversals on the change pages |
| The cases you thought through | The claims of the tests ([[#tests]]) |
| Where to look when something breaks | The link graph |
| Knowing that it still matches what you meant | Suspect links and the review of their clearances |
| What changed while you were not watching | Change pages and their intent changes (`docs/changes/`) |
| Confidence that the whole thing works | End-to-end tests |
| Knowing what you did not test | Declared limits (`tested-by:`) and reported gaps ([[#limits]]) |

## Requirements, design docs and change pages {#layers}

Requirements are the primary intent: each states one thing that must be true, and nothing else. Explanation does not
live in a requirement. How the code meets a requirement, why it is built that way and what was rejected live in the
design doc of the part that implements it, linked with `explains:`. A fact may appear in a requirement and in a design
doc when one links the other; the design doc restates it to tell the story, not as a second statement of intent.

A change page (`docs/changes/`) is the history of one branch: what intent changed, what was decided, and what was run.
Its entries are never deleted; a reversal is added beside an entry. When a decision on a change page is still how
cairn works, its substance belongs in a design doc too, so a reader does not have to read history to learn the present.

## Review is organized by intent {#review-intent}

The person steering the work still reviews the code. They have to be able to explain it, to find cases nobody covered,
to catch an agent building a second mechanism beside one that already exists, and to push back on how something was
built even when it meets every requirement: engineering judgment is not all written down as requirements, and should
not have to be.

What changes is what gives the review its structure. Intent (requirements, decisions and the claims tests make) is the
map; the code is read against it, arriving at each part through a link that says what it is for. A review moves back
and forth between four questions:

1. **What intent changed?** The change page's intent changes, new and changed principles, requirements and claims, and
   suspect links.
2. **Do the claims capture it?** Read the claims of the tests under each changed requirement. They should say exactly
   how it behaves; a missing case is a missing sentence.
3. **Does each test enforce its claim?** Read one test against its claim, and check it enforces nothing weaker.
4. **Is the implementation acceptable?** Read the code that implements the changed intent. Can you explain it? Does it
   reuse what exists? Is it robust? Which cases did the claims miss? A missed case becomes a new claim.

The first two questions are plain language, and only the person steering the work can answer them. The last two are
narrower and can be shared with another reviewer, an agent or tooling, but not handed off entirely.

Rejected: reviewing intent *instead of* code. The reviewer still has to be able to explain the code, find cases nobody
covered, catch a second mechanism built beside an existing one, and disagree with how something was built when it meets
every requirement.

## Tests are the most detailed layer of intent {#tests}
explains: [[REQ-QRY-016]], [[REQ-QRY-018]], [[REQ-LNK-014]], [[REQ-LNK-015]], [[REQ-LNK-021]]

Tests are not only checks that the code works. A test's **claim**, written where the test's language puts a
description (in Python, the first paragraph of the docstring), states one detail of required behavior, and the test
enforces it. The claims under a requirement are the requirement at its highest level of detail, which gives a way to
organize thinking about testing: tests are the lowest layer of the hierarchy of intent.

```
principle                    intent no test can show         outputs are not quality records
requirement                  what must be true               cairn check reports links that cannot hold
  refinement                 a narrower requirement          (where there is one)
    requirement test claim   one observable case, exactly    a Design: line that links a requirement is an error
      test body              the check that enforces it
design section               how a part meets its requirements
  design test claim          one detail of how the part works
```

Claims are not requirements: they have no IDs and nothing links to them except through their test. But they are
reviewed as intent, so:

- A claim is written in the project's vocabulary and makes sense without reading the test body.
- A test makes one claim.
- Changing what a test claims is an intent change, flagged like a change to a requirement. Making a failing test pass by
  weakening its claim is the clearest case.

### Three kinds of test {#kinds}

A requirement says what someone outside the code observes, so only a test that observes it from outside can show that
it holds. A unit test calls one part from inside, under conditions its author chose: between the part and the product
are the caller, the wiring and the real environment, and the unit test skips them. It gives early warning, says where
a failure is and pins down detail. It is not evidence that a requirement holds. So tests come in three kinds, told
apart by what they link:

- A **requirement test** runs the product through an interface its spec names, on a real repository, and fakes nothing
  inside the product. It links the requirement, and its claim is the requirement at its finest detail, in the user's
  words. Only requirement tests count toward a requirement being tested. It is laid out the way a tester would carry it
  out, as setup, steps and expected results, so that it can be rendered into a test protocol a person could perform
  ([[testing#requirement-tests]]).
- A **design test** calls one part directly and checks that it does what its design section says. It names the
  section. Design tests are for the parts that deserve them: a design element important or complex enough that its
  behavior should be spelled out, or critical enough to safeguard. They are not asked of every part.
- An **internal test** is any other test, kept on purpose and marked with its reason: usually to cover code or to say
  where a failure is, sometimes to pin down behavior nobody decided on.

A test that is none of the three is an error ([[REQ-LNK-014]]). Which kind a test should be is a judgement that review
keeps: cairn cannot tell whether a test fakes something. Here, the product's interfaces are those of this repository;
testing that needs more than this repository is declared ([[#limits]]). How cairn's own tests are laid out is in
[[testing]].

Turning a requirement test into a design or internal test removes a claim from under its requirement, so it is an
intent change.

Rejected: treating tests only as checks of the code. Reviewers then have to read test code to learn what behavior is
required, which is the barrier claims remove. Also rejected, for now: giving claims IDs of their own, which would
duplicate each test's name and make every claim a link to maintain. Also rejected, after it was the rule until the
`docs-and-tests` branch: letting any test link a requirement, on the view that end-to-end and unit tests differ only
in level of detail. A test that called the config reader then stood as evidence for what the command line does, and 55
of 75 tested requirements had no test that ran cairn at all ([[changes/docs-and-tests]]).

## Principles {#principles}
explains: [[REQ-FMT-011]], [[REQ-LNK-013]], [[REQ-LCK-004]], [[REQ-QRY-019]]

A **principle** is intent the owner holds about the software that no test can show: what it is for, what it must never
be, how it should feel to use. Principles live in design docs, beside the explanation that gives them meaning, and are
marked `kind: principle` ([[REQ-FMT-011]]). They are not tested and are never a gap. A principle does not
have to be linked to anything; a requirement that exists to serve one says so with `refines`, and is reviewed when the
principle changes. Changing a principle is an intent change, and cairn reports it until it is reviewed. Agents are
shown principles before they work. The direction is the same as refinement between requirements: the principle is
upstream.

Some intent cannot be tested, such as what cairn is for, yet it is among the most important intent the owner holds.
Kept as requirements, such statements could never be implemented or tested and would be gaps forever ([[#limits]]);
as principles they stay deliberate to change without pretending to be testable.

Rejected: a `kind: goal` for requirements satisfied by refinement. It keeps untestable statements in the spec, where
everything else can be tested, and makes every project sort its requirements that way.

Cairn's own principles follow. They will carry `kind: principle` once [[REQ-FMT-011]] is built.

### What cairn is {#what-cairn-is}

Cairn is a development aid. It links requirements, documentation, code and tests in a repository, reports links that
may no longer hold, and answers questions about the links for people and coding agents.

### Outputs are not quality records {#not-quality-records}

Cairn's outputs (the lock file, clearances, review records, reports and query results) are records of developer review.
They are not quality records, and they do not replace code review, design verification or any other quality process.

### Portable across repositories {#portable}

Cairn works in any git repository. It does not depend on the project's build system or documentation generator, and it
supports a project's languages through language adapters.

## Limits are declared, not hidden {#limits}
explains: [[REQ-FMT-010]], [[REQ-FP-005]], [[REQ-QRY-017]]

A repository is not a complete, self-testing artifact. Some requirements can only be tested when the whole system is put
together, some are checked by hand, and some are not tested at all. Each requirement says which: tests here link to it,
or a `tested-by:` field says how it is tested otherwise. Requirements whose refinements are all tested or declared count
too, because some requirements can only be tested through their refinements, such as "every language adapter does X"
with one tested refinement per language. A requirement that is none of these is a gap, and cairn reports it. Cairn
cannot tell whether anything is tested enough; that is left to review.

A declaration is honest about a limit; a gap is a limit nobody acknowledged. Because a declaration can also be used to
silence a gap, it is part of the requirement's fingerprint: changing one is an intent change, like changing a claim,
and makes the requirement's links suspect. Cairn does not judge where or how the testing happens: a URL to another
repository's suite, a manual protocol in a QMS and "not tested: needs hardware we do not have" are all valid.

## Beyond one repository {#beyond}
explains: [[REQ-SRC-006]], [[REQ-LNK-012]], [[REQ-EDT-006]]

Cairn does not assume how a project splits its repositories or organizes its requirements. Each repository's link graph
stands on its own. When one component depends on how another behaves, the other's requirements are copied in as a
pinned, foreign source, and a requirement here `relies-on` them; updating the pin is how a change crosses over, as
suspect links to review. Several repositories open together can be navigated as one workspace, but each keeps its own
reviews. A system repository with the system requirements and the full end-to-end setup is one good way to work, and
nothing in cairn requires it: cairn offers mechanisms, not a structure.

Rejected: live links into another repository (`[[other-repo:REQ-X]]`), which make checking depend on another
repository's current state; and one link graph over a whole workspace with suspicion crossing repositories, which ties
every repository's review to every other's and leaves unclear whose lock file records a review.

This is the least tried part of the approach. It was worked out in conversation, without a multi-repository project to
test it on, and aims to be light and to constrain nothing. Expect it to change once it is used in earnest.

## Plain vocabulary {#vocabulary}

Cairn is meant to be usable in regulated settings, such as medical device software, as a development aid whose outputs
are not quality records ([[#not-quality-records]]). So, where it is reasonable, it avoids regulated terms: *review*
rather than *approval*, *link graph* rather than *traceability*, and the relation `tests` rather than `verifies`.
*Requirement* stays, because renaming it would confuse more than it helps. The words themselves are a writing rule in
[[style#vocabulary]]; they were a requirement ([[REQ-USE-005]]) until it was withdrawn, because no test or
verification step could check them in a meaningful way.

Requirements were first called *items* (`REQ-ITM`). The owner found that unintuitive, so they are requirements
everywhere, and the area is `REQ-FMT`.


## What cairn does about it {#cairn}

- It checks that every link resolves and every relation can hold ([[spec/links]]).
- It marks a link suspect when one end changes in a way that may break it, and keeps the review of each clearance
  ([[spec/tracking]]).
- It answers questions about the links for people and agents, so they follow links instead of searching
  ([[spec/queries]]).
- It shows each requirement with the claims of the tests linked to it ([[REQ-QRY-016]]).
- It reports requirements that are neither tested nor declared ([[REQ-QRY-017]]).
