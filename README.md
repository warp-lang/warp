<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/warp-lang/.github/main/profile/warp-logo-white.svg">
    <img src="https://raw.githubusercontent.com/warp-lang/.github/main/profile/warp-logo.svg" alt="Warp" width="260">
  </picture>
</p>

# Warp

Warp is a statically typed, compiled language designed to be written mostly by AI agents working in parallel, and reviewed by humans. Many agents edit one codebase at the same time; humans read the meaning of each change rather than every line of text.

Warp is not a language for building AI agents. It's a language for writing software with them.

**Status: design stage.** There is no working compiler yet.

## Why Warp exists

Agents writing code today mostly use languages built for humans typing by hand, and that produces the same failures repeatedly:

- **Guess-and-compile loops.** An agent makes a change, the compiler returns a vague error, and the agent guesses again.
- **Merge conflicts and failed edits.** Text patches to shared files break when several agents touch the same code.
- **Review overload.** Reviewers read large text diffs and cannot see what a change actually does.
- **Slow checks.** Every agent iteration waits on a full build, multiplied by the number of agents.

Warp attacks these in the language and the toolchain, not with workarounds around them.

## Goals

1. **Parallel authorship.** Many agents change one codebase with few conflicts. Modules have explicit interfaces, and items have stable IDs, so an edit targets "the body of `parse_header`" rather than a line number.
2. **Structural editing.** Code is stored as a canonical syntax tree with one formatter, so every change has a minimal, predictable diff.
3. **Errors that name the fix.** Diagnostics carry stable codes, precise locations, expected and found types, and machine-applicable fix edits. The same mistake always produces the same message.
4. **Contracts in signatures.** Effects, preconditions, and error cases are declared in the signature and checked by the compiler. Examples attached to a function run as tests.
5. **Semantic review.** Every change arrives with a summary of its signature, effect, contract, and test changes, so reviewers judge meaning instead of text.
6. **Traceability.** Every change records its author (agent or human), its task, its parent change, and the checks it passed.
7. **Fast, incremental checking.** The checker recomputes only what an edit affects, and results are shared across agents.
8. **Native performance.** Compiled code competitive with C and Rust on compute-heavy work.

## Non-goals

- Replacing Python, JavaScript, or other general-purpose languages in the first version.
- Supporting multiple syntactic styles. There is one canonical form.
- Optimizing for handwriting speed. Readability and reviewability come first.
- Dynamic features such as runtime metaprogramming or monkey-patching.

## Who it's for

- **Agents** writing most of the code. They need a small, regular grammar and errors they can act on.
- **Reviewers** reading semantic summaries and spot-checking code.
- **Tool builders** consuming the typed IR and diagnostics.

## Syntax

Warp uses C- and Java-style syntax — braces and familiar operators — so models already know its patterns. Novelty lives in the semantics and the tooling, not the spelling.

## Repositories

| Repository | Contents |
| --- | --- |
| [warp](https://github.com/warp-lang/warp) (this repo) | Language design, specification, example programs, and the test corpus. |
| [warpc](https://github.com/warp-lang/warpc) | The compiler: parser, checker, lowering, and structured diagnostics. |

## Current state and next milestones

Warp is in the design stage. The next milestones are:

1. The grammar specification.
2. A baseline task set for measuring agent performance.
3. A prototype of the canonical syntax tree.

The reasoning behind these goals and milestones, what the first version keeps, and the questions still open are in [docs/design.md](docs/design.md). The interface agents edit, check, and review through is [docs/toolchain-api.md](docs/toolchain-api.md), the syntax rules with the measurements behind them are in [docs/syntax.md](docs/syntax.md), how this repository works with the compiler repositories is in [docs/repositories.md](docs/repositories.md), and decisions that govern code are recorded in [docs/decisions/](docs/decisions/).

## Contributing

Every change starts as an issue and lands as its own pull request that closes it. Read [AGENTS.md](AGENTS.md) before opening either, and check the open issues here for work already in flight before starting.
