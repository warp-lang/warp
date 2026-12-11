# Roadmap

**Status:** draft for review. What each version contains, what is planned but not yet specified, and what is implemented versus only written down.

This is a claim, not a promise. The specification is the commitment: a row here says where work is aimed, and the documents say what is true. A row changes in the same PR that changes the fact it describes.

## 1. Status vocabulary

Four words, and nothing else:

| Status | Means |
| --- | --- |
| `planned` | Decided in conversation or in a decision record, not yet specified. Has no version number yet. |
| `specified` | Written into the specification, marked with the version it belongs to, implemented nowhere. |
| `building` | Implemented in at least one compiler; not yet passing the corpus in every repository. |
| `shipped` | Released: every required check passes, in every repository, at the version named. |

A feature moves left to right and never back. If it needs to move back, it was two features.

## 2. The language is at 0.1.0

`VERSION` reads `0.1.0`, and `0.1.0` is **specified and shipped nowhere**. The whole of the current specification is one version, because it arrived at once and nothing implements it yet: the grammar, the type system, the execution model, identity, the corpus format, the standard surface, and the diagnostic catalog.

The contract is at `2.0.1` and cut against language `0.1.0` ([versions.md](versions.md) §4). It is a published interface even though no implementation ships it.

## 3. Getting 0.1.0 shipped

Implementation progress is tracked here rather than as version numbers, because the language version moves only when the specification moves, and these milestones mostly do not move it.

| Milestone | Repository | Delivers | Status |
| --- | --- | --- | --- |
| M0 | `warpboot` | CLI, `contract` handshake, `serve` framing over stdio, `SPEC.lock`, CI | `planned` |
| M1 | `warpboot` | Lexer and parser over [grammar.md](grammar.md), syntax diagnostics from [diagnostics.md](diagnostics.md) §3 | `planned` |
| M2 | `warpboot` | Printer, and `parse(print(t)) == t` over the corpus | `planned` |
| M3 | `warpboot` | Canonical tree, `w1:` IDs and their records, `patch`, revision ([identity.md](identity.md)) | `planned` |
| M4 | `warpboot` | Checking: names, types, effects, contracts, examples; every code with its fix | `planned` |
| M5 | `warpboot` | Evaluation, `example` blocks running, `std` implemented | `planned` |
| M6 | `warpc` | The first corpus case checked by a compiler written in Warp | `planned` |
| M7 | both | Corpus parity: identical output from both compilers ([corpus.md](corpus.md) §6) | `planned` |
| M8 | `warpc` | `warpc` builds itself; `warpboot` is frozen | `planned` |

`0.1.0` is `shipped` when M8 passes. Until then, every claim about Warp is a claim about a document.

## 4. Planned, with no version yet

Each of these has been decided against, deferred, or half-decided in the documents, and each is `planned` — decided, not specified. None gets a version number until it is specified, because a version number on an unwritten feature is a promise the specification cannot keep.

| Item | Why it is deferred | Where it is recorded |
| --- | --- | --- |
| Slice types and `&str` | The largest live cut in the execution model. A JSON parser copies per token without it. | [model.md](model.md) §3, §12 |
| Static contract proof | Contracts are checked at run time only; proving `requires` is the biggest postponed item. | [model.md](model.md) §10 |
| A native backend (Cranelift first) | An evaluator is enough for `warpc`; code quality pays back agent productivity last. | [design](design.md) §6 |
| `net` and `rand` | Tags in the effect set with no function that performs them. | [stdlib.md](stdlib.md) §2 |
| Threads | Sound to add because there is no shared mutable state, and nothing needs them yet. | [model.md](model.md) §12 |
| An `unsafe` item | Needs a contract the checker proves; without that it is the escape hatch Q6 removed. | [model.md](model.md) §11, [decision 0003](decisions/0003-the-standard-library-is-a-runtime.md) |
| Traits and method syntax | Comparators and free functions cover what the library does today. | [types.md](types.md) §11 |
| Escaping closures | Non-escaping closures cover "apply this to every element"; stored callbacks do not. | [model.md](model.md) §7 |
| Package dependencies and a registry | Nothing consumes a package yet. | [files.md](files.md) §6 |
| The benchmark repository | About fifty small problems in its own repository, each solved by an agent twice — once in a baseline language, once in Warp — so H1–H5 are measured on the same tasks rather than on anecdotes. | [design](design.md) §7 |

### The benchmark repository

Design §7 asks five questions — do disjoint changes stop conflicting, do edits land where they were aimed, are there fewer check cycles to green, is iteration faster, is review cheaper — and each needs a number before the language can be said to work. The plan for getting them:

- **About fifty problems**, LeetCode-sized: a statement, a hidden test, and a starting point small enough that an agent can finish in one session.
- **Two runs per problem**, one in a baseline language and one in Warp, with the same agent, the same statement, and the same hidden test. The baseline run is not a simulation of what Warp would save; it is what the agent did without Warp.
- **Measured from the transcript and the repository**, not from self-report: merge conflicts per hundred changes, edits that applied and preserved intent as judged by the hidden test, check cycles to first green, p50 and p95 time from edit to diagnostic, and reviewer minutes per accepted change.

It stays `planned` with no version because it cannot measure anything until something compiles, and it is a separate repository because its tasks are not correctness cases for this language ([corpus.md](corpus.md) §8).

## 5. How this page changes

- In the same PR as the fact, never after it: a milestone that starts is `building` in that PR, and a version that ships moves every row it covers.
- A `planned` row moves to `specified` only when the specification describes it, and that PR gives it the version it will land in.
- A `planned` row that is dropped is deleted here and removed from the documents that named it, in the same PR. A roadmap that keeps its own history stops being a description of the project.
