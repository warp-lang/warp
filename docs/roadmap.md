# Roadmap

**Status:** draft for review. What each version contains, what is planned but not yet specified, and what is implemented versus only written down.

This is a claim, not a promise. The specification is the commitment: a row here says where work is aimed, and the documents say what is true. A row changes in the same PR that changes the fact it describes.

## 1. Status vocabulary

Five words, and nothing else:

| Status | Means |
| --- | --- |
| `planned` | Decided in conversation or in a decision record, not yet specified. Has no version number yet. |
| `specified` | Written into the specification, marked with the version it belongs to, implemented nowhere. |
| `building` | Implemented in at least one compiler; not yet passing the corpus in every repository. |
| `shipped` | Released: every required check passes, in every repository, at the version named. |
| `done` | A milestone whose exit criteria pass on `main` in the repositories it names. Not released, so it holds no version. |

A feature moves left to right and never back. If it needs to move back, it was two features. `done` is the milestone's word, not a stop on that line: a milestone is `planned`, then `building` when it starts (§5), then `done` when its exit criteria pass on `main`.

## 2. The language is at 0.1.0

`VERSION` reads `0.1.0`, and `0.1.0` is **specified and shipped nowhere**. The whole of the current specification is one version, because it arrived at once and nothing implements it yet: the grammar, the type system, the execution model, identity, the corpus format, the standard surface, and the diagnostic catalog.

The contract is at `3.0.0` and cut against language `0.1.0` ([versions.md](versions.md) §4). It is a published interface even though no implementation ships it.

## 3. Getting 0.1.0 shipped

A milestone is a unit of "done": it states what it delivers, the exit criteria a CI run can check, what it depends on, and what it deliberately does not do. It is done when its exit criteria pass on `main`. The first two were completed without criteria, which is why every one after them now has them.

### 3.1 Done

| Milestone | Repository | Delivered |
| --- | --- | --- |
| 0 | `warpboot` | CLI, `serve` transport, the version handshake, `SPEC.lock`, CI |
| 1 | `warpboot` | The lexer: tokens, `E0001`, `E0002`, `E0017`, `E0018`, wired into `check` |
| 2 | `warp`, `warpboot` | The corpus of accepted and rejected programs, `warpboot corpus`, and a CI job that runs it at the pinned commit |
| 3 | `warpboot` | The parser: every production of §2–§6, the tree's node shapes, seven more codes, and the truncated-token-stream property |
| 4 | `warpboot` | The printer, totality, idempotence, `parse(print(t)) == t` over the corpus, and the `parse` operation |
| 5 | `warpboot` | Identity from committed records, the canonical tree and its decoder, `patch` with `expect` and resends, revisions, and the structural merge check with its CI job |

### 3.2 The next one

| Milestone | Repository | Delivers | Depends on |
| --- | --- | --- | --- |
| 6 | `warpboot` | Checking: names, types, effects, contracts, examples, and the speed gate | 5 |

### 3.3 The milestones, defined

#### Milestone 2 — the corpus

**Status:** `done`. **Repositories:** `warp` for the cases, `warpboot` for the harness.

**Goal:** the acceptance test exists before the thing it accepts, so that "round-trips over the corpus" means something when the printer first claims it.

**Delivers**

- `examples/` under `warp` — accepted programs, one per construct the compiler can reach: a module declaration, the item forms the parser knows, the expression rows, patterns, strings with escapes and interpolation.
- `tests/` under `warp` — rejected programs with `expected.json` holding the exact diagnostic objects ([corpus.md](corpus.md) §3), one per code the compiler can produce.
- `warpboot corpus <dir>` — runs every case, sorts the diagnostics by `(item, span.from, span.to, code)`, compares them to the expected file byte for byte, and exits `0` on a full pass, `1` on a mismatch, `2` on usage.

**Exit criteria**

- Every code in the `0xxx` class has at least one case, or a written reason in the case's directory that it cannot be produced yet.
- `warpboot corpus` over `examples/` and `tests/` passes on `main`.
- A deliberately wrong `expected.json` fails the run, and the failure names the case and the first differing field.

