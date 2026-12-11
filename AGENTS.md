# AGENTS.md

Instructions for agents (and humans) working in the `warp` repository. It holds the language design, specification, examples, and test corpus.

Read this file before you do anything else.

## The one rule everything else follows

**Every change gets its own issue and its own pull request, and the pull request must close the issue.**

That means:

1. **Find or file an issue first.** Search this repository's GitHub issues for one that already covers the work. If there is one, use it and say so. If there is not, open one before you write any code, and describe the problem and the intended outcome, not the implementation.
2. **One issue, one PR.** Do not bundle unrelated fixes into a PR because you noticed them along the way. File a separate issue for each one and leave it for its own PR.
3. **Every PR closes its issue.** Put `Closes #<issue-number>` on its own line in the PR description. A PR without a closing reference is not ready for review.
4. **Never push directly to `main`.** Work on a branch, open the PR, and let it be reviewed and merged.
5. **Do not merge your own PR** unless the owner explicitly asks for that specific merge.

If you are blocked on an issue, say so on the issue and stop. Do not silently widen the scope to route around it.

## Issues

- **Where:** issues are GitHub issues on this repository. File and discuss them there, not in a separate tracker or a file in the repo.
- **Title:** the problem, stated in the present tense, prefixed with its type: "FEAT: Parse failure reports the wrong line", not "Fix effect checking". The eight types are defined once, in [how the repositories work](docs/repositories.md) §7, and a type is also a label (`type/…`).
- **Body:** what happens now, what should happen, and how a reviewer can tell the two apart. Link related issues and the design section that governs the behavior.
- **Scope:** a single, reviewable unit of work. If it needs "and also", it is two issues.
- **Labels:** apply the best-fitting existing label. Do not invent new ones without asking.

## Pull requests

- **Title:** matches the change and repeats its issue's type prefix, e.g. `FEAT: Specify effect declarations in function signatures`. Reference the issue number if the project convention uses it.
- **Description:** `Closes #<n>`, then a short semantic summary: what changed in the spec or corpus, and what a reviewer should check.
- **Size:** the smallest change that resolves the issue. A reviewer should be able to verify it in one sitting.
- **Checks:** run whatever the repository provides (formatting, spec lint, corpus tests) before opening the PR, and say in the description what you ran and what it produced. Never claim a check passed that you did not run.

## Working in this repository

- The design is not settled. When the spec is silent or ambiguous, raise it on the issue and get a decision instead of encoding a guess into the spec.
- There is one canonical form. Do not introduce alternative syntax, dialect flags, or "either style works" language.
- Specification changes need a rationale a human reviewer can follow on its own: the failure mode being removed, and the concrete example that shows the new behavior.
- Examples in this repository double as the test corpus for the compiler. They must be valid, minimal, and cover the failure cases they claim to cover.
- Keep design decisions in the specification, not in chat history, PR comments, or commit messages.

## Commits

Small, self-contained, and described by what they change. Do not amend or force-push a branch under review unless you are asked to.
