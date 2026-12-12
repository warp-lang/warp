# How the repositories work

**Status:** draft for review.

`warp` holds the specification, `warpboot` holds the Rust bootstrap compiler, and `warpc` holds the compiler written in Warp ([decision 0001](decisions/0001-bootstrap-compiler-in-rust.md)). This document defines how work moves between them, what a merge requires, and where a decision is recorded. It is deliberately short: every rule here is one that is expensive to change once code exists in more than one repository, and little else earns a place in it.

## 1. What lives where

| `warp` | `warpboot` | `warpc` |
| --- | --- | --- |
| The design, the syntax rules, the toolchain contract | The contract, implemented in Rust for the subset `warpc` needs | The contract, implemented in Warp |
| The example and test corpus (§4) | Runs the corpus | Runs the corpus once it self-hosts |
| Decision records (§6) | — | — |

The specification is upstream. A compiler behavior the specification does not describe is a bug in one of the three; when it is not obvious which, the issue goes against the specification, because that is where the answer has to be written down before it is implemented.

## 2. One change, one repository, one issue, one PR

A change that needs a specification edit and a compiler edit is **one issue and one PR per repository**: the specification first, merged, then the compiler PR that names it. Neither bundles the other's work, and a change needed in both compilers is two more.

The reason is not tidiness. The contract is only stable if the implementation cannot drift from it silently, and the only way to guarantee that is for the specification text to exist before the code that implements it — reviewed as a specification, with its consequences visible. A single PR touching both lets the implementation define the spec by accident, which is the exact outcome the [design](design.md) exists to prevent.

## 3. How the compilers consume the specification

Each compiler records the `warp` commit it implements against in `SPEC.lock`: one line, the SHA. CI checks out `warp` at that commit and runs the corpus (§4) and the contract tests against it.

- A compiler reads `std`'s declarations from the same checkout: `std/std.warp` at the pinned commit is the whole surface, and there is no second copy of it anywhere ([stdlib.md](stdlib.md) §1).
- A compiler change that depends on a specification change bumps `SPEC.lock` in the same PR, and that PR says which `warp` PR it depends on.
- Nothing is vendored and there is no submodule: one source of truth, and the pin is visible in the review.
- Moving the pin for any other reason is its own issue and its own PR, so a spec change never arrives as a side effect of an unrelated compiler change.

## 4. The corpus

Examples and tests live in `warp`, under `examples/` (programs that must check) and `tests/` (programs together with the diagnostics they must produce). They are the acceptance test for every repository.

- A corpus case and the behavior it demands land together, in one PR.
- `warpc` never adds a case to the corpus the specification does not describe. If the case is right and the spec is silent, the spec changes first (§2).
- A compiler's own tests are for that compiler: components in isolation, and the contract's objects — diagnostics, summaries — compared exactly, because §6 of the contract makes them an interface rather than text.

**The parity rule.** While two implementations of the contract exist, both run the corpus and their contract objects are compared exactly: item for item, code for code, span for span, fix for fix. A difference is a bug in one of them, and which one is decided by the specification.

- `warpboot` is the reference from the first corpus case until `warpc` passes corpus parity.
- `warpc` is the reference after that; a bootstrap disagreement is then a bootstrap bug, and the bootstrap is frozen except for fixes that restore parity.

This is the reason the contract compares objects rather than messages, and the reason a corpus case records its expected diagnostics rather than its expected output text.

## 5. Merging

- **Required checks, identical in every repository:** format, lint, build, test, the structural merge check ([decision 0004](decisions/0004-merges-are-verified-not-performed.md)), the parity run where a compiler exists, and a docs link check. A check that exists in one repository and not another is a bug in all of them.
- **Squash merge**, one commit per PR, commit subject equal to the PR title. One issue, one commit, one change: the history stays bisectable by issue.
- **No self-merge.** A human approves. An agent review may post findings and is never an approval.
- **Stacks are allowed.** Each PR in a stack closes its own issue and never its parent's.
- **No force-push after review starts.** Push new commits; the reviewer reads the delta.

## 6. Decisions

Anything decided in conversation that governs code gets a record: `docs/decisions/NNNN-short-title.md`, landed by its own issue and PR. A record states the decision, the alternatives considered, and what would reverse it.

Superseding a decision means a new record that names the old one. Records are not edited to say something different; a decision that changes its mind is a decision that happened twice, and the history should show it.

The open questions in the [design](design.md) and the [contract](toolchain-api.md) are decided this way, and closing one updates the document that raised it in the same PR.

## 7. Types of work

Every issue and every pull request carries **exactly one type**, written as a prefix on its title and as a `type/…` label. The type says what the change does for someone who uses the repository; the title says what it is.

| Prefix | Label | What it means | Example title |
| --- | --- | --- | --- |
| `FEAT` | `type/feat` | The language or a toolchain gains a capability. In `warp`, a new promise written into the specification is a feature: the specification is the product. | `FEAT: Specify item identity, digests, and revisions` |
| `BUG` | `type/bug` | Something the specification or a compiler promises does not happen as promised. | `BUG: Printer drops the trailing comma on a broken argument list` |
| `REF` | `type/ref` | Behavior unchanged; structure of the implementation changed. | `REF: Split the checker into name resolution and type checking` |
| `PERF` | `type/perf` | Behavior unchanged; the same work done faster. | `PERF: Stop rebuilding the item index on every check` |
| `TEST` | `type/test` | The corpus, a fixture, or the harness that runs them. | `TEST: Add a corpus case for an unhandled error case` |
| `DOCS` | `type/docs` | Text about what already exists: a guide, a README, an example that illustrates rather than promises. | `DOCS: Explain how a package is laid out` |
| `CHORE` | `type/chore` | Build, dependencies, labels, release mechanics, repository configuration. | `CHORE: Track work with typed issues` |
| `DEC` | `type/dec` | A decision record that settles an open question, with the documents it forces. | `DEC: Error cases are declared in the return type` |

The rules:

- **One type, never two.** A change that is a feature and a fix is two issues and two pull requests (§2). A PR inherits its issue's type and repeats the prefix, so the squash subject and the issue title agree (see §5).
- **The list is capped at ten.** Adding a type is its own issue; adding an eleventh requires retiring one in the same pull request. The cap is the point: a typology of eight asks a writer to pick one of eight and get it right, while a vocabulary of fifteen asks them to guess, and a guess recorded as metadata is worse than no metadata.
- **The type describes the change, not the file it lands in.** A specification PR that promises new behavior is `FEAT` even though every byte of it is prose; a `README` correction is `DOCS` even though it is in the same file.
- **Pick by what the reader gains.** A change that promises behavior the reader did not have is `FEAT`; one that repairs a promise is `BUG`; one that changes nothing observable is `REF`, `PERF`, or `DOCS`. If no type fits without an argument, the change is probably two changes, and §2 already says so.

## 8. What is deliberately not defined here

Directory layout, module boundaries, the release process, and version numbers. The first code proposes them, and they are cheap to change while a repository is small — which is the opposite of true for everything above.
