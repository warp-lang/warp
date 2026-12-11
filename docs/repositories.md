# How the two repositories work

**Status:** draft for review.

`warp` holds the specification and `warpc` holds the compiler. This document defines how work moves between them, what a merge requires, and where a decision is recorded. It is deliberately short: every rule here is one that is expensive to change once code exists in both repositories, and little else earns a place in it.

## 1. What lives where

| `warp` | `warpc` |
| --- | --- |
| The design, the syntax rules, the toolchain contract | The implementation of that contract |
| The example and test corpus (§4) | The checks that run the corpus |
| Decision records (§6) | The build, and unit tests of its own components |

The specification is upstream. A `warpc` behavior the specification does not describe is a bug in one of the two; when it is not obvious which, the issue goes against the specification, because that is where the answer has to be written down before it is implemented.

## 2. One change, one repository, one issue, one PR

A change that needs both a specification edit and a compiler edit is **two issues and two PRs**: the specification first, merged, then the compiler PR that names it. Neither bundles the other's work.

The reason is not tidiness. The contract is only stable if the implementation cannot drift from it silently, and the only way to guarantee that is for the specification text to exist before the code that implements it — reviewed as a specification, with its consequences visible. A single PR touching both lets the implementation define the spec by accident, which is the exact outcome the [design](design.md) exists to prevent.

## 3. How `warpc` consumes the specification

`warpc` records the `warp` commit it implements against in `SPEC.lock`: one line, the SHA. CI checks out `warp` at that commit and runs the corpus (§4) and the contract tests against it.

- A `warpc` change that depends on a specification change bumps `SPEC.lock` in the same PR, and that PR says which `warp` PR it depends on.
- Nothing is vendored and there is no submodule: one source of truth, and the pin is visible in the review.
- Moving the pin for any other reason is its own issue and its own PR, so a spec change never arrives as a side effect of an unrelated compiler change.

## 4. The corpus

Examples and tests live in `warp`, under `examples/` (programs that must check) and `tests/` (programs together with the diagnostics they must produce). They are the acceptance test for both repositories.

- A corpus case and the behavior it demands land together, in one PR.
- `warpc` never adds a case to the corpus the specification does not describe. If the case is right and the spec is silent, the spec changes first (§2).
- `warpc`'s own tests are for `warpc`: components in isolation, and the contract's objects — diagnostics, summaries — compared exactly, because §6 of the contract makes them an interface rather than text.

## 5. Merging

- **Required checks, identical in both repositories:** format, lint, build, test, and a docs link check. A check that exists in one repository and not the other is a bug in both.
- **Squash merge**, one commit per PR, commit subject equal to the PR title. One issue, one commit, one change: the history stays bisectable by issue.
- **No self-merge.** A human approves. An agent review may post findings and is never an approval.
- **Stacks are allowed.** Each PR in a stack closes its own issue and never its parent's.
- **No force-push after review starts.** Push new commits; the reviewer reads the delta.

## 6. Decisions

Anything decided in conversation that governs code gets a record: `docs/decisions/NNNN-short-title.md`, landed by its own issue and PR. A record states the decision, the alternatives considered, and what would reverse it.

Superseding a decision means a new record that names the old one. Records are not edited to say something different; a decision that changes its mind is a decision that happened twice, and the history should show it.

The open questions in the [design](design.md) and the [contract](toolchain-api.md) are decided this way, and closing one updates the document that raised it in the same PR.

## 7. What is deliberately not defined here

Directory layout, module boundaries, the release process, and version numbers. The first code proposes them, and they are cheap to change while a repository is small — which is the opposite of true for everything above.
