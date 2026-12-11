# Warp design

**Status:** draft for review. Decides the shape of the toolchain; does not yet fix a grammar.

This is the document [warpc](https://github.com/warp-lang/warpc) is written against, together with [the toolchain API contract](toolchain-api.md). It says which of the [README](README.md) goals a first version keeps, the mechanism behind each, and what we are deliberately leaving out. Open questions are numbered at the end, and none of them should be settled by a compiler patch.

## 1. The claim, stated so it can fail

Warp's case is mechanical, not stylistic:

> A fleet of agents working on one codebase produces fewer merge conflicts, fewer failed edits, fewer wasted check cycles, and less reviewer time per useful change in Warp than in an existing language, because Warp's source representation makes those failures structurally impossible rather than merely discouraged.

Every phrase in that sentence is measurable against a baseline (§7). "You can do this in Rust too" is a fair objection right up to the point where the numbers move. If they don't move, it is the correct objection and the project has no reason to exist.

## 2. Why a language, and not a better toolchain

There is exactly one thing a language owns that a linter, formatter, LSP, or review bot cannot take away: **the source representation.**

In Python, Rust, Go, and TypeScript the source is text. That single fact, not the syntax, produces the failure modes in the README:

| What goes wrong for an agent | Because the source is text | What Warp changes |
| --- | --- | --- |
| Two agents editing different functions in one file conflict | A merge is line-based, and both edits land on nearby lines | A change is a patch against the tree; disjoint items never overlap |
| An edit applies three lines off and quietly does the wrong thing | A patch matches on surrounding text | An edit addresses an item by stable ID and fails loudly when that item has moved |
| A reviewer reads 400 lines to find one changed condition | Diffs are textual, so formatting and movement are noise | There is one printed form, so the diff is the semantic change |
| Every agent waits on a full build | The compilation unit is a file or a crate | The unit is an item, and results are shared across agents |
| An agent reads a vague error and guesses again | Diagnostics are prose written for a person at a terminal | Diagnostics are a versioned, typed interface with expected and found types and a fix |

None of the right-hand column is achievable by a tool bolted onto a text-based language, because the tool does not own the source. That is the whole argument for a new language, and it survives the observation that any general-purpose language can express the same programs.

## 3. What the model already knows, and what it doesn't

Warp's syntax is C- and Java-style on purpose. Models have seen braces, `if`, `for`, and `->` millions of times, and novelty in spelling is a cost paid on every token. But nobody should expect a model to be *better* at Warp than at Python because the keywords look familiar: exposure wins on fluency, and Warp's exposure is near zero.

The bet is sharper than "syntax shaped for agents":

> A model that has never seen Warp can be more effective in it after one diagnostic than it is in Python after years of exposure, because the toolchain says what is wrong, where, with what type, and the edit that fixes it — instead of a sentence and a line number.

That is testable, and §7 puts it in the benchmark. If it turns out false, the syntax is a decoration and the toolchain is the product, and the design should follow the toolchain wherever it leads.

## 4. The guarantees

These seven are the product. Each is a property of the source representation, and each makes one class of agent failure impossible rather than inadvisable.

### G1. A change is a patch against the tree, not a region of text

**Mechanism.** The canonical tree is the unit of editing, diffing, and merging. An edit names an item and replaces a named part of it. Merging is structural, over item IDs: two patches to different items always compose, and two patches to the same item are reported as a conflict instead of interleaving silently.
**Removes.** Merge conflicts between disjoint work, and the "patch applied in the wrong context" class of silent breakage.
**Costs.** A tree serialization and a structural merge in the toolchain. Text editors stop being sufficient: only the toolchain may edit source.

### G2. Identity is a language feature

**Mechanism.** Every item — function, type, module member, constant — has an ID that survives renames, movement, and body changes, and is never reused. Edits, diagnostics, review comments, and tests all attach to it.
**Removes.** Edits that miss their target, review comments on moved code, and the reviewer's need to find what actually changed.
**Costs.** Deciding where IDs live (Q2), and making sure nothing in the toolchain depends on names.

### G3. There is exactly one printed form

**Mechanism.** One formatter, owned by the compiler, idempotent and total: every tree prints, so there is no "unformatted" state, and `parse(print(t)) == t` holds for every tree in the corpus.
**Removes.** Whitespace and line-wrap noise in review, and debates about formatting in changes written by agents that cannot be told apart from human style choices.
**Costs.** A printer that is genuinely total, which is more work than a pretty-printer.

### G4. Effects and contracts are checked

**Mechanism.** A signature declares its effects, its preconditions, and its error cases. The checker verifies that a body performs only declared effects, that callers satisfy callees' preconditions, and that every error case is handled or declared.
**Removes.** The runtime failure on a path the agent could not exercise, and the reviewer's need to reconstruct what a function may do by reading all of it.
**Costs.** Restricting effects to a declared tag set (Q4) and refusing the escape hatches that make checking optional (Q6).

### G5. Examples are tests

**Mechanism.** Examples attach to an item as part of the language. Changing the item re-runs them, and a broken example is a check failure, not a CI surprise.
**Removes.** The "tests are a separate, optional artifact" gap that lets an agent change behavior with no evidence attached.
**Costs.** The corpus becomes the acceptance test for the language, so its quality is now load-bearing.

### G6. Checking is per item and shared

**Mechanism.** A check is keyed by an item's own digest plus the digests of the interfaces it depends on. Results go into a content-addressed store that agents share, so N agents on one codebase cost about one build.
**Removes.** The per-agent full build, and the wall-clock cost of a fleet.
**Costs.** Interfaces must be exactly specified so a dependency digest is meaningful (Q3).

### G7. Diagnostics are a versioned interface

**Mechanism.** A diagnostic is a structured object: a stable code, a severity, a span by item ID, expected and found types, a canonical message template with parameters rather than free prose, and zero or more machine-applicable fix patches. The [contract](toolchain-api.md) specifies it.
**Removes.** Guess-and-compile. The same mistake always produces the same message, and the message carries the edit.
**Costs.** Discipline: no ad-hoc error strings anywhere in the implementation, ever.

## 5. What the first version keeps

The README has eight goals. The first version keeps the ones that make the claim in §1 true, and names the cost of postponing the rest.

| README goal | First version | Why |
| --- | --- | --- |
| 1. Parallel authorship | yes — G1, G2, G6 | The reason to exist |
| 2. Structural editing | yes — G1, G3 | Removes the largest share of review noise |
| 3. Errors that name the fix | yes — G7 | Removes the largest share of wasted agent cycles |
| 4. Contracts in signatures | yes, reduced: declared effects, preconditions, error cases — no dependent types, no refinement types | The checking that pays for itself immediately |
| 5. Semantic review | yes — a change summary generated from the tree diff | The artifact a reviewer reads instead of the diff |
| 6. Traceability | yes, as change metadata rather than a language feature | Cheap if the change record exists (§8 of the contract) |
| 7. Fast, incremental checking | yes — G6 | Multiplies with the size of the fleet |
| 8. Native performance | **later** | See §6 |

Postponing goal 8 does not gut the language: an interpreted Warp still removes textual merges and vague errors. But native codegen determines the backend, which is the single largest engineering cost in the project, and it is the goal that pays back agent productivity last.

## 6. The backend fork

The options, and what each costs:

- **Tree-walking evaluator first, native backend later behind the same IR.** The checker becomes end-to-end testable in weeks, and the contract becomes real before any machine code exists. The risk is that the IR turns out to be shaped by the evaluator rather than a backend.
- **Cranelift immediately.** Native from the start, fast compile times, but every check experiment waits on a backend that is 10× the work of the checker.
- **LLVM.** Best peak codegen, slowest builds, heaviest integration. For a language whose selling point is iteration latency, the wrong first choice.

Recommendation: the evaluator first, over a backend-neutral IR, with Cranelift as the first native target and LLVM only if benchmark results demand it. The order matters more than the target, because the contract is the product.

## 7. How we will know it works

Five hypotheses, each with a metric that can be measured on existing languages today:

| | Hypothesis | Metric | Baseline |
| --- | --- | --- | --- |
| H1 | Disjoint work stops conflicting | Median merge conflicts per 100 agent changes touching one shared module | Go, Rust, Python, TypeScript |
| H2 | Edits land where they were aimed | Share of agent edits that apply *and* preserve intent, judged by a hidden test per task | same |
| H3 | Fewer guesses | Median check cycles to first green | same |
| H4 | Iteration is faster | p50 and p95 time from edit to diagnostic | same |
| H5 | Review is cheaper | Median reviewer minutes per accepted change; share of changes where the reviewer's only reading was the semantic summary | same |

The benchmark runs before the grammar is frozen, because it is the only thing that can tell us which guarantee to make stronger — and because a language for agents that has never been measured against agents is a hypothesis wearing a specification.

## 8. Recommended order

1. The benchmark harness, and baseline measurements on two existing languages.
2. This design and the toolchain contract.
3. The grammar specification: the smallest surface that satisfies the contract.
4. The tree and patch prototype: round-trip, IDs, structural merge, printer idempotence.
5. The checker, with effects and contracts.
6. The backend.

Steps 1 and 2 can run at the same time, and step 4 should start early enough to keep step 3 honest: a grammar that cannot be printed and re-parsed as a tree is not a grammar we can promise anything about.

## 9. Open questions

**Q1 — Where does the tree live?** Is the canonical tree what git stores — committed, and binary to every tool that is not Warp — or does git store the printed text, with the tree canonical in memory and over the API? A committed tree makes GitHub's diff view meaningless and blinds every non-Warp tool; text in git keeps review familiar but makes the tree derived and re-parsed on every edit. *Recommendation for v1: text in git, tree canonical in memory and over the API, verified by `parse(print(t)) == t` over the corpus.* Revisit once the semantic summary is trusted more than the diff.

**Q2 — How are stable IDs stored?** In the source, where they are visible and noisy on rename, or derived and kept in a sidecar index, where they are invisible and fragile to out-of-band text edits? *Recommendation: derived IDs, with a rename map in the change metadata so an ID survives renames without living in the source.* The contract treats IDs as opaque so this can be settled without breaking clients.

**Q3 — What is the incremental unit: an item or a module?** Item granularity is the stronger promise and it forces interface digests to be exact. Module granularity is cheaper and weakens G6.

**Q4 — How expressive are effects in v1?** A declared tag set (`io`, `net`, `panic`, `rand`) is cheap and checkable. Effect rows and handlers are neither, and should not be in a first version.

**Q5 — Does the contract version independently of the language?** *Recommendation: yes.* `contract: 1` now, grammar versioned later and separately, so tool clients are not coupled to syntax churn.

**Q6 — Is there an `unsafe` in v1?** Without it the standard library cannot be written; with it, exactly the unchecked region the contracts promise to remove comes back. This needs a decision before the standard library is specified, not before the checker is written.