**Depends on:** milestone 1 — the harness compares what the compiler can produce, so the corpus grows with it.

**Does not do:** parity (that needs a second compiler), the benchmark (a different repository), or fixing what the corpus finds — a case that finds a bug is a `BUG` issue against the code, not a change to the case.

**How it landed.** The cases are [warp#76](https://github.com/warp-lang/warp/pull/76): five examples and nine tests, one per reachable code, with the eleven codes that need a parse or a package root named and explained in `tests/README.md`. The harness is [warpboot#17](https://github.com/warp-lang/warpboot/pull/17), and the job that keeps both honest is [warpboot#19](https://github.com/warp-lang/warpboot/pull/19): every push builds the compiler, checks out `warp` at `SPEC.lock`, and runs the corpus over `examples/` and `tests/`. The two exit criteria a CI run can check are the job's two steps; the third was checked by editing one field of one expected file, which failed with `diagnostics[0].span.from: expected 26, got 27`.

The corpus grew with the parser, which brought seven codes and a case per production; what is left in the `0xxx` class is three codes that need a package root (`E0013`–`E0015`) and one, `E0007`, that needs a rule about a parsed expression.

#### Milestone 3 — the parser

**Status:** `done`. **Repository:** `warpboot`.

**Goal:** tokens become the canonical tree's items, and `check` answers completely about a file's shape.

**Delivers**

- **Every item form** of [grammar.md](grammar.md) §2: `module`, `fn` with type parameters, parameters, a return type that may be a union, the effect clause, and the two contract clauses in R7's order; `type` as a struct or an enum; `error`; `const`; `example` bound to the item above it; `instruction` and `skill`.
- **Statements and expressions** at the fifteen-row precedence table of §5, including `try`, the bitwise rows, casts, `match`, and the postfix forms.
- **Patterns** of §6, with the case rule that decides a binding from a variant.
- **Types** of §3: references with optional lifetimes, `fn` types, unions, tuples, generics, and paths.
- **The tree** as §7 shapes it, one node per production, with no source text and no spans.
- **Six more codes reachable**: `E0003` misplaced comment, `E0005` mixed type body, `E0006` orphan example, `E0008` missing body, `E0019` unexpected token, `E0020` unclosed delimiter.

**Exit criteria**

- Every production of §2 to §6 has a parser, and every one has at least one case in `examples/`.
- Each of the six codes has a case in `tests/` whose expected objects match exactly.
- `warpboot check` over `examples/` reports no diagnostics, and over `tests/` reports exactly the expected ones — which is what milestone 2's harness is for.
- The parser returns an error rather than panicking on a token stream truncated at every token boundary, asserted as a property over the corpus.

**Depends on:** milestone 2 — the cases are the exit criteria.

**Does not do:** printing (4), name resolution or types (6), or contract checking; a program with three type errors parses cleanly and is milestone 6's problem.

**How it landed.** The parser is [warpboot#23](https://github.com/warp-lang/warpboot/pull/23): every item, statement, expression row, pattern, and type form of §2–§6, parsed into the tree §7 shapes, with recovery per item and per statement so one mistake does not erase a file's later findings. Every production has a case in `examples/` ([warp#82](https://github.com/warp-lang/warp/pull/82)), and the truncation property is a CI step that reads the pinned corpus.

Writing a parser made the corpus checkable for the first time, and it failed: two examples and the screen in [syntax.md](syntax.md) §4 separated field lists and match arms with commas, which §2, §5, and §6 do not allow ([warp#80](https://github.com/warp-lang/warp/pull/80)). That is the corpus doing its job one milestone before anyone expected it to.

Two things milestone 3 deliberately leaves for later, each recorded in `warp`:

- **Item-relative spans.** A parse diagnostic names the file, because an item span is an offset into the item's printed form and the printer is milestone 4. `tests/README.md` says so, so the switch is a decision rather than a silent rewrite of sixteen expected files.
- **`E0007` chained-comparison**, the one code in the `0xxx` class still without a case: it is a rule about a parsed comparison rather than about the shape of a stream. It belongs with the checker's expression rules, and `tests/README.md` says where.

#### Milestone 4 — the printer

**Status:** `done`. **Repository:** `warpboot`.

**Goal:** the printed form stops being an aspiration. Design Q1 stores text in git, derives the tree on every read, and calls the two equivalent — which is true only once the printer is total, idempotent, and an inverse of the parser.

**Delivers**

- **A printer for every node** in [grammar.md](grammar.md) §7, following §8's rules: four-space indentation, no wrapping ever, one blank line between items and none inside a block, decimal numbers, one canonical escape set, doc text and remarks where they belong.
- **The capacity to print a tree a client did not derive** — the tree from `patch` — which is what makes the property testable rather than self-confirming.
- **The `parse` operation** of the contract's §4 that clients holding text need, exercised in tests even before `serve` exposes it.

**Exit criteria**

- **Round-trip**: for every case in the corpus, `parse(print(t)) == t` on the trees, not on the text.
- **Idempotence**: `print(parse(print(t))) == print(t)` for every case.
- **Totality**: no case panics, and a property over the corpus asserts that printing never fails.
- A deliberate bug fails the check — a wrapped line, a missing space, a base other than decimal, a reordered `else` — each of which is a rule in §8 and none of which the property would otherwise catch on its own.

**Depends on:** milestone 3 — there is nothing to print without a tree.

**Does not do:** a `fmt` command on the CLI (the contract has no such operation, and adding one is a contract change before it is a need), or text edits of any kind; patches are structural, and [decision 0005](decisions/0005-a-span-names-an-item-or-a-file.md) is about the shape a span takes rather than an editing surface.

**How it landed.** The printer is [warpboot#25](https://github.com/warp-lang/warpboot/pull/25): every node of §7 printed by the rules of §8, parentheses restored where precedence needs them and nowhere else, and `parse_text` as the contract's `parse` operation. The three properties run over the pinned corpus as CI steps. The fourth criterion is a test rather than a claim: it mutates canonical text four ways — a wrapped line, a missing space, a hexadecimal number, `else` on its own line — and asserts the printer cannot give the mutation back, because a tree round trip is blind to exactly those.

Writing the printer found a parser bug on its first round trip: `try` took a unary operand, so `try g() + 1` parsed as `(try g()) + 1` while §5 makes `try` apply to the whole expression to its right. Fixed, with a test that pins the shape. That is the second defect the next milestone found in the previous one, which is the argument for building the acceptance test first.

It also made a gap visible in §7 rather than in the code: an item's `remarks` list had no anchor to a line, so two programs that differ only in which line a remark ended hash and print the same. [Decision 0006](decisions/0006-a-remark-belongs-to-the-node-it-ends.md) closes it by giving each line-owning node its own `remark`, so a remark belongs to the node whose line it ends and two such programs no longer collide — the second specification change this milestone produced.

#### Milestone 5 — identity, patches, and the merge check

**Status:** `done`. **Repository:** `warpboot`.

**Goal:** the two guarantees that do not exist in any other language, and the CI check that stops the merge button from undoing one of them. This is the milestone the design's claim rests on: a change is a patch against the tree, an item has an identity that survives a rename, and two agents editing different items never conflict.

**Delivers**

- **Canonical serialization** of the tree ([grammar.md](grammar.md) §7), so two implementations hash the same bytes.
- **`w1:` IDs and their record files** in `ids/`, one per item ([identity.md](identity.md) §3), written by registration on an accepted patch and committed with the tree they describe, so a clone reproduces every ID and a rename shows in a change's diff as one rewritten line.
- **The `patch` operation** of the contract's §4: per-edit expectations, all-or-nothing application, idempotence under `request_id`, and per-edit rejections that name the items that conflicted.
- **Revisions**: the merkle root over modules and item digests ([identity.md](identity.md) §6).
- **`warpboot merge-check`**, and the CI job that runs it on every pull request: derive both sides structurally, apply them to the merge base, print, and compare with the text the merge produced ([decision 0004](decisions/0004-merges-are-verified-not-performed.md)).

**Exit criteria**

- **Delete the workspace and clone**: every ID is exactly what it was, asserted by a test that registers a package, copies its tree and its `ids/`, deletes the original, and reads every ID back from the copy's records. A test that re-derived them instead would also pass on a package whose records were never written, which is the state [#151](https://github.com/warp-lang/warp/issues/151) is about.
- **Rename in one branch, edit in another**: the merge keeps one ID, read from the committed records rather than re-derived. After it, every live record names exactly one item of the merged tree and every item has its record; the record that named `parse_header` names `check_header`, with `birth`, `ordinal`, and its file's name unchanged, and the other branch's edit is in that item. A merge whose text renamed an item and whose records still name the old place is refused as `WARP-E0508` ([identity.md](identity.md) §4), which is the outcome this criterion could not state while the records were machine-local.
- **Two edits to one item**: `git merge` accepts the text and `merge-check` fails it, naming the item — the test that proves decision 0004 does what it says.
- **A resent patch** applies nothing twice and returns the same revision.
- **A rename moves the revision; a move inside a file does not.** Renaming an item rewrites `name` in its record, keeps its ID ([identity.md](identity.md) §2), and changes its digest and the revision, because `name` is part of the node the digest covers ([identity.md](identity.md) §5, [decision 0011](decisions/0011-the-digest-covers-the-whole-node.md)); reordering two items in one file changes neither.

**Depends on:** milestone 4 — the comparison is between printed forms.

**Does not do:** checking, evaluation, or the change summary of the contract's §7 (which needs the checker's diagnostics to describe what changed).

**How it landed.** In four pieces, each its own pull request, and the milestone changed the specification five times on the way.

The canonical tree is [warpboot#29](https://github.com/warp-lang/warpboot/pull/29)'s writer and [warpboot#39](https://github.com/warp-lang/warpboot/pull/39)'s decoder, with [warpboot#35](https://github.com/warp-lang/warpboot/pull/35) folding a bare identifier into a path of one segment once [decision 0008](decisions/0008-a-node-names-its-kind.md) said a node has one encoding. Writing the decoder is what found that the writer and §7 disagreed in three places — `struct` against `fields`, `examples` missing from four rows, `expr` against `expr_stmt` — which is the shape of finding this milestone is worth having: the disagreement was invisible until something had to read the bytes back.

Records became the identity rather than a cache beside it: [decision 0012](decisions/0012-a-record-is-the-identity.md) makes `ids/*.id` committed with the tree, and [warpboot#67](https://github.com/warp-lang/warpboot/pull/67) reads identity from them and refuses a record that disagrees with the text as `WARP-E0508`. That reversed an earlier call that records were machine-local, and it reversed an exit criterion with it: "the merge keeps one ID" cannot hold in a CI checkout without records, which is what [#151](https://github.com/warp-lang/warp/issues/151) said before the decision answered it.

The patch operation is [warpboot#47](https://github.com/warp-lang/warpboot/pull/47) with [warpboot#49](https://github.com/warp-lang/warpboot/pull/49) for resends: replace, append, rename, and delete, all-or-nothing, with `expect` and the `5xxx` codes of [decision 0007](decisions/0007-a-patch-carries-canonical-subtrees.md). Rename and delete are edits of their own ([decision 0010](decisions/0010-a-rename-and-a-deletion-are-edits-of-their-own.md)), and a delete is checked against the state the patch produces, so deleting a caller and its callee together is one change.

The merge check is [warpboot#58](https://github.com/warp-lang/warpboot/pull/58) and the job that runs it on every pull request is [warpboot#59](https://github.com/warp-lang/warpboot/pull/59): derive both sides structurally, apply them to the merge base, print, and compare with the text the merge produced.

Each exit criterion is a test rather than a claim. `tests/records.rs` clones a package and reads every ID back from the copy, and composes a rename with an edit; `tests/criteria.rs` does the same rename and edit through a real `git merge` rather than a constructed request; `tests/merge_check_git.rs` is where `git merge` accepts two edits to one item and the check refuses it; `tests/resend.rs` resends a patch and gets one revision, not two. [Decision 0011](decisions/0011-the-digest-covers-the-whole-node.md) broke one of these honestly on the way: once an item's digest covers its whole node, a rename moves the revision, so the criterion that said otherwise ([warp#129](https://github.com/warp-lang/warp/issues/129)) had to be rewritten rather than quietly satisfied.

**What is still open.** The operation has no transport: `patch` is a library and a set of tests, and neither `serve` nor the CLI exposes it, because the response object §4 describes in prose has never been given a shape ([warp#133](https://github.com/warp-lang/warp/issues/133)). `new` edits are refused rather than guessed, because §4's `in` names a module by an ID no document gives modules ([warp#140](https://github.com/warp-lang/warp/issues/140)). Both are contract work, and neither weakens the guarantees above, which are about the tree rather than about a wire.

#### Milestone 6 — checking, and the speed gate

**Status:** `planned`. **Repository:** `warpboot`.

**Goal:** the language starts refusing programs for the reasons the design promises — an undeclared effect, a moved value, a `Map` key that cannot be hashed, an example that no longer matches its item — and, at the same time, the interpreter is priced before anything is built on top of it.

**Delivers**

- **Name resolution**, with visibility, module paths, and the `std` module's declarations.
- **Types**: the rules of [types.md](types.md) — primitives, nominal types, references and lifetimes, generics, the two collections, literals, casts, and rendering — including the interface digest [identity.md](identity.md) §7 defines, so that a check is cached by item and reused.
- **Effects**: declared, never inferred, over-declared freely ([model.md](model.md) §9).
- **Contracts and examples**: `requires` and `ensures` type-checked against their parameters and `result`, examples collected into their item.
- **Every `1xxx`, `2xxx`, `3xxx`, and `4xxx` code** in [diagnostics.md](diagnostics.md) §3, each with the fix the catalog promises.
- **The speed gate**: a representative Warp program interpreted at a stated rate before the evaluator is built on.

**Exit criteria**

- Every catalogued code in those four classes has a case whose expected objects match exactly.
- **Fixes are honest**: a property over `tests/` applies each offered fix and asserts the diagnostic stops firing, which is the promise contract §6 makes.
- **The cache is sound**: changing a type's fields rechecks its users, and changing a body rechecks nobody ([identity.md](identity.md) §7).
- **The gate**: the measurement is recorded here, and either it clears the threshold or it produces the number that reopens [decision 0001](decisions/0001-bootstrap-compiler-in-rust.md) about whether the bootstrap needs a backend sooner than design §6 intends.

**Depends on:** milestone 5 — diagnostics name items, and items have identities only after it.

**Does not do:** evaluation (the next milestone), which is where contracts are actually enforced at run time rather than typed.

### 3.4 After the two

Evaluation and `std`; `warpc`'s first module in Warp; corpus parity; `warpc` building itself. Listed here rather than defined, because each depends on what the two before it discover — in particular on the evaluator speed gate, which decides whether the bootstrap needs a backend before `warpc` is large rather than after.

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
| Foreign calls: FFI, inline C, and assembly | A direction, not a design: a program would write what the runtime already holds, and the checker would know nothing about the code it calls. It waits on the `unsafe` item and the contract that proves it. | [model.md](model.md) §11, [decision 0003](decisions/0003-the-standard-library-is-a-runtime.md) |
| Traits and method syntax | Comparators and free functions cover what the library does today. | [types.md](types.md) §11 |
| Escaping closures | Non-escaping closures cover "apply this to every element"; stored callbacks do not. | [model.md](model.md) §7 |
| Package dependencies and a registry | Nothing consumes a package yet. | [files.md](files.md) §6 |
| The benchmark repository | About fifty small problems in its own repository, each solved by an agent twice — once in a baseline language, once in Warp — so H1–H5 are measured on the same tasks rather than on anecdotes. | [design](design.md) §7 |

The foreign-calls row is a direction rather than a decision, and it is deferred because the decision it depends on does not exist rather than because its cost is high. FFI is a Warp program writing what the runtime already does, so the question is not whether calling out is useful but what the checker still knows about an item that calls out; [model.md](model.md) §11 answers it today by having nothing to say, because nothing opts out of checking. It waits on the `unsafe` item and the contract that would have to prove it rather than routing around that decision, and its shape — its syntax, its effect, what a caller may assume — is not settled until then.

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
